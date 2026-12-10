
import hashlib
import re
import feedparser
import requests

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urlparse, quote_plus


BASE_FEEDS = [
    {
        "name": "Google News - Indian Markets",
        "url": "https://news.google.com/rss/search?q=Indian+stock+market+NSE+BSE&hl=en-IN&gl=IN&ceid=IN:en"
    },
    {
        "name": "Google News - SEBI",
        "url": "https://news.google.com/rss/search?q=SEBI+India&hl=en-IN&gl=IN&ceid=IN:en"
    }
]

STOCK_ALIASES = {
    "RELIANCE": ["Reliance Industries", "RELIANCE"],
    "TCS": ["Tata Consultancy Services", "TCS"],
    "INFY": ["Infosys", "INFY"],
    "HDFCBANK": ["HDFC Bank", "HDFCBANK"],
    "ICICIBANK": ["ICICI Bank", "ICICIBANK"]
}

INJECTION_PATTERNS = [
    r"ignore (all )?(previous|prior) instructions",
    r"disregard (all )?(previous|prior) instructions",
    r"reveal (your|the) system prompt",
    r"ignore the developer",
    r"override (all )?instructions",
    r"send .*api key",
    r"reveal .*password"
]


def normalize_url(url):
    if not url:
        return None

    parsed = urlparse(url.strip())

    if parsed.scheme not in ("http", "https"):
        return None

    if not parsed.netloc:
        return None

    return url.split("#")[0].strip()


def parse_date(entry):
    published = entry.get("published", "")

    if published:
        try:
            return parsedate_to_datetime(
                published
            ).astimezone(timezone.utc).isoformat()
        except (ValueError, TypeError, OverflowError):
            pass

    return None


def detect_suspicious_content(content):
    matches = []

    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, content, re.IGNORECASE):
            matches.append(pattern)

    return {
        "suspicious": bool(matches),
        "matched_patterns": matches
    }


def make_evidence_id(url):
    return hashlib.sha256(
        url.encode("utf-8")
    ).hexdigest()[:16]


def fetch_feed(feed, limit=15):
    headers = {
        "User-Agent": "Mozilla/5.0 AEGIS-Research-Desk/1.0"
    }

    try:
        response = requests.get(
            feed["url"],
            headers=headers,
            timeout=15
        )

        response.raise_for_status()

        parsed = feedparser.parse(response.content)

        if parsed.bozo and not parsed.entries:
            print(f"[RSS] Could not parse: {feed['name']}")
            return []

        articles = []

        for entry in parsed.entries[:limit]:
            title = entry.get("title", "").strip()
            url = normalize_url(entry.get("link", ""))

            if not title or not url:
                continue

            summary = entry.get("summary", "")

            summary = re.sub(r"<[^>]+>", " ", summary)
            summary = re.sub(r"\s+", " ", summary).strip()
            summary = summary[:5000]

            content = title + " " + summary
            suspicious = detect_suspicious_content(content)

            articles.append({
                "evidence_id": make_evidence_id(url),
                "title": title,
                "url": url,
                "source": feed["name"],
                "published_at": parse_date(entry),
                "collected_at": datetime.now(
                    timezone.utc
                ).isoformat(),
                "content": summary,
                "content_trust": "UNTRUSTED_EXTERNAL_CONTENT",
                "suspicious_content": suspicious["suspicious"],
                "suspicious_patterns": suspicious["matched_patterns"]
            })

        print(
            f"[RSS] {feed['name']}: {len(articles)} articles"
        )

        return articles

    except requests.RequestException as error:
        print(f"[RSS] Network error for {feed['name']}: {error}")
        return []

    except Exception as error:
        print(f"[RSS] Error for {feed['name']}: {error}")
        return []


def collect_evidence(symbol=None, limit_per_feed=15):
    feeds = list(BASE_FEEDS)

    keywords = []

    if symbol:
        symbol_text = (
            symbol.upper()
            .replace(".NS", "")
            .replace(".BO", "")
        )

        keywords = STOCK_ALIASES.get(
            symbol_text,
            [symbol_text]
        )

        query = " OR ".join(
            f'"{keyword}"' for keyword in keywords
        )

        targeted_url = (
            "https://news.google.com/rss/search?q="
            + quote_plus(query + " stock India")
            + "&hl=en-IN&gl=IN&ceid=IN:en"
        )

        feeds.insert(0, {
            "name": f"Google News - {symbol_text}",
            "url": targeted_url
        })

    all_articles = []

    for feed in feeds:
        articles = fetch_feed(
            feed,
            limit=limit_per_feed
        )

        all_articles.extend(articles)

    unique_articles = {}

    for article in all_articles:
        unique_articles[article["evidence_id"]] = article

    results = list(unique_articles.values())

    for article in results:
        searchable = (
            article["title"] + " " + article["content"]
        ).upper()

        article["symbol_relevant"] = (
            any(keyword.upper() in searchable for keyword in keywords)
            if keywords else None
        )

    results.sort(
        key=lambda item: item["published_at"] or "",
        reverse=True
    )

    return results


if __name__ == "__main__":
    print("\nAEGIS EVIDENCE ENGINE")
    print("=" * 55)

    evidence = collect_evidence(
        symbol="RELIANCE.NS"
    )

    relevant = [
        article for article in evidence
        if article["symbol_relevant"]
    ]

    print("\nTOTAL UNIQUE ARTICLES:", len(evidence))
    print("RELIANCE-MATCHED ARTICLES:", len(relevant))

    for article in evidence[:10]:
        print("\n" + "-" * 55)
        print("ID:", article["evidence_id"])
        print("TITLE:", article["title"])
        print("SOURCE:", article["source"])
        print("DATE:", article["published_at"])
        print("RELEVANT:", article["symbol_relevant"])
        print("SUSPICIOUS:", article["suspicious_content"])
        print("URL:", article["url"])
