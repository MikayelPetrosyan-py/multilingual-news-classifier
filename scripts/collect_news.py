"""Optional Aravot collection. Review site terms and reuse rights before running."""

import argparse
import csv
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

BASE = "https://www.aravot.am/"
AGENT = "ArmenianNewsClassifier/1.0"
CATEGORIES = ("politics", "culture", "sport")
ARTICLE_PATH = re.compile(r"^/\d{4}/\d{2}/\d{2}/\d+/?$")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=20, help="Maximum articles per category")
    parser.add_argument("--delay", type=float, default=3, help="Minimum seconds between requests")
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()
    if args.limit < 1 or args.delay < 1:
        parser.error("Limit must be positive and delay must be at least one second.")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    output = args.output or Path("data") / f"collected_{stamp}.csv"
    session = requests.Session()
    session.headers["User-Agent"] = AGENT
    with session:
        response = session.get(urljoin(BASE, "robots.txt"), timeout=30, allow_redirects=False)
        response.raise_for_status()
        if response.status_code != 200:
            raise RuntimeError("Could not verify robots.txt.")
        robots = RobotFileParser()
        robots.parse(response.text.splitlines())
        delay = max(args.delay, robots.crawl_delay(AGENT) or robots.crawl_delay("*") or 0)
        last_request = time.monotonic()

        def fetch(url):
            nonlocal last_request
            if urlsplit(url).netloc != urlsplit(BASE).netloc or not robots.can_fetch(AGENT, url):
                return None
            time.sleep(max(0, delay - (time.monotonic() - last_request)))
            response = session.get(url, timeout=30, allow_redirects=False)
            last_request = time.monotonic()
            if response.status_code != 200:
                return None
            return BeautifulSoup(response.text, "html.parser")

        output.parent.mkdir(parents=True, exist_ok=True)
        seen = set()
        with output.open("x", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=["title", "text", "category", "url", "date"])
            writer.writeheader()
            for category in CATEGORIES:
                count = 0
                for page in range(1, args.limit + 1):
                    suffix = "" if page == 1 else f"page/{page}/"
                    soup = fetch(urljoin(BASE, f"category/news/{category}/{suffix}"))
                    if soup is None:
                        break
                    links = []
                    for anchor in soup.select("a[href]"):
                        parts = urlsplit(urljoin(BASE, anchor["href"]))
                        if parts.netloc == urlsplit(BASE).netloc and ARTICLE_PATH.match(parts.path):
                            url = urlunsplit(("https", parts.netloc, parts.path.rstrip("/") + "/", "", ""))
                            if url not in seen and url not in links:
                                links.append(url)
                    if not links:
                        break
                    for url in links:
                        seen.add(url)
                        article = fetch(url)
                        if article is None:
                            continue
                        heading = article.select_one("h1")
                        body = article.select_one(".entry-content, .post-content, .article-content")
                        if not heading or not body:
                            continue
                        title = heading.get_text(" ", strip=True)
                        text = "\n".join(p.get_text(" ", strip=True) for p in body.select("p"))
                        if not title or not text:
                            continue
                        date = "-".join(urlsplit(url).path.strip("/").split("/")[:3])
                        writer.writerow(dict(title=title, text=text, category=category, url=url, date=date))
                        handle.flush()
                        count += 1
                        if count >= args.limit:
                            break
                    if count >= args.limit:
                        break
                print(f"{category}: {count}")
    print(f"Saved {output}. Review labels and extraction before training.")


if __name__ == "__main__":
    main()
