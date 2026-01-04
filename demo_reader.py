"""Standalone demo for `jina_web_reader` to avoid requiring `fastmcp`.

Run with:
    python demo_reader.py
"""
from jina_web_reader import JinaWebReader


def main():
    urls = ["https://example.com"]
    reader = JinaWebReader()
    docs = reader.read(urls)
    for d in docs:
        if d.get("error"):
            print(f"ERROR downloading {d['uri']}: {d['error']}")
        else:
            print(f"URI: {d['uri']} | Status: {d['status_code']} | Len: {len(d['text'])}")
            snippet = d['text'][:300].replace('\n', ' ')
            print(f"Snippet: {snippet}")


if __name__ == '__main__':
    main()
