"""Site crawler to scan same-domain pages and count substring occurrences.

Usage (example):
    python site_crawler.py --url https://example.com --word data --max-pages 50 --delay 0.5

Features:
- BFS crawl limited to the same host (optional allow subdomains)
- Respect `robots.txt` if available
- Limits on `max_pages` and `max_depth`
- Counts substring occurrences (case-insensitive, allowing overlaps)
- Outputs total count and per-URL counts
"""
from __future__ import annotations

import time
import re
import argparse
from collections import deque
from typing import Set, Dict, Tuple
from urllib.parse import urlparse, urljoin
import urllib.robotparser as robotparser

from jina_web_reader import JinaWebReader


def allowed_by_robots(base_url: str, user_agent: str = "*") -> robotparser.RobotFileParser:
    rp = robotparser.RobotFileParser()
    parsed = urlparse(base_url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    try:
        rp.set_url(robots_url)
        rp.read()
    except Exception:
        # If robots.txt cannot be read, default to allowing
        rp = robotparser.RobotFileParser()
        rp.parse(["User-agent: *", "Disallow:"])
    return rp


def normalize_link(link: str, base: str) -> str:
    # Join relative links and remove fragments
    joined = urljoin(base, link)
    parsed = urlparse(joined)
    # Remove fragment
    return parsed._replace(fragment="").geturl()


def is_same_host(url: str, base_host: str, allow_subdomains: bool = False) -> bool:
    parsed = urlparse(url)
    host = parsed.netloc
    if host == base_host:
        return True
    if allow_subdomains and host.endswith("." + base_host):
        return True
    return False


def strip_html(text: str) -> str:
    # Very small sanitizer to remove scripts/styles and tags
    text = re.sub(r"(?is)<(script|style).*?>.*?</\1>", " ", text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text


def count_substring(text: str, substring: str) -> int:
    # Case-insensitive, allow overlaps using lookahead
    pattern = rf"(?=({re.escape(substring)}))"
    return len(re.findall(pattern, text, flags=re.IGNORECASE))


def crawl_and_count(start_url: str, substring: str = "data", max_pages: int = 100, max_depth: int = 3, delay: float = 0.0, allow_subdomains: bool = False) -> Tuple[int, Dict[str, int]]:
    parsed = urlparse(start_url)
    base_host = parsed.netloc
    rp = allowed_by_robots(start_url)
    reader = JinaWebReader(timeout=15)

    visited: Set[str] = set()
    counts: Dict[str, int] = {}

    q = deque()
    q.append((start_url, 0))

    while q and len(visited) < max_pages:
        url, depth = q.popleft()
        if url in visited:
            continue
        if depth > max_depth:
            continue
        # Respect robots
        try:
            if not rp.can_fetch("*", url):
                # skip disallowed
                visited.add(url)
                counts[url] = 0
                continue
        except Exception:
            pass

        docs = reader.read([url])
        d = docs[0]
        if d.get("error"):
            counts[url] = 0
            visited.add(url)
            continue

        text = d.get("text", "")
        # Strip HTML to avoid counting inside tags/scripts
        visible = strip_html(text)
        c = count_substring(visible, substring)
        counts[url] = c
        visited.add(url)

        if len(visited) >= max_pages:
            break

        # Find links to follow
        # A basic regex to extract href values
        for match in re.findall(r'href\s*=\s*"([^"]+)"', text, flags=re.IGNORECASE):
            try:
                next_url = normalize_link(match, url)
            except Exception:
                continue
            if not is_same_host(next_url, base_host, allow_subdomains=allow_subdomains):
                continue
            if next_url in visited:
                continue
            q.append((next_url, depth + 1))

        if delay > 0:
            time.sleep(delay)

    total = sum(counts.values())
    return total, counts


def main():
    parser = argparse.ArgumentParser(description="Crawl a site and count substring occurrences.")
    parser.add_argument("--url", required=True, help="Start URL to crawl")
    parser.add_argument("--word", default="data", help="Substring to count (case-insensitive)")
    parser.add_argument("--max-pages", type=int, default=100, help="Maximum pages to fetch")
    parser.add_argument("--max-depth", type=int, default=3, help="Maximum crawl depth")
    parser.add_argument("--delay", type=float, default=0.0, help="Delay between requests (seconds)")
    parser.add_argument("--allow-subdomains", action="store_true", help="Allow crawling subdomains")
    args = parser.parse_args()

    total, counts = crawl_and_count(args.url, substring=args.word, max_pages=args.max_pages, max_depth=args.max_depth, delay=args.delay, allow_subdomains=args.allow_subdomains)
    print(f"Total occurrences of '{args.word}': {total}")
    for u, c in counts.items():
        print(f"{c:4d}  {u}")


if __name__ == "__main__":
    main()
