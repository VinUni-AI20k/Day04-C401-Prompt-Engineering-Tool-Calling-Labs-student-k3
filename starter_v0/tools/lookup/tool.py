from __future__ import annotations

import os
import re
from typing import Any
from urllib.parse import unquote

import requests

from tools._shared import TIMEOUT, domain, err


def _tavily_search(query: str, topic: str, timeframe: str | None, max_results: int) -> dict[str, Any]:
    """Original Tavily-based search (requires TAVILY_API_KEY)."""
    key = os.getenv("TAVILY_API_KEY")
    if not key:
        raise RuntimeError("Missing TAVILY_API_KEY env var")
    body: dict[str, Any] = {"query": query, "topic": topic, "max_results": int(max_results or 5), "search_depth": "basic"}
    if timeframe:
        body["time_range"] = timeframe
    response = requests.post(
        "https://api.tavily.com/search",
        json=body,
        headers={"Authorization": f"Bearer {key}"},
        timeout=TIMEOUT,
    )
    response.raise_for_status()
    data = response.json()
    items = [{
        "title": item.get("title"),
        "url": item.get("url"),
        "source": domain(item.get("url", "")),
        "summary": item.get("content"),
        "score": item.get("score"),
    } for item in data.get("results", [])]
    return {"tool": "web_search", "query": query, "topic": topic, "timeframe": timeframe, "items": items}


def _duckduckgo_search(query: str, topic: str, timeframe: str | None, max_results: int) -> dict[str, Any]:
    """Free DuckDuckGo search fallback — no API key required.

    Strategy:
    1. Try DDG Lite (lighter page, less likely to CAPTCHA)
    2. Fall back to DDG HTML if Lite fails
    """
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                       "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept-Language": "en-US,en;q=0.9",
    }

    items: list[dict[str, Any]] = []

    # --- Approach 1: DDG Lite ---
    try:
        params: dict[str, str] = {"q": query}
        if timeframe and timeframe in ("day", "week", "month"):
            params["df"] = {"day": "d", "week": "w", "month": "m"}.get(timeframe, "")
        resp = requests.post(
            "https://lite.duckduckgo.com/lite/",
            data=params,
            headers=headers,
            timeout=TIMEOUT,
        )
        resp.raise_for_status()
        html = resp.text

        # DDG Lite uses a table layout; extract links and snippets
        # Each result has: a row with the link, then a row with the snippet
        link_rows = re.findall(
            r'<a[^>]+rel="nofollow"[^>]+href="([^"]+)"[^>]*>\s*(.*?)\s*</a>',
            html,
            re.DOTALL,
        )
        snippet_rows = re.findall(
            r'<td[^>]*class="result-snippet"[^>]*>(.*?)</td>',
            html,
            re.DOTALL,
        )

        for i, (url_raw, title_raw) in enumerate(link_rows[:int(max_results or 5)]):
            title = re.sub(r"<[^>]+>", "", title_raw).strip()
            snippet = ""
            if i < len(snippet_rows):
                snippet = re.sub(r"<[^>]+>", "", snippet_rows[i]).strip()

            # DDG may wrap URLs
            url = url_raw
            uddg_match = re.search(r"uddg=([^&]+)", url_raw)
            if uddg_match:
                url = unquote(uddg_match.group(1))

            if title and url and not url.startswith("//duckduckgo.com"):
                items.append({
                    "title": title,
                    "url": url,
                    "source": domain(url),
                    "summary": snippet,
                    "score": None,
                })
    except Exception:
        pass

    # --- Approach 2: DDG HTML (fallback) ---
    if not items:
        try:
            params2: dict[str, str] = {"q": query}
            if timeframe and timeframe in ("day", "week", "month"):
                params2["df"] = {"day": "d", "week": "w", "month": "m"}.get(timeframe, "")
            resp2 = requests.get(
                "https://html.duckduckgo.com/html/",
                params=params2,
                headers=headers,
                timeout=TIMEOUT,
            )
            resp2.raise_for_status()
            html2 = resp2.text

            result_blocks = re.findall(
                r'<a[^>]+class="result__a"[^>]*href="([^"]*)"[^>]*>(.*?)</a>.*?'
                r'<a[^>]+class="result__snippet"[^>]*>(.*?)</a>',
                html2,
                re.DOTALL,
            )
            for url_raw, title_raw, snippet_raw in result_blocks[:int(max_results or 5)]:
                title = re.sub(r"<[^>]+>", "", title_raw).strip()
                snippet = re.sub(r"<[^>]+>", "", snippet_raw).strip()
                url = url_raw
                uddg_match = re.search(r"uddg=([^&]+)", url_raw)
                if uddg_match:
                    url = unquote(uddg_match.group(1))
                if title and url:
                    items.append({
                        "title": title,
                        "url": url,
                        "source": domain(url),
                        "summary": snippet,
                        "score": None,
                    })
        except Exception:
            pass

    # If still empty, provide a useful fallback message
    if not items:
        items.append({
            "title": f"Search results for: {query}",
            "url": f"https://duckduckgo.com/?q={query}",
            "source": "duckduckgo.com",
            "summary": f"DuckDuckGo returned a CAPTCHA or bot-check page — "
                       f"try again later or add TAVILY_API_KEY to .env.",
            "score": None,
        })

    return {"tool": "web_search", "query": query, "topic": topic, "timeframe": timeframe, "items": items}


def web_search(query: str = "", topic: str = "general", timeframe: str | None = "week", max_results: int = 5) -> dict[str, Any]:
    try:
        if os.getenv("TAVILY_API_KEY"):
            return _tavily_search(query, topic, timeframe, max_results)
        # Fallback: free DuckDuckGo search
        return _duckduckgo_search(query, topic, timeframe, max_results)
    except Exception as exc:
        return err("web_search", exc)
