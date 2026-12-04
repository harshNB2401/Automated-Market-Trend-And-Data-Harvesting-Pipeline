from datetime import datetime
import random
import re
import time
from selenium import webdriver
from selenium.common.exceptions import (
    StaleElementReferenceException,
    TimeoutException,
    WebDriverException,
)
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from .browser import (
    dismiss_popups,
    load_session,
    save_session,
    wait_for_manual_verification,
)
from .config import PipelineConfig
from .parser import compute_trending_score, parse_engagement


def _human_delay(low: float = 2.5, high: float = 4.5) -> None:
    time.sleep(random.uniform(low, high))


def _type_humanly(element: WebElement, text: str) -> None:
    element.click()
    _human_delay(0.5, 1.0)
    element.clear()
    for ch in text:
        element.send_keys(ch)
        time.sleep(random.uniform(0.05, 0.15))
    _human_delay(0.5, 1.0)


def _visible_login_fields(
    driver: webdriver.Chrome,
) -> tuple[WebElement, WebElement] | None:
    try:
        inputs = [
            element
            for element in driver.find_elements(By.CSS_SELECTOR, "input")
            if element.is_displayed()
        ]
        password_fields = [
            element
            for element in inputs
            if element.get_attribute("type") == "password"
        ]
        if len(password_fields) != 1:
            return None
        username_field = next(
            (
                element
                for element in inputs
                if element.get_attribute("name") == "username"
                or element.get_attribute("autocomplete") == "username"
            ),
            None,
        )
        if username_field is None:
            username_candidates = [
                element
                for element in inputs
                if element.get_attribute("type") in ("text", "email", "tel")
            ]
            if len(username_candidates) == 1:
                username_field = username_candidates[0]
        if username_field is None:
            return None
        return username_field, password_fields[0]
    except StaleElementReferenceException:
        return None


def _detect_challenge(driver: webdriver.Chrome) -> str | None:
    page_text = driver.find_element(By.TAG_NAME, "body").text.lower()
    url = driver.current_url.lower()
    for segment in ("/challenge/", "/checkpoint/", "/two_factor/", "/auth/", "/verify/"):
        if segment in url:
            return f"Security verification page: {driver.current_url}"
    challenge_indicators = [
        "are you a bot", "verify your account", "confirm it's you",
        "enter the code", "security code", "verification code",
        "send code to", "email address", "phone number",
        "two-factor", "two factor", "authentication app",
        "backup codes", "unusual activity", "suspicious activity",
        "please verify",
    ]
    for indicator in challenge_indicators:
        if indicator in page_text:
            return f"Challenge detected: '{indicator}' found on page"
    try:
        buttons = driver.find_elements(By.TAG_NAME, "button")
        for btn in buttons:
            txt = btn.text.strip().lower()
            if any(word in txt for word in ("send code", "enter code", "verify", "confirm")):
                if any(word in txt for word in ("code", "email", "phone", "sms")):
                    return f"Verification button found: '{btn.text.strip()}'"
    except WebDriverException:
        pass
    return None


def login(driver: webdriver.Chrome, config: PipelineConfig) -> None:
    """Log into Instagram with human-like typing, session persistence, and challenge handling."""
    if load_session(driver, config.username):
        wait = WebDriverWait(driver, config.page_timeout_sec)
        dismiss_popups(driver, wait)
        return

    login_url = "https://www.instagram.com/accounts/login/"
    driver.get(login_url)
    _human_delay(3.0, 5.0)

    if "Try Again Later" in driver.page_source:
        raise RuntimeError("Rate-limited or blocked by target platform ('Try Again Later').")

    wait = WebDriverWait(driver, config.page_timeout_sec)
    try:
        username_field, password_field = wait.until(_visible_login_fields)
    except TimeoutException as exc:
        page_text = driver.find_element(By.TAG_NAME, "body").text.strip()
        visible_inputs = [
            {
                "type": element.get_attribute("type"),
                "name": element.get_attribute("name"),
                "placeholder": element.get_attribute("placeholder"),
            }
            for element in driver.find_elements(By.CSS_SELECTOR, "input")
            if element.is_displayed()
        ]
        raise RuntimeError(
            "Instagram's login form did not appear "
            f"(current URL: {driver.current_url!r}, page title: {driver.title!r}). "
            f"Visible inputs: {visible_inputs!r}. "
            f"Page text: {page_text[:300]!r}. "
            "Check for a consent or security prompt."
        ) from exc

    print("Entering username...")
    _type_humanly(username_field, config.username)

    print("Entering password...")
    _type_humanly(password_field, config.password)

    print("Clicking login button...")
    try:
        login_button = wait.until(
            EC.element_to_be_clickable((By.XPATH, "//button[@type='submit']"))
        )
        login_button.click()
    except TimeoutException:
        password_field.send_keys(Keys.ENTER)

    _human_delay(5.0, 7.0)

    challenge = _detect_challenge(driver)
    if challenge:
        print(f"\n{challenge}")
        wait_for_manual_verification(
            driver,
            "Instagram is showing a security verification (bot check, 2FA, or email PIN).\n"
            "1. Complete the verification in the Chrome window (enter the Gmail PIN, etc.)\n"
            "2. Once you see the Instagram feed/home page, come back here.\n"
            "3. Press ENTER to continue.\n"
            "After you press ENTER, your session will be saved so future runs skip this step.",
        )
        save_session(driver, config.username)
        _human_delay(3.0, 5.0)
        return

    current_url = driver.current_url.lower()
    if "/accounts/login" in current_url:
        raise RuntimeError(
            "Still on login page after submitting credentials. "
            "Check if the login was successful in the browser."
        )

    dismiss_popups(driver, wait)
    save_session(driver, config.username)
    print("Login successful and session saved.")


