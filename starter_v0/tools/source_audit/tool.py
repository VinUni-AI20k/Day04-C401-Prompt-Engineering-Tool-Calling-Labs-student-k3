from __future__ import annotations

from collections import Counter
from typing import Any
from urllib.parse import urlsplit, urlunsplit

from tools._shared import domain


def _canonical_url(value: str) -> str:
    value = (value or "").strip()
    if not value:
        return ""
    try:
        parts = urlsplit(value)
        path = parts.path.rstrip("/") or "/"
        return urlunsplit((
            parts.scheme.lower(),
            parts.netloc.lower().removeprefix("www."),
            path,
            parts.query,
            "",
        ))
    except ValueError:
        return value


def audit_sources(
    items: list[dict[str, Any]] | None = None,
    min_unique_sources: int = 3,
) -> dict[str, Any]:
    """Audit source diversity and basic URL hygiene for research items."""
    items = items or []
    threshold = max(1, int(min_unique_sources))

    urls: list[str] = []
    sources: list[str] = []
    missing_url_count = 0
    missing_source_count = 0

    for item in items:
        raw_url = str(item.get("url") or "").strip()
        canonical_url = _canonical_url(raw_url)
        if canonical_url:
            urls.append(canonical_url)
        else:
            missing_url_count += 1

        source = str(item.get("source") or domain(raw_url) or "").strip().lower()
        source = source.removeprefix("www.")
        if source:
            sources.append(source)
        else:
            missing_source_count += 1

    url_counts = Counter(urls)
    source_counts = Counter(sources)
    duplicate_urls = sorted(url for url, count in url_counts.items() if count > 1)
    unique_sources = sorted(source_counts)
    diversity_ok = len(unique_sources) >= threshold

    warnings: list[str] = []
    if missing_url_count:
        warnings.append(f"{missing_url_count} item(s) are missing a URL.")
    if duplicate_urls:
        warnings.append(f"{len(duplicate_urls)} duplicate URL(s) detected.")
    if not diversity_ok:
        warnings.append(
            f"Only {len(unique_sources)} unique source(s); expected at least {threshold}."
        )

    return {
        "tool": "source_audit",
        "item_count": len(items),
        "unique_source_count": len(unique_sources),
        "unique_sources": unique_sources,
        "source_counts": dict(sorted(source_counts.items())),
        "duplicate_urls": duplicate_urls,
        "missing_url_count": missing_url_count,
        "missing_source_count": missing_source_count,
        "min_unique_sources": threshold,
        "diversity_ok": diversity_ok,
        "warnings": warnings,
    }
