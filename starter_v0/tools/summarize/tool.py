from __future__ import annotations

from typing import Any

from tools._shared import err


def summarize_content(
    snippets: list[str] | None = None,
    style: str = "brief",
    topic: str = "",
) -> dict[str, Any]:
    """Summarize a list of text snippets into a concise markdown digest.

    This tool works purely locally — no extra API call needed.
    It condenses each snippet according to the chosen style.

    Args:
        snippets: List of text strings to summarize. Each element is treated
                  as a separate source/item.
        style: "brief" (1-2 sentences per snippet) or "detailed" (fuller paragraph).
        topic: Optional topic hint to focus the summary.

    Returns:
        dict with keys: tool, style, topic, summary (markdown string), item_count.
    """
    try:
        if not snippets:
            return {
                "tool": "summarize",
                "error": "no_snippets",
                "message": "snippets list is empty — nothing to summarize.",
            }

        items = [str(s).strip() for s in snippets if str(s).strip()]
        if not items:
            return {
                "tool": "summarize",
                "error": "no_snippets",
                "message": "All provided snippets were empty strings.",
            }

        topic_prefix = f"**Chủ đề: {topic}**\n\n" if topic else ""

        if style == "brief":
            bullets: list[str] = []
            for i, snippet in enumerate(items, 1):
                # Truncate to first 2 sentences for brief mode
                sentences = _split_sentences(snippet)
                brief = " ".join(sentences[:2]) if sentences else snippet[:200]
                bullets.append(f"- **[{i}]** {brief}")
            summary_md = topic_prefix + "\n".join(bullets)
        else:
            # detailed: paragraph per snippet
            sections: list[str] = []
            for i, snippet in enumerate(items, 1):
                truncated = snippet[:800] + ("..." if len(snippet) > 800 else "")
                sections.append(f"### Nguồn {i}\n{truncated}")
            summary_md = topic_prefix + "\n\n".join(sections)

        return {
            "tool": "summarize",
            "style": style,
            "topic": topic,
            "item_count": len(items),
            "summary": summary_md,
        }
    except Exception as exc:
        return err("summarize", exc)


def _split_sentences(text: str) -> list[str]:
    """Split text into sentences using simple punctuation heuristics."""
    import re
    # Split on . ! ? followed by space or end-of-string
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return [p for p in parts if p]