def collect_explore_links(
    driver: webdriver.Chrome, config: PipelineConfig, keyword: str | None = None
) -> list[str]:
    if keyword:
        driver.get(f"https://www.instagram.com/explore/tags/{keyword}/")
        target_pool_size = max(config.posts_per_keyword * 3, 15)
    else:
        driver.get("https://www.instagram.com/explore/")
        target_pool_size = max(config.max_posts * 2, 15)
    _human_delay(4.0, 6.0)

    post_links: set[str] = set()
    for attempt in range(1, config.max_scroll_attempts + 1):
        anchors = driver.find_elements(
            By.XPATH, "//a[contains(@href, '/p/') or contains(@href, '/reel/')]"
        )
        for anchor in anchors:
            try:
                href = anchor.get_attribute("href")
                if not href or (config.reels_only and "/reel/" not in href):
                    continue
                post_links.add(href)
            except WebDriverException:
                continue

        print(
            f"[{keyword or 'Explore'} scroll {attempt}/{config.max_scroll_attempts}] "
            f"Collected {len(post_links)} unique links"
        )
        if len(post_links) >= target_pool_size:
            break

        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        _human_delay(3.0, 5.0)

    return list(post_links)


def extract_post_metrics(
    driver: webdriver.Chrome, link: str, search_keywords: set[str] | None = None
) -> dict | None:
    try:
        driver.get(link)
        _human_delay(3.0, 5.0)

        caption = _extract_caption(driver)
        caption_lower = caption.casefold()
        matched_keywords = sorted(
            keyword
            for keyword in (search_keywords or set())
            if keyword.casefold().lstrip("#") in caption_lower
        )
        hashtags = sorted(set(_extract_hashtags(caption)))

        try:
            username = driver.find_element(By.XPATH, "//header//a").text.strip() or "Unknown"
        except WebDriverException:
            username = "Unknown"

        try:
            raw_time = driver.find_element(By.XPATH, "//time").get_attribute("datetime")
            post_date = datetime.fromisoformat(raw_time.replace("Z", "+00:00")).strftime("%Y-%m-%d")
        except Exception:
            post_date = "Unknown"

        likes_text = _extract_text_with_fallback(
            driver,
            xpaths=["//section//span[contains(text(), 'like')]"],
            js_selector="document.querySelector('section span')?.innerText",
        )
        comments_text = _extract_text_with_fallback(
            driver,
            xpaths=["//span[contains(text(), 'comment')]"],
            js_selector="document.querySelector('ul span')?.innerText",
        )

        likes_count = parse_engagement(likes_text)
        comments_count = parse_engagement(comments_text)

        return {
            "link": link,
            "username": username,
            "post_date": post_date,
            "post_type": "Reel" if "/reel/" in link else "Post",
            "caption": caption,
            "hashtags": hashtags,
            "search_keywords": sorted(search_keywords or set()),
            "matched_keywords": matched_keywords,
            "likes_raw": likes_text,
            "comments_raw": comments_text,
            "likes_count": likes_count,
            "comments_count": comments_count,
            "trending_score": compute_trending_score(likes_count, comments_count),
        }
    except (TimeoutException, WebDriverException) as exc:
        print(f"Skipping {link} due to browser error: {exc}")
        return None


def _extract_text_with_fallback(
    driver: webdriver.Chrome, xpaths: list[str], js_selector: str
) -> str:
    for xp in xpaths:
        try:
            val = driver.find_element(By.XPATH, xp).text.strip()
            if val:
                return val
        except WebDriverException:
            continue
    try:
        js_val = driver.execute_script(f"return {js_selector} || '';")
        if js_val:
            return str(js_val).strip()
    except WebDriverException:
        pass
    return "Unknown"


def _extract_caption(driver: webdriver.Chrome) -> str:
    try:
        captions = [
            element.text.strip()
            for element in driver.find_elements(By.XPATH, "//article//h1")
            if element.text.strip()
        ]
        if captions:
            return max(captions, key=len)
    except WebDriverException:
        pass

    try:
        description = driver.find_element(
            By.CSS_SELECTOR, "meta[property='og:description']"
        ).get_attribute("content")
        return description.strip() if description else ""
    except WebDriverException:
        return ""


def _extract_hashtags(caption: str) -> list[str]:
    return re.findall(r"(?<!\w)#([A-Za-z0-9_]+)", caption)


def harvest_trending_posts(driver: webdriver.Chrome, config: PipelineConfig) -> list[dict]:
    results: list[dict] = []

    if config.keywords:
        for keyword in config.keywords:
            print(f"\nSearching Instagram for: {keyword}")
            links = collect_explore_links(driver, config, keyword)
            keyword_results = []
            for link in links:
                metrics = extract_post_metrics(driver, link, {keyword})
                if metrics:
                    metrics["keyword"] = keyword
                    keyword_results.append(metrics)

            keyword_results.sort(
                key=lambda item: (item["likes_count"], item["comments_count"]),
                reverse=True,
            )
            selected = keyword_results[: config.posts_per_keyword]
            for rank, item in enumerate(selected, 1):
                item["rank"] = rank
                item["creator_name"] = item.pop("username")
                item["reel_or_post_name"] = item.get("caption", "") or ""
                item["post_url"] = item.pop("link")
                item["likes_count"] = item.get("likes_count", 0)
            results.extend(selected)
            print(f"Selected {len(selected)} highest-liked posts for '{keyword}'.")
        return results

    for link in collect_explore_links(driver, config):
        metrics = extract_post_metrics(driver, link)
        if metrics and metrics["likes_count"] >= config.min_likes:
            results.append(metrics)

    results.sort(key=lambda item: item["trending_score"], reverse=True)
    return results[: config.max_posts]