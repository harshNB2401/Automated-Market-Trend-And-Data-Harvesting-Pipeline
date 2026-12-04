import json
import time
import random
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException


SESSION_DIR = Path(__file__).resolve().parent.parent / "sessions"


def create_driver(
    headless: bool = False, chromedriver_path: str | None = None
) -> webdriver.Chrome:
    options = webdriver.ChromeOptions()
    options.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    )
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    options.add_argument("--disable-web-security")
    options.add_argument("--disable-features=IsolateOrigins,site-per-process")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-extensions")
    options.add_argument("--disable-plugins")
    options.add_argument("--disable-images")  # Faster loading, less detection

    if headless:
        options.add_argument("--headless=new")

    # Resolve chromedriver path: check env-provided path, local chromedriver folder, or Selenium Manager
    resolved_path = chromedriver_path
    if not resolved_path:
        local_driver = Path(__file__).resolve().parent.parent / "chromedriver.exe"
        if local_driver.exists():
            resolved_path = str(local_driver)

    if resolved_path:
        service = Service(executable_path=resolved_path)
        return webdriver.Chrome(service=service, options=options)

    return webdriver.Chrome(options=options)


def save_session(driver: webdriver.Chrome, username: str) -> None:
    """Save cookies to a session file for reuse (skips re-login/verification)."""
    SESSION_DIR.mkdir(parents=True, exist_ok=True)
    session_file = SESSION_DIR / f"{username}.json"
    cookies = driver.get_cookies()
    session_file.write_text(json.dumps(cookies, indent=2), encoding="utf-8")
    print(f"Session saved to: {session_file}")


def load_session(driver: webdriver.Chrome, username: str) -> bool:
    """Load cookies from a session file. Returns True if loaded successfully."""
    session_file = SESSION_DIR / f"{username}.json"
    if not session_file.exists():
        return False
    try:
        cookies = json.loads(session_file.read_text(encoding="utf-8"))
        driver.get("https://www.instagram.com/")
        for cookie in cookies:
            try:
                driver.add_cookie(cookie)
            except Exception:
                continue
        driver.refresh()
        time.sleep(random.uniform(2.0, 3.0))
        # Check if we're actually logged in
        if "/accounts/login" not in driver.current_url.lower():
            print(f"Session loaded successfully — logged in as {username}")
            return True
    except Exception as exc:
        print(f"Could not load session: {exc}")
    return False


def dismiss_popups(driver: webdriver.Chrome, wait: WebDriverWait) -> None:
    """Dismiss Instagram post-login popups: 'Save your login info?' and 'Turn on Notifications'."""
    popup_buttons = [
        # "Not Now" on "Save your login info?" dialog
        (By.XPATH, "//button[contains(text(), 'Not Now')]"),
        (By.XPATH, "//button[contains(normalize-space(text()), 'Not now')]"),
        # "Cancel" on "Save your login info?" dialog
        (By.XPATH, "//button[contains(text(), 'Cancel')]"),
        # "Turn off" / "Not Now" on notifications dialog
        (By.XPATH, "//button[contains(text(), 'Turn off')]"),
        (By.XPATH, "//button[contains(text(), 'not now')]"),
        (By.XPATH, "//button[contains(text(), 'Not Now')]"),
    ]

    for by, selector in popup_buttons:
        try:
            button = WebDriverWait(driver, 3).until(
                EC.element_to_be_clickable((by, selector))
            )
            button.click()
            time.sleep(random.uniform(1.0, 2.0))
        except (TimeoutException, NoSuchElementException):
            continue


def wait_for_manual_verification(driver: webdriver.Chrome, message: str) -> None:
    """Pause execution and wait for the user to complete verification in the browser."""
    print("\n" + "!" * 70)
    print("MANUAL VERIFICATION REQUIRED")
    print("!" * 70)
    print(message)
    print("\nPlease complete the verification in the Chrome window, then")
    print("press ENTER here to continue the pipeline...")
    print("!" * 70 + "\n")
    input("Press ENTER after completing verification: ")
    print("Resuming pipeline...")