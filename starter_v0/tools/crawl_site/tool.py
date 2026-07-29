from __future__ import annotations

import os
import time
from typing import Any

import requests

from tools._shared import TIMEOUT, domain, err

_POLL_INTERVAL = 3
_MAX_WAIT = 60


def crawl_site(url: str = "", limit: int = 10) -> dict[str, Any]:
    try:
        key = os.getenv("FIRECRAWL_API_KEY")
        if not key:
            raise RuntimeError("Missing FIRECRAWL_API_KEY env var")
        headers = {"Authorization": f"Bearer {key}"}

        response = requests.post(
            "https://api.firecrawl.dev/v1/crawl",
            json={"url": url, "limit": int(limit or 10), "formats": ["markdown"]},
            headers=headers,
            timeout=TIMEOUT,
        )
        response.raise_for_status()
        job_id = response.json().get("id")
        if not job_id:
            raise RuntimeError("No job ID returned from Firecrawl")

        deadline = time.time() + _MAX_WAIT
        while time.time() < deadline:
            time.sleep(_POLL_INTERVAL)
            poll = requests.get(
                f"https://api.firecrawl.dev/v1/crawl/{job_id}",
                headers=headers,
                timeout=TIMEOUT,
            )
            poll.raise_for_status()
            data = poll.json()
            if data.get("status") == "completed":
                items = [
                    {
                        "title": (page.get("metadata") or {}).get("title") or page.get("url", ""),
                        "url": page.get("url", ""),
                        "source": domain(page.get("url", "")),
                        "summary": (page.get("markdown") or "")[:2000],
                    }
                    for page in (data.get("data") or [])
                ]
                return {"tool": "crawl_site", "url": url, "limit": limit, "items": items}

        raise RuntimeError(f"Crawl job {job_id} did not complete within {_MAX_WAIT}s")
    except Exception as exc:
        return err("crawl_site", exc)
