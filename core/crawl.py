"""Web search and page fetching utilities using the Python standard library."""
from __future__ import annotations

import hashlib
import html
from html.parser import HTMLParser
from pathlib import Path
from typing import List, Optional, Tuple
from urllib.parse import quote_plus, urlparse, parse_qs
from urllib.request import Request, urlopen
from urllib.error import URLError

USER_AGENT = "MyLocalAI/0.1 (+https://example.local)"
TIMEOUT = 10
MAX_BYTES = 2 * 1024 * 1024


class SearchResultParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.results: List[Tuple[str, str]] = []
        self._current_href: Optional[str] = None
        self._capture = False
        self._buffer: List[str] = []

    def handle_starttag(self, tag, attrs):
        if tag != "a":
            return
        href = dict(attrs).get("href")
        if not href:
            return
        parsed = self._normalize_href(href)
        if not parsed:
            return
        self._current_href = parsed
        self._capture = True
        self._buffer = []

    def handle_endtag(self, tag):
        if tag == "a" and self._capture and self._current_href:
            title = html.unescape("".join(self._buffer).strip())
            if title:
                self.results.append((title, self._current_href))
            self._current_href = None
            self._capture = False
            self._buffer = []

    def handle_data(self, data):
        if self._capture:
            self._buffer.append(data)

    @staticmethod
    def _normalize_href(href: str) -> Optional[str]:
        if href.startswith("/url?"):
            parsed = parse_qs(urlparse(href).query)
            target = parsed.get("q", [None])[0]
            if target and target.startswith(("http://", "https://")):
                return target
        if href.startswith("http://") or href.startswith("https://"):
            return href
        return None


class TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.text_parts: List[str] = []
        self._skip_stack: List[str] = []
        self._block_tags = {"p", "div", "article", "section", "li", "h1", "h2", "h3"}
        self._skip_tags = {"script", "style", "nav", "footer", "header", "noscript"}

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in self._skip_tags:
            self._skip_stack.append(tag)
        elif tag in self._block_tags:
            self.text_parts.append("\n")

    def handle_endtag(self, tag):
        tag = tag.lower()
        if self._skip_stack and self._skip_stack[-1] == tag:
            self._skip_stack.pop()
        elif tag in self._block_tags:
            self.text_parts.append("\n")

    def handle_data(self, data):
        if self._skip_stack:
            return
        text = data.strip()
        if text:
            self.text_parts.append(html.unescape(text) + " ")

    def get_text(self) -> str:
        raw = "".join(self.text_parts)
        lines = [line.strip() for line in raw.splitlines()]
        filtered = [line for line in lines if line]
        return "\n".join(filtered)


def _request(url: str) -> bytes:
    req = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(req, timeout=TIMEOUT) as resp:
        data = resp.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise ValueError("Response too large")
        return data


def google_search(query: str, limit: int = 5) -> List[Tuple[str, str]]:
    url = f"https://www.google.com/search?q={quote_plus(query)}&num={limit}"
    try:
        html_bytes = _request(url)
    except Exception:
        return []
    parser = SearchResultParser()
    parser.feed(html_bytes.decode("utf-8", errors="ignore"))
    return parser.results[:limit]


def ddg_search(query: str, limit: int = 5) -> List[Tuple[str, str]]:
    url = f"https://duckduckgo.com/html/?q={quote_plus(query)}&num={limit}"
    try:
        html_bytes = _request(url)
    except Exception:
        return []
    parser = SearchResultParser()
    parser.feed(html_bytes.decode("utf-8", errors="ignore"))
    return parser.results[:limit]


def fetch_url(url: str) -> Optional[str]:
    if not url.startswith(("http://", "https://")):
        return None
    try:
        data = _request(url)
    except (URLError, ValueError):
        return None
    return data.decode("utf-8", errors="ignore")


def clean_html(html_text: str) -> str:
    extractor = TextExtractor()
    extractor.feed(html_text)
    return extractor.get_text()


def cache_filename(base_dir: Path, url: str) -> Path:
    digest = hashlib.sha256(url.encode("utf-8")).hexdigest()
    return base_dir / f"{digest}.txt"
