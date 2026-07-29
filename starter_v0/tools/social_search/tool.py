from __future__ import annotations

import os
import re
from typing import Any

import requests

from tools._shared import TIMEOUT, err


def _twitter_get(path: str, params: dict[str, Any]) -> dict[str, Any]:
    key = os.getenv("RAPIDAPI_KEY")
    host = os.getenv("RAPIDAPI_TWITTER_HOST", "twitter-api45.p.rapidapi.com")
    if not key:
        raise RuntimeError("Missing RAPIDAPI_KEY env var")
    response = requests.get(
        f"https://{host}{path}",
        params=params,
        headers={"x-rapidapi-key": key, "x-rapidapi-host": host},
        timeout=TIMEOUT,
    )
    response.raise_for_status()
    return response.json()


def _tweet_item(raw: dict[str, Any]) -> dict[str, Any]:
    handle = raw.get("screen_name") or (raw.get("author") or {}).get("screen_name") or ""
    tweet_id = raw.get("tweet_id") or raw.get("id") or ""
    text = (raw.get("text") or "").strip()
    return {
        "title": text.split("\n")[0][:120],
        "summary": text,
        "url": f"https://x.com/{handle}/status/{tweet_id}" if handle and tweet_id else "",
        "source": f"@{handle}" if handle else "x.com",
        "date": raw.get("created_at"),
        "metrics": {"favorites": raw.get("favorites"), "retweets": raw.get("retweets"), "views": raw.get("views")},
    }


def _tweets_from(data: dict[str, Any], limit: int) -> list[dict[str, Any]]:
    raw_items = data.get("timeline") or data.get("tweets") or []
    items = [_tweet_item(item) for item in raw_items if item.get("tweet_id") or item.get("id")]
    return items[: int(limit or 5)]


def _nitter_search(query: str, limit: int) -> list[dict[str, Any]]:
    """Free fallback: search tweets via Nitter instances."""
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                       "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    }

    nitter_hosts = [
        "nitter.privacydev.net",
        "nitter.poast.org",
        "nitter.1d4.us",
    ]

    html = None
    for host in nitter_hosts:
        try:
            response = requests.get(
                f"https://{host}/search",
                params={"f": "tweets", "q": query},
                headers=headers,
                timeout=TIMEOUT,
                allow_redirects=True,
            )
            if response.status_code == 200:
                html = response.text
                break
        except Exception:
            continue

    items: list[dict[str, Any]] = []

    if html:
        # Parse Nitter search results
        tweet_blocks = re.findall(
            r'<div class="timeline-item[^"]*"[^>]*>(.*?)</div>\s*</div>\s*</div>',
            html,
            re.DOTALL,
        )
        for block in tweet_blocks[:int(limit or 5)]:
            # Extract username
            user_match = re.search(r'<a class="username"[^>]*>@([^<]*)</a>', block)
            handle = user_match.group(1).strip() if user_match else ""

            # Extract tweet text
            text_match = re.search(r'<div class="tweet-content[^"]*"[^>]*>(.*?)</div>', block, re.DOTALL)
            text = re.sub(r"<[^>]+>", "", text_match.group(1)).strip() if text_match else ""

            # Extract date
            date_match = re.search(r'<span class="tweet-date"[^>]*><a[^>]*title="([^"]*)"', block)
            date = date_match.group(1) if date_match else None

            # Extract tweet link
            link_match = re.search(r'<a class="tweet-link"[^>]*href="([^"]*)"', block)
            tweet_url = ""
            if link_match:
                tweet_path = link_match.group(1)
                id_match = re.search(r"/status/(\d+)", tweet_path)
                if id_match:
                    tweet_id = id_match.group(1)
                    tweet_url = f"https://x.com/{handle}/status/{tweet_id}"

            if text:
                items.append({
                    "title": text.split("\n")[0][:120],
                    "summary": text,
                    "url": tweet_url,
                    "source": f"@{handle}" if handle else "x.com",
                    "date": date,
                    "metrics": {"favorites": None, "retweets": None, "views": None},
                })

    # If Nitter didn't work, return a helpful message
    if not items:
        items.append({
            "title": f"No tweet results found for '{query}'",
            "summary": f"Could not search tweets for '{query}'. "
                       f"Nitter instances may be down. Try adding RAPIDAPI_KEY to .env for reliable access, "
                       f"or search on https://x.com/search?q={query} directly.",
            "url": f"https://x.com/search?q={query}",
            "source": "x.com",
            "date": None,
            "metrics": {"favorites": None, "retweets": None, "views": None},
        })

    return items


def search_tweets(query: str = "", search_type: str = "Latest", limit: int = 5) -> dict[str, Any]:
    try:
        if os.getenv("RAPIDAPI_KEY"):
            data = _twitter_get("/search.php", {"query": query, "search_type": search_type})
            return {"tool": "search_tweets", "query": query, "search_type": search_type, "items": _tweets_from(data, limit)}
        # Fallback: free Nitter search
        items = _nitter_search(query, limit)
        return {"tool": "search_tweets", "query": query, "search_type": search_type, "items": items}
    except Exception as exc:
        return err("search_tweets", exc)
