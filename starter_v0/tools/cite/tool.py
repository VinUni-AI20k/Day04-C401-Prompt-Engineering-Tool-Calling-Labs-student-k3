from __future__ import annotations

import re
from typing import Any

from tools._shared import domain, err


# Tier theo company_policy/source-citation-policy.md. Khớp theo hậu tố domain
# nên "openai.com" cũng bắt được "blog.openai.com".
TIER1 = (
    "openai.com", "anthropic.com", "deepmind.google", "ai.meta.com", "mistral.ai",
    "arxiv.org", "nature.com", "science.org", "acm.org", "ieee.org",
    "research.google", "microsoft.com", "nvidia.com", "huggingface.co",
)
TIER2 = (
    "reuters.com", "apnews.com", "bloomberg.com", "ft.com", "nytimes.com",
    "techcrunch.com", "theverge.com", "wired.com", "arstechnica.com",
    "venturebeat.com", "theinformation.com", "vnexpress.net", "tuoitre.vn",
)
TIER3 = (
    "x.com", "twitter.com", "reddit.com", "news.ycombinator.com", "medium.com",
    "substack.com", "facebook.com", "threads.net", "linkedin.com", "quora.com", "t.me",
)

ARXIV_ID = re.compile(r"\b\d{4}\.\d{4,5}\b")


def _tier_of(url: str) -> str:
    host = domain(url)
    if not host:
        return "unknown"
    for tier, hosts in (("1", TIER1), ("2", TIER2), ("3", TIER3)):
        if any(host == h or host.endswith("." + h) for h in hosts):
            return tier
    # Domain lạ: coi là Tier 3 (unverified) thay vì mặc định tin tưởng.
    return "3"


def _label(tier: str, flags: list[str]) -> str:
    if "missing_url" in flags:
        return "no source"
    if "arxiv_incomplete" in flags:
        return "arXiv - thieu ID/title"
    if tier == "3":
        return "early signal, unverified"
    return "tier " + tier


def check_citations(items: list[dict[str, Any]] | None = None, strict: bool = False) -> dict[str, Any]:
    try:
        items = items or []
        annotated: list[dict[str, Any]] = []
        tier_counts: dict[str, int] = {"1": 0, "2": 0, "3": 0, "unknown": 0}

        for item in items:
            # Model co the truyen sai type (int/None) -> ep str truoc khi strip.
            url = str(item.get("url") or "").strip()
            flags: list[str] = []
            tier = _tier_of(url) if url else "unknown"
            if not url:
                flags.append("missing_url")
            elif domain(url).endswith("arxiv.org") and not (ARXIV_ID.search(url) and item.get("title")):
                flags.append("arxiv_incomplete")
            tier_counts[tier] += 1
            annotated.append({**item, "tier": tier, "flags": flags})

        # Policy: Tier 3 chi la signal, can Tier 1/2 chong lung trong cung digest.
        supported = tier_counts["1"] + tier_counts["2"] > 0
        for entry in annotated:
            if entry["tier"] == "3" and not supported:
                entry["flags"].append("tier3_unsupported")

        flagged = [
            {"title": e.get("title"), "url": e.get("url"), "reason": e["flags"]}
            for e in annotated if e["flags"]
        ]

        shown = [e for e in annotated if not e["flags"]] if strict else annotated
        lines: list[str] = []
        for entry in sorted(shown, key=lambda e: e["tier"]):
            text = (entry.get("title") or entry.get("summary") or "").strip().replace("\n", " ")
            src = domain(entry.get("url", "")) or "no source"
            lines.append(f"- [T{entry['tier']}] {text} - {src} ({_label(entry['tier'], entry['flags'])})")

        return {
            "tool": "check_citations",
            "checked": len(items),
            "tier_counts": tier_counts,
            "flagged": flagged,
            "items": annotated,
            "markdown": "\n".join(lines),
            "policy_ok": not flagged,
        }
    except Exception as exc:
        return err("check_citations", exc)
