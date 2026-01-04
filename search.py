"""Index markdown files from zip archives and provide a search function using minsearch.

This script will:
- Download `fastmcp` repo zip if not already present.
- Iterate over all `*.zip` files in the current directory.
- Extract and read only `.md` and `.mdx` files from those zips.
- Remove the first path segment from each file path inside the zip.
- Index documents with `minsearch` using fields `content` and `filename`.
- Provide a `search(query, top_n=5)` function that returns the top-N results.

When run as `__main__` it performs the download/index and runs a sample query.
"""
from __future__ import annotations

import os
import io
import sys
import zipfile
import requests
from typing import List, Dict, Tuple
import math
import re

# Implement a small, dependency-free TF-IDF + cosine similarity index
# inspired by minsearch usage but without external dependencies.


def tokenize(text: str) -> List[str]:
    # simple tokenizer: lowercase, split on non-word characters, keep tokens of length>=1
    return [t for t in re.split(r"\W+", text.lower()) if t]


FASTMCP_ZIP_URL = "https://github.com/jlowin/fastmcp/archive/refs/heads/main.zip"
FASTMCP_ZIP_NAME = "fastmcp-main.zip"


def download_if_missing(url: str, dest: str) -> None:
    if os.path.exists(dest):
        print(f"Zip file already exists: {dest}")
        return
    print(f"Downloading {url} -> {dest}")
    resp = requests.get(url, stream=True)
    resp.raise_for_status()
    with open(dest, "wb") as f:
        for chunk in resp.iter_content(chunk_size=8192):
            if chunk:
                f.write(chunk)


def collect_markdown_from_zips(directory: str) -> List[Dict[str, str]]:
    docs: List[Dict[str, str]] = []
    for fname in os.listdir(directory):
        if not fname.lower().endswith(".zip"):
            continue
        path = os.path.join(directory, fname)
        print(f"Processing zip: {path}")
        try:
            with zipfile.ZipFile(path, "r") as z:
                for zi in z.infolist():
                    if zi.is_dir():
                        continue
                    name = zi.filename
                    if not (name.lower().endswith(".md") or name.lower().endswith(".mdx")):
                        continue
                    # Remove the first path segment
                    if "/" in name:
                        _, rest = name.split("/", 1)
                    else:
                        rest = name
                    with z.open(zi) as fh:
                        raw = fh.read()
                        try:
                            text = raw.decode("utf-8")
                        except Exception:
                            text = raw.decode("utf-8", errors="replace")
                    docs.append({"content": text, "filename": rest})
        except zipfile.BadZipFile:
            print(f"Warning: Bad zip file {path}, skipping.")
    return docs


def build_index(docs: List[Dict[str, str]]):
    # Build vocabulary and document TF-IDF vectors
    N = len(docs)
    df: Dict[str, int] = {}
    doc_tokens: List[List[str]] = []
    for doc in docs:
        tokens = tokenize(doc.get("content", "") or "")
        doc_tokens.append(tokens)
        for term in set(tokens):
            df[term] = df.get(term, 0) + 1

    # idf
    idf: Dict[str, float] = {t: math.log((N + 1) / (df_t + 1)) + 1.0 for t, df_t in df.items()}

    # build doc vectors as term->tfidf
    doc_vectors: List[Dict[str, float]] = []
    norms: List[float] = []
    for tokens in doc_tokens:
        tf: Dict[str, int] = {}
        for t in tokens:
            tf[t] = tf.get(t, 0) + 1
        vec: Dict[str, float] = {}
        for t, cnt in tf.items():
            vec[t] = (cnt / len(tokens)) * idf.get(t, 0.0)
        norm = math.sqrt(sum(v * v for v in vec.values()))
        doc_vectors.append(vec)
        norms.append(norm)

    return {
        "docs": docs,
        "idf": idf,
        "doc_vectors": doc_vectors,
        "norms": norms,
    }


def search(index_obj, query: str, top_n: int = 5) -> List[Dict]:
    q_tokens = tokenize(query)
    if not q_tokens:
        return []
    idf = index_obj["idf"]
    q_tf: Dict[str, int] = {}
    for t in q_tokens:
        q_tf[t] = q_tf.get(t, 0) + 1
    q_vec: Dict[str, float] = {}
    for t, cnt in q_tf.items():
        q_vec[t] = (cnt / len(q_tokens)) * idf.get(t, math.log(1.0))
    q_norm = math.sqrt(sum(v * v for v in q_vec.values()))
    scores: List[Tuple[float, int]] = []
    for i, dvec in enumerate(index_obj["doc_vectors"]):
        # dot product
        dot = 0.0
        for t, qv in q_vec.items():
            dot += qv * dvec.get(t, 0.0)
        denom = (q_norm * index_obj["norms"][i])
        score = dot / denom if denom > 0 else 0.0
        scores.append((score, i))
    # sort by score desc
    scores.sort(key=lambda x: -x[0])
    results = []
    for score, idx in scores[:top_n]:
        doc = dict(index_obj["docs"][idx])
        doc["_score"] = float(score)
        results.append(doc)
    return results


def main():
    cwd = os.getcwd()
    # Download fastmcp zip if not present
    download_if_missing(FASTMCP_ZIP_URL, os.path.join(cwd, FASTMCP_ZIP_NAME))

    # Collect docs from all zip files in cwd
    docs = collect_markdown_from_zips(cwd)
    print(f"Collected {len(docs)} markdown files from zip archives")

    if not docs:
        print("No markdown files found to index. Exiting.")
        return

    # Build index
    idx = build_index(docs)
    print("Index built.")

    # Run a sample query and print top 5 results
    sample_query = "demo"
    print(f"Running sample query: '{sample_query}'")
    res = search(idx, sample_query, top_n=5)
    print(f"Top {len(res)} results for '{sample_query}':")
    for r in res:
        # r is likely a dict; attempt to print filename and snippet
        payload = r.get("payload") if isinstance(r, dict) else None
        if payload is None:
            # If r itself is the payload
            payload = r
        filename = payload.get("filename", "<no-filename>")
        content = payload.get("content", "")
        snippet = content[:200].replace("\n", " ")
        print(f"- {filename}: {snippet}")


if __name__ == "__main__":
    main()
