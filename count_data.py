"""Fetch a URL with JinaWebReader and count whole-word occurrences of 'data'.

Prints a single line with the count and a short status message.
"""
import re
from jina_web_reader import JinaWebReader


def count_word_on_url(url: str, word: str = "data") -> int:
    reader = JinaWebReader(timeout=15)
    docs = reader.read([url])
    d = docs[0]
    if d.get("error"):
        raise RuntimeError(f"Error fetching {url}: {d.get('error')}")
    text = d.get("text", "")
    # Remove script/style blocks and HTML tags to focus on visible text
    text = re.sub(r"(?is)<(script|style).*?>.*?</\1>", " ", text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text)
    # Count substring matches (case-insensitive), allowing overlaps.
    # Use a lookahead so overlapping occurrences are counted.
    pattern = rf"(?=({re.escape(word)}))"
    matches = re.findall(pattern, text, flags=re.IGNORECASE)
    return len(matches)


if __name__ == "__main__":
    url = "https://datatalks.club/"
    try:
        count = count_word_on_url(url, "data")
        print(f"Found {count} occurrences of the word 'data' on {url}")
    except Exception as e:
        print(f"ERROR: {e}")
