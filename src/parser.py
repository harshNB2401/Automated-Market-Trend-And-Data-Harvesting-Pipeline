import re


def parse_engagement(text: str) -> int:
    if not text:
        return 0

    cleaned = text.lower().strip()
    if "and others" in cleaned:
        return 1

    match = re.search(r"([\d,.]+)\s*([km]?)", cleaned)
    if not match:
        return 0

    raw_num, suffix = match.groups()
    try:
        value = float(raw_num.replace(",", ""))
    except ValueError:
        return 0

    multiplier = {"k": 1_000, "m": 1_000_000}.get(suffix, 1)
    return int(value * multiplier)


def compute_trending_score(likes_count: int, comments_count: int) -> int:
    return likes_count + (comments_count * 2)