from __future__ import annotations

from typing import Any


TRUSTED_DOMAINS = {
    "arxiv.org": 35,
    "openai.com": 35,
    "anthropic.com": 35,
    "deepmind.google": 35,
    "ai.google": 30,
    "microsoft.com": 30,
    "nvidia.com": 25,
    "nature.com": 25,
    "science.org": 25,
    "github.com": 15,
}


def _domain_from_url(url: str) -> str:
    value = (url or "").lower()
    value = value.replace("https://", "").replace("http://", "")
    return value.split("/", 1)[0].replace("www.", "")


def _score_item(item: dict[str, Any], prefer_recent: bool) -> tuple[int, list[str]]:
    score = 0
    notes: list[str] = []

    source = str(item.get("source") or "").lower().replace("www.", "")
    url_domain = _domain_from_url(str(item.get("url") or ""))
    domain = source or url_domain
    for trusted, points in TRUSTED_DOMAINS.items():
        if trusted in domain or trusted in url_domain:
            score += points
            notes.append(f"trusted_domain:{trusted}")
            break

    if item.get("url"):
        score += 10
        notes.append("has_url")
    if item.get("authors"):
        score += 8
        notes.append("has_authors")
    if item.get("published") or item.get("updated") or item.get("date"):
        score += 8
        notes.append("has_date")
    if item.get("summary"):
        score += 6
        notes.append("has_summary")
    if prefer_recent and (item.get("published") or item.get("updated") or item.get("date")):
        score += 8
        notes.append("recent_preferred")

    return score, notes


def rank_sources(
    items: list[dict[str, Any]] | None = None,
    prefer_recent: bool = True,
    top_k: int = 5,
) -> dict[str, Any]:
    items = items or []
    ranked = []
    for index, item in enumerate(items):
        score, notes = _score_item(item, bool(prefer_recent))
        ranked.append({
            **item,
            "rank_score": score,
            "rank_reason": ", ".join(notes) if notes else "weak_metadata",
            "_original_index": index,
        })

    ranked.sort(key=lambda row: (-int(row["rank_score"]), int(row["_original_index"])))
    limited = [
        {key: value for key, value in item.items() if key != "_original_index"}
        for item in ranked[: int(top_k or 5)]
    ]
    return {
        "tool": "source_ranker",
        "item_count": len(items),
        "returned_count": len(limited),
        "prefer_recent": bool(prefer_recent),
        "items": limited,
        "ranking_notes": "Local deterministic ranking; it is a prioritization aid, not proof of truth.",
    }
