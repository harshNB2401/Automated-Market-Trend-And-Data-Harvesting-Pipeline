import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "output"
DEFAULT_KEYWORDS = ("skirts", "lehenga", "kurti", "saree", "bodycon", "kaftan")


@dataclass(frozen=True)
class PipelineConfig:
    username: str
    password: str
    keywords: tuple[str, ...] = ()
    min_likes: int = 100
    reels_only: bool = False
    max_posts: int = 10
    max_scroll_attempts: int = 5
    page_timeout_sec: int = 120
    headless: bool = False
    chromedriver_path: str | None = None
    posts_per_keyword: int = 5

    @classmethod
    def from_env(cls) -> "PipelineConfig":
        username = os.getenv("IG_USERNAME", "").strip()
        password = os.getenv("IG_PASSWORD", "").strip()
        if not username or not password:
            raise ValueError(
                "Missing credentials. Set IG_USERNAME and IG_PASSWORD in your .env file."
            )

        driver_path = os.getenv("CHROMEDRIVER_PATH", "").strip() or None
        keyword_value = os.getenv("KEYWORDS")
        keywords = tuple(
            dict.fromkeys(
                keyword.strip()
                for keyword in (
                    keyword_value.split(",")
                    if keyword_value is not None
                    else DEFAULT_KEYWORDS
                )
                if keyword.strip()
            )
        )

        return cls(
            username=username,
            password=password,
            keywords=keywords,
            min_likes=int(os.getenv("MIN_LIKES", "100")),
            reels_only=os.getenv("REELS_ONLY", "false").lower() == "true",
            max_posts=int(os.getenv("MAX_POSTS", "10")),
            posts_per_keyword=int(os.getenv("POSTS_PER_KEYWORD", "5")),
            page_timeout_sec=int(os.getenv("PAGE_TIMEOUT_SEC", "120")),
            headless=os.getenv("HEADLESS", "false").lower() == "true",
            chromedriver_path=driver_path,
        )