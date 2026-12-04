from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import random
from datetime import datetime

# Instagram login details
USERNAME = "__pistonaddictz"
PASSWORD = "#20Sufi04"

# Path to chromedriver
CHROMEDRIVER_PATH = "C:\\chromedriver\\chromedriver\\chromedriver.exe"

# Set up Chrome options with a user-agent and headers to avoid detection
options = webdriver.ChromeOptions()
options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36")
options.add_argument("--disable-blink-features=AutomationControlled")  # Hide automation flags
options.add_experimental_option("excludeSwitches", ["enable-automation"])
options.add_experimental_option("useAutomationExtension", False)

# Start the browser
service = Service(CHROMEDRIVER_PATH)
driver = webdriver.Chrome(service=service, options=options)

# Function to log into Instagram
def login():
    driver.get("https://www.instagram.com/")
    time.sleep(random.uniform(3, 5))  # Random wait to mimic human behavior

    # Check for "Try Again Later" message (indicating a block)
    try:
        error_message = driver.find_element(By.XPATH, "//*[contains(text(), 'Try Again Later')]")
        if error_message:
            raise Exception("Instagram has blocked the bot. Try again later or use a proxy.")
    except:
        pass

    # Enter username
    username_field = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.NAME, "username"))
    )
    username_field.send_keys(USERNAME)

    # Enter password
    password_field = driver.find_element(By.NAME, "password")
    password_field.send_keys(PASSWORD)

    # Click login button
    login_button = driver.find_element(By.XPATH, "//button[@type='submit']")
    login_button.click()

    # Wait for login to finish (skip "Save Info" and "Notifications" prompts)
    time.sleep(random.uniform(5, 7))

# Function to convert likes/comments to a number for sorting
def parse_engagement(text):
    try:
        # Handle "Liked by X and others" case
        if "and others" in text.lower():
            return 1  # Minimum value if exact count isn't available
        # Remove "likes", "comments", and commas, then convert to int
        number = text.replace("likes", "").replace("comments", "").replace(",", "").strip()
        return int(number)
    except:
        return 0

