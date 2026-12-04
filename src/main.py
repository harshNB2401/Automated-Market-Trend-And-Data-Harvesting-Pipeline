from datetime import datetime
import csv
import json
from .browser import create_driver
from .config import OUTPUT_DIR, PipelineConfig
from .scraper import harvest_trending_posts, login


def print_keyword_summary(keyword: str, posts: list[dict]) -> None:
    """Print a clean formatted summary table for a single keyword's top results."""
    print(f"\n{'='*80}")
    print(f"TOP 5 RESULTS FOR KEYWORD: '{keyword.upper()}'")
    print(f"{'='*80}")
    print(f"{'Rank':<6} {'Creator':<25} {'Likes':<12} {'Post URL'}")
    print(f"{'-'*6} {'-'*25} {'-'*12} {'-'*40}")
    for p in posts:
        rank = p.get("rank", 0)
        creator = p.get("creator_name", "Unknown")[:24]
        likes = p.get("likes_count", 0)
        url = p.get("post_url", "")
        print(f"{rank:<6} @{creator:<24} {likes:<12} {url}")
    print(f"{'='*80}\n")


def save_outputs(posts: list[dict]) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # JSON export
    json_path = OUTPUT_DIR / "trending_posts.json"
    with json_path.open("w", encoding="utf-8") as jf:
        json.dump({"generated_at": generated_at, "count": len(posts), "posts": posts}, jf, indent=2)

    # CSV export
    csv_path = OUTPUT_DIR / "trending_posts.csv"
    csv_fields = [
        "keyword", "rank", "creator_name", "reel_or_post_name",
        "likes_count", "post_url", "post_type", "post_date",
        "caption", "hashtags", "trending_score",
    ]
    with csv_path.open("w", encoding="utf-8", newline="") as cf:
        writer = csv.DictWriter(cf, fieldnames=csv_fields, extrasaction="ignore")
        writer.writeheader()
        for p in posts:
            row = {f: p.get(f, "") for f in csv_fields}
            if isinstance(row.get("hashtags"), list):
                row["hashtags"] = ",".join(row["hashtags"])
            writer.writerow(row)

    # TXT export (human-readable)
    txt_path = OUTPUT_DIR / "trending_posts.txt"
    lines = [f"Top {len(posts)} Trending Posts/Reels (as of {generated_at})", "-" * 60]
    for idx, p in enumerate(posts, 1):
        lines.append(
            f"{idx}. [{p.get('post_type', 'Post')}] @{p.get('creator_name', 'Unknown')} | Score: {p.get('trending_score', 0)} "
            f"(Likes: {p.get('likes_count', 0)}, Comments: {p.get('comments_count', 0)}) | {p.get('post_url', '')}"
        )
        if p.get("keyword"):
            lines.append(f"   Keyword: {p['keyword']}")
        if p.get("caption"):
            lines.append(f"   Caption: {p['caption']}")
        if p.get("hashtags"):
            lines.append(f"   Hashtags: {', '.join('#' + tag for tag in p['hashtags'])}")
    txt_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nSaved reports to:\n  - {json_path}\n  - {csv_path}\n  - {txt_path}")


def main() -> None:
    config = PipelineConfig.from_env()
    driver = create_driver(
        headless=config.headless,
        chromedriver_path=config.chromedriver_path,
    )
    try:
        print("Authenticating...")
        login(driver, config)

        print("Harvesting trending posts...")
        all_posts = harvest_trending_posts(driver, config)

        # Print per-keyword summaries
        for keyword in config.keywords:
            keyword_posts = [p for p in all_posts if p.get("keyword") == keyword]
            if keyword_posts:
                print_keyword_summary(keyword, keyword_posts)

        save_outputs(all_posts)
    finally:
        print("Closing browser cleanly...")
        driver.quit()


if __name__ == "__main__":
    main()