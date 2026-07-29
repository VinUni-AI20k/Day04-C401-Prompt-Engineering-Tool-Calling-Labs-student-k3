from __future__ import annotations

import os
import re
from typing import Any

import requests

from tools._shared import TIMEOUT, err


def _user_agent() -> str:
    return os.getenv("ARXIV_USER_AGENT", "AI20k-Day04-Research-Agent/1.0 (educational lab; contact: local)")


def _strip_html(text: str) -> str:
    return re.sub(r"<[^>]+>", "", text or "")


def wikipedia_search(query: str = "", lang: str = "vi", max_results: int = 3) -> dict[str, Any]:
    try:
        lang = (lang or "vi").strip().lower()
        max_results = max(1, min(int(max_results or 3), 10))
        response = requests.get(
            f"https://{lang}.wikipedia.org/w/rest.php/v1/search/page",
            params={"q": query, "limit": max_results},
            headers={"User-Agent": _user_agent()},
            timeout=TIMEOUT,
        )
        response.raise_for_status()
        pages = response.json().get("pages", [])
        items = [{
            "title": page.get("title"),
            "url": f"https://{lang}.wikipedia.org/wiki/{(page.get('key') or '').replace(' ', '_')}",
            "source": f"{lang}.wikipedia.org",
            "summary": _strip_html(page.get("excerpt") or page.get("description") or ""),
        } for page in pages]
        return {"tool": "wikipedia_search", "query": query, "lang": lang, "items": items}
    except Exception as exc:
        return err("wikipedia_search", exc)