# Function to get top 10 trending posts/Reels from Explore
def get_trending_posts(reels_only=False, min_likes=100):
    driver.get("https://www.instagram.com/explore/")
    time.sleep(random.uniform(5, 7))  # Wait longer for Explore page to load

    # Wait for the Explore page to load by checking for a specific element
    try:
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, "//div[contains(@class, 'x1iyjqo2')]"))
        )
        print("Explore page loaded successfully.")
    except Exception as e:
        print(f"Error: Explore page did not load properly: {e}")
        print("Page source snippet:", driver.page_source[:500])  # Print part of the page source for debugging
        return []

    # Step 1: Collect post links first to avoid stale elements
    post_links = set()  # Use a set to avoid duplicates
    max_scroll_attempts = 5  # Limit the number of scrolls
    scroll_attempts = 0

    print("Collecting post links...")
    while len(post_links) < 20 and scroll_attempts < max_scroll_attempts:  # Collect more than 15 to sort
        try:
            # Find post/Reel links (updated XPath)
            posts = driver.find_elements(By.XPATH, "//a[contains(@href, '/p/') or contains(@href, '/reel/')]")
            print(f"Found {len(posts)} potential post links on this scroll attempt.")

            if not posts:
                print("No posts found on Explore page. Scrolling more...")
                driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(random.uniform(3, 5))
                scroll_attempts += 1
                continue

            # Collect links
            for post in posts:
                try:
                    link = post.get_attribute("href")
                    if link and ("/p/" in link or "/reel/" in link):
                        if reels_only and "/reel/" not in link:
                            continue  # Skip if we only want Reels
                        post_links.add(link)
                except Exception as e:
                    print(f"Error getting link: {e}")
                    continue

            print(f"Found {len(post_links)} unique post links so far...")
            if len(post_links) < 20:
                driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(random.uniform(3, 5))  # Wait for new content to load
                scroll_attempts += 1

        except Exception as e:
            print(f"Error while fetching post links: {e}")
            scroll_attempts += 1
            time.sleep(random.uniform(2, 4))

    if len(post_links) < 15:
        print(f"Could only find {len(post_links)} posts after {max_scroll_attempts} scroll attempts.")
        if len(post_links) == 0:
            print("No posts found. Possible reasons: page structure changed, bot blocked, or page not loaded.")
            print("Page source snippet:", driver.page_source[:500])  # Print part of the page source for debugging

    # Step 2: Process the collected links
    post_data = []
    post_links = list(post_links)

    print("Processing collected posts...")
    for link in post_links:
        try:
            # Visit the post
            driver.get(link)
            time.sleep(random.uniform(3, 5))  # Wait for it to load

            # Try to get the username
            try:
                username = driver.find_element(By.XPATH, "//a[contains(@class, 'x1i10hfl')]").text
            except:
                username = "Unknown"

            # Try to get the post date
            try:
                post_date = driver.find_element(By.XPATH, "//time").get_attribute("datetime")
                post_date = datetime.strptime(post_date, "%Y-%m-%dT%H:%M:%S.%fZ").strftime("%Y-%m-%d")
            except:
                post_date = "Unknown"

            # Try to get likes (updated XPath and fallback)
            try:
                # Look for the likes section
                likes_element = driver.find_element(By.XPATH, "//section[contains(@class, 'x12nagc')]//span[contains(text(), 'like')]")
                likes = likes_element.text
            except:
                # If not found, try clicking "Liked by X and others" to reveal the count
                try:
                    likes_link = driver.find_element(By.XPATH, "//span[contains(text(), 'others')]")
                    likes_link.click()
                    time.sleep(random.uniform(2, 4))
                    likes = driver.find_element(By.XPATH, "//section[contains(@class, 'x12nagc')]//span[contains(text(), 'like')]").text
                except:
                    # Fallback: Use JavaScript to find likes
                    try:
                        likes = driver.execute_script(
                            "return document.querySelector('section.x12nagc span')?.innerText || 'Unknown';"
                        )
                    except:
                        likes = "Unknown"

            # Try to get comment count (updated XPath)
            try:
                # Look for comment count in the post
                comments = driver.find_element(By.XPATH, "//div[contains(@class, 'x1i0vuye')]//span[contains(text(), 'comment')]").text
            except:
                # If not found, try clicking "View all comments" to load it
                try:
                    view_comments = driver.find_element(By.XPATH, "//span[contains(text(), 'View all')]")
                    view_comments.click()
                    time.sleep(random.uniform(2, 4))
                    comments = driver.find_element(By.XPATH, "//div[contains(@class, 'x1i0vuye')]//span[contains(text(), 'comment')]").text
                except:
                    # Fallback: Use JavaScript to find comments
                    try:
                        comments = driver.execute_script(
                            "return document.querySelector('div.x1i0vuye span.xi81zsa')?.innerText || 'Unknown';"
                        )
                    except:
                        comments = "Unknown"

            # Determine post type (Post or Reel)
            post_type = "Reel" if "/reel/" in link else "Post"

            # Calculate a trending score (likes + comments)
            likes_count = parse_engagement(likes)
            comments_count = parse_engagement(comments)
            trending_score = likes_count + comments_count

            # Skip posts with low engagement
            if likes_count < min_likes:
                print(f"Skipping post {link} due to low engagement (likes: {likes_count})")
                continue

            # Save the data
            post_data.append({
                "link": link,
                "username": username,
                "post_date": post_date,
                "likes": likes,
                "comments": comments,
                "post_type": post_type,
                "trending_score": trending_score
            })

        except Exception as e:
            print(f"Error processing post {link}: {e}")
            continue

    # Step 3: Sort by trending score
    post_data.sort(key=lambda x: x["trending_score"], reverse=True)
    post_data = post_data[:10]  # Limit to top 15

    return post_data

# Main program
try:
    print("Starting the Instagram Trend Bot...")
    print("Logging in...")
    login()
    print("Fetching trending posts from Explore...")
    # Set reels_only=True if you only want Reels, False for all posts
    # Set min_likes to filter out low-engagement posts
    trending_posts = get_trending_posts(reels_only=False, min_likes=100)

    # Display the results with timestamp
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"\nTop 10 Trending Posts/Reels from Explore (as of {timestamp}):")
    output_lines = [f"Top 10 Trending Posts/Reels from Explore (as of {timestamp}):"]
    for i, post in enumerate(trending_posts, 1):
        print(f"{i}. Link: {post['link']}")
        print(f"   Username: {post['username']}")
        print(f"   Post Date: {post['post_date']}")
        print(f"   Post Type: {post['post_type']}")
        print(f"   Likes: {post['likes']}")
        print(f"   Comments: {post['comments']}")
        print(f"   Trending Score: {post['trending_score']}\n")
        output_lines.append(f"{i}. Link: {post['link']}")
        output_lines.append(f"   Username: {post['username']}")
        output_lines.append(f"   Post Date: {post['post_date']}")
        output_lines.append(f"   Post Type: {post['post_type']}")
        output_lines.append(f"   Likes: {post['likes']}")
        output_lines.append(f"   Comments: {post['comments']}")
        output_lines.append(f"   Trending Score: {post['trending_score']}\n")

    # Save to a file
    with open("trending_posts.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(output_lines))

finally:
    print("Closing the browser...")
    driver.quit()  # Always close the browser, even if something goes wrong