"""Simple Jina-style web reader using `requests`.

This module provides `JinaWebReader`, a lightweight reader inspired by
Jina Reader abstractions. It uses the `requests` library to fetch web
pages and returns a list of document-like dictionaries containing the
downloaded content and metadata.

Usage:
    from jina_web_reader import JinaWebReader

    reader = JinaWebReader(timeout=10)
    docs = reader.read(["https://example.com"])
    for d in docs:
        print(d['uri'], d['status_code'], len(d['text']))

The implementation intentionally avoids a dependency on `jina` so it
can be used easily in this repository. If you want true `jina.Document`
objects, this module can be extended to convert the returned dicts.
"""
from typing import List, Dict, Iterable, Optional
import requests


class JinaWebReader:
    """A minimal web reader that downloads pages using `requests`.

    Methods
    -------
    read(urls) -> List[Dict]:
        Download each URL and return a list of document-like dicts
        with keys: `uri`, `text`, `status_code`, `headers`, `error`.
    """

    def __init__(self, timeout: float = 10.0, user_agent: Optional[str] = None):
        self.timeout = timeout
        self.user_agent = user_agent or (
            "JinaWebReader/1.0 (+https://github.com/jina-ai)"
        )

    def _fetch(self, url: str) -> Dict:
        headers = {"User-Agent": self.user_agent}
        try:
            resp = requests.get(url, headers=headers, timeout=self.timeout)
            # Try to decode text (requests handles encoding detection)
            text = resp.text
            return {
                "uri": url,
                "text": text,
                "status_code": resp.status_code,
                "headers": dict(resp.headers),
                "error": None,
            }
        except requests.RequestException as exc:
            return {
                "uri": url,
                "text": "",
                "status_code": None,
                "headers": {},
                "error": str(exc),
            }

    def read(self, urls: Iterable[str]) -> List[Dict]:
        """Download the given URLs and return document-like dicts.

        Parameters
        ----------
        urls: Iterable[str]
            Iterable of URL strings to download.

        Returns
        -------
        List[Dict]
            A list of dicts with keys `uri`, `text`, `status_code`,
            `headers`, and `error` (None on success).
        """
        docs = []
        for url in urls:
            docs.append(self._fetch(url))
        return docs


__all__ = ["JinaWebReader"]
