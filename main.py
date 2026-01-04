from fastmcp import FastMCP
import argparse
from jina_web_reader import JinaWebReader

mcp = FastMCP("MyServer")

@mcp.tool
def add(a: int, b: int) -> int:
    """Add two numbers"""
    return a + b

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="mcp-server runner and demos")
    parser.add_argument("--web-read", "-w", nargs="+", help="One or more URLs to download and print a short summary")
    args = parser.parse_args()

    if args.web_read:
        reader = JinaWebReader()
        docs = reader.read(args.web_read)
        for d in docs:
            if d.get("error"):
                print(f"ERROR downloading {d['uri']}: {d['error']}")
            else:
                text_snippet = d['text'][:200].replace("\n", " ")
                char_len = len(d['text'])  # number of Python string characters (code points)
                byte_len = len(d['text'].encode('utf-8'))  # number of bytes in UTF-8
                word_count = len(d['text'].split())
                print(f"URI: {d['uri']} | Status: {d['status_code']} | Chars: {char_len} | Bytes: {byte_len} | Words: {word_count}")
                print(f"Snippet: {text_snippet}")
                print("---")
    else:
        mcp.run()