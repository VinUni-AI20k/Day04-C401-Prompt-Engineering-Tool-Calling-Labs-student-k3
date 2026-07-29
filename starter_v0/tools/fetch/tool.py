from __future__ import annotations

import os
import re
from typing import Any

import requests

from tools._shared import TIMEOUT, domain, err


def _firecrawl_fetch(url: str) -> dict[str, Any]:
    """Original Firecrawl-based fetch (requires FIRECRAWL_API_KEY)."""
    key = os.getenv("FIRECRAWL_API_KEY")
    if not key:
        raise RuntimeError("Missing FIRECRAWL_API_KEY env var")
    response = requests.post(
        "https://api.firecrawl.dev/v1/scrape",
        json={"url": url, "formats": ["markdown"]},
        headers={"Authorization": f"Bearer {key}"},
        timeout=60,
    )
    response.raise_for_status()
    data = response.json().get("data", {})
    meta = data.get("metadata", {}) or {}
    return {"tool": "read_url", "url": url, "items": [{
        "title": meta.get("title") or url,
        "url": meta.get("sourceURL") or url,
        "source": domain(url),
        "summary": (data.get("markdown") or "")[:4000],
    }]}


def _html_to_text(html: str) -> str:
    """Simple HTML-to-text conversion without external dependencies."""
    # Remove script and style blocks
    text = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", html, flags=re.DOTALL | re.IGNORECASE)
    # Convert common block elements to newlines
    text = re.sub(r"<(br|hr|/p|/div|/h[1-6]|/li|/tr)[^>]*>", "\n", text, flags=re.IGNORECASE)
    # Remove remaining HTML tags
    text = re.sub(r"<[^>]+>", " ", text)
    # Decode common HTML entities
    text = text.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
    text = text.replace("&quot;", '"').replace("&#39;", "'").replace("&nbsp;", " ")
    # Collapse whitespace
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _requests_fetch(url: str) -> dict[str, Any]:
    """Free fallback: fetch URL using plain requests + HTML-to-text."""
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                       "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    }
    response = requests.get(url, headers=headers, timeout=60, allow_redirects=True)
    response.raise_for_status()
    html = response.text

    # Extract title from <title> tag
    title_match = re.search(r"<title[^>]*>(.*?)</title>", html, re.DOTALL | re.IGNORECASE)
    title = re.sub(r"<[^>]+>", "", title_match.group(1)).strip() if title_match else url

    # Convert HTML to plain text
    text_content = _html_to_text(html)

    return {"tool": "read_url", "url": url, "items": [{
        "title": title,
        "url": url,
        "source": domain(url),
        "summary": text_content[:4000],
    }]}


def read_url(url: str = "") -> dict[str, Any]:
    try:
        if os.getenv("FIRECRAWL_API_KEY"):
            return _firecrawl_fetch(url)
        # Fallback: free requests-based fetch
        return _requests_fetch(url)
    except Exception as exc:
        return err("read_url", exc)
