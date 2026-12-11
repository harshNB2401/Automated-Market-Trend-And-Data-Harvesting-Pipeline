# Automated Market Trend & Data Harvesting Pipeline

An end-to-end Python + Selenium automation pipeline that scrapes, ranks, and exports the top 5 most-engaged Instagram Reels/posts across fashion keywords (`bodycon`, `kaftan`, `lehenga`, `kurti`, `skirts`) and many more.

--- 

## What It Does

1. **Logs into Instagram** securely using credentials from `.env` (never hardcoded)
2. **Handles security checks** — pauses for manual verification (bot check, 2FA, email PIN), then saves your session so future runs skip login
3. **Searches each keyword sequentially** on Instagram tag pages
4. **Parses like counts** including `K`/`M` abbreviations (e.g., `1.2K` → 1200)
5. **Ranks top 5 posts per keyword** by engagement and extracts: keyword, rank, creator, caption, likes, post URL

--- 

## 📊 Sample Output (Anonymized)

| Keyword | Rank | Creator | Likes | Type |
|---------|------|---------|-------|------|
| bodycon | 1 | @fashion_creator_01 | 125,400 | Post |
| kaftan | 1 | @boho_chic_01 | 142,000 | Reel |
| lehenga | 1 | @bridal_dreams_01 | 210,000 | Post |
| kurti | 1 | @ethnic_wear_01 | 95,000 | Post |
| skirts | 1 | @skirt_love_01 | 132,000 | Reel |

Full sample data: `output/sample_output.json` and `output/sample_output.csv`
6. **Exports results** to `output/trending_posts.json`, `output/trending_posts.csv`, and `output/trending_posts.txt`
7. **Prints formatted summary tables** to the terminal after each keyword

---

## 🚀 Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Configure credentials
copy .env.example .env
# Edit .env and set IG_USERNAME and IG_PASSWORD

# 3. Run the pipeline
python -m src.main
```

First run: Chrome opens, you complete any Instagram security check in the browser, press ENTER, and your session is saved. Subsequent runs skip login entirely.

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|------------|
| Language | Python 3.10+ |
| Browser Automation | Selenium 4.18+ |
| Config Management | python-dotenv 1.0+ |
| Data Export | JSON + CSV + TXT |

---

## 📁 Project Structure

```
src/
├── __init__.py      # Package marker
├── browser.py       # ChromeDriver, session cookies, popup dismissal
├── config.py        # .env loading + PipelineConfig
├── main.py          # Pipeline entry point + report export
├── parser.py        # K/M engagement normalization + scoring
└── scraper.py       # Human-like login, challenge detection, scraping
```

---

## 🔐 Security

- ✅ **Zero hardcoded passwords** — all secrets via `os.getenv()`
- ✅ `.env` is gitignored — never commit real credentials
- ✅ Session cookies and ChromeDriver binary are gitignored
- ✅ Legacy script with hardcoded creds (`insta_bot.py`) is excluded

---

**Run `python -m src.main` to harvest trending Instagram fashion data.**
=======
# 📈 Automated Market Trend & Data Harvesting Pipeline

A powerful Automated Market Trend & Data Harvesting Pipeline built in collaboration with **Mathis**, a Belgian entrepreneur, for use in the **clothing brand industry** to detect viral posts and micro-trends early from Instagram Explore.

---

## 🔍 Features
- Auto login to Instagram with anti-detection Chrome settings
- Scrapes posts and Reels from Instagram Explore page
- Extracts top trending content based on likes + comments
- Outputs a clean `trending_posts.txt` file with timestamp

---

## 📸 Sample Output

Username: yelaa_howw
Post Date: 2025-07-09
Post Type: Post
Likes: 424,846
Comments: Unknown
Trending Score: 424846


---

## 💻 Tech Stack
- Python
- Selenium WebDriver
- ChromeDriver
- XPath automation

---

## 🚀 How to Run the Bot

1. Clone the repo:
```bash
git clone https://github.com/YOUR_USERNAME/Insta-Scraper-Bot.git
cd Insta-Scraper-Bot

2. Install dependencies:

pip install selenium

3.Update this in insta_bot.py:
USERNAME, PASSWORD

CHROMEDRIVER_PATH

4.Run:
python insta_bot.py


📸 Sample Output

1. Link: https://www.instagram.com/p/DL4UezAT8z_/
   Username: yelaa_howw
   Post Date: 2025-07-09
   Post Type: Post
   Likes: 424,846
   Comments: Unknown
   Trending Score: 424846

👤 Built By
Harsh Bochageri
In collaboration with Mathis Le Compte(Entrepreneur, Belgium)
>>>>>>> a2a8c99ad826282b232195c886d63876d3224b90
