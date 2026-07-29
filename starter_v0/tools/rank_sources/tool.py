from __future__ import annotations

from datetime import datetime
from typing import Any


TRUST_SCORE = {
    "official": 5,
    "paper": 4,
    "news": 3,
    "social": 2,
    "other": 1,
}


def _timestamp(value: str) -> float:
    if not value:
        return 0.0
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
    except (TypeError, ValueError):
        return 0.0


def rank_sources(items: list[dict[str, Any]] | None = None, prefer_recent: bool = True) -> dict[str, Any]:
    """Rank already-collected sources without network access or side effects."""
    normalized = [dict(item) for item in (items or [])]

    def sort_key(item: dict[str, Any]) -> tuple[int, float]:
        trust = TRUST_SCORE.get(str(item.get("source_type", "other")).lower(), 1)
        recency = _timestamp(str(item.get("published_at", ""))) if prefer_recent else 0.0
        return trust, recency

    ranked = sorted(normalized, key=sort_key, reverse=True)
    for index, item in enumerate(ranked, start=1):
        item["rank"] = index
        item["trust_score"] = TRUST_SCORE.get(str(item.get("source_type", "other")).lower(), 1)
    return {"tool": "rank_sources", "prefer_recent": prefer_recent, "items": ranked, "item_count": len(ranked)}
