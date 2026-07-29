from __future__ import annotations

import re
from typing import Any

from tools._shared import err, terms


SECTION_CUES = {
    "method": ("we propose", "we present", "we introduce", "our method", "our approach", "framework", "architecture", "model uses"),
    "results": ("results", "experiments", "evaluation", "we achieve", "we show", "outperform", "improves", "performance"),
    "limitations": ("limitation", "limitations", "however", "future work", "we do not", "remains", "challenge"),
}


def _sentences(text: str) -> list[str]:
    raw = re.split(r"(?<=[.!?])\s+|\n+", text or "")
    return [" ".join(sentence.split()) for sentence in raw if len(" ".join(sentence.split())) >= 25]


def _find_sentence(sentences: list[str], cues: tuple[str, ...], used: set[int]) -> str | None:
    for index, sentence in enumerate(sentences):
        if index not in used and any(cue in sentence.lower() for cue in cues):
            used.add(index)
            return sentence
    return None


def _summary_text(summary: dict[str, Any]) -> str:
    parts = []
    for label in ("problem", "method", "results", "limitations"):
        value = summary.get(label)
        if value:
            parts.append(f"{label.title()}: {value}")
    return "\n".join(parts)


def summarize_paper(
    paper: dict[str, Any] | None = None,
    content: str = "",
    research_focus: str = "",
    max_sentences: int = 4,
) -> dict[str, Any]:
    """Produce an evidence-bounded structured summary from supplied paper text."""
    try:
        paper = paper or {}
        if not isinstance(paper, dict):
            raise ValueError("paper must be an object containing paper metadata")
        source_text = str(content or paper.get("abstract") or paper.get("summary") or "").strip()
        if not source_text:
            raise ValueError("Provide content or a paper abstract/summary to summarize")
        limit = max(1, min(int(max_sentences or 4), 8))
        sentences = _sentences(source_text)
        if not sentences:
            raise ValueError("Supplied content has no usable sentences")

        used: set[int] = {0}
        problem = sentences[0]
        method = _find_sentence(sentences, SECTION_CUES["method"], used)
        results = _find_sentence(sentences, SECTION_CUES["results"], used)
        limitations = _find_sentence(sentences, SECTION_CUES["limitations"], used)
        focus_terms = terms(research_focus)
        paper_terms = terms(f"{paper.get('title') or ''} {source_text}")
        focus_matches = sorted(focus_terms & paper_terms)
        takeaways = []
        for sentence in [problem, method, results, limitations, *sentences]:
            if sentence and sentence not in takeaways:
                takeaways.append(sentence)
            if len(takeaways) >= limit:
                break

        summary = {
            "title": paper.get("title") or "Untitled paper",
            "arxiv_id": paper.get("arxiv_id"),
            "source_scope": "provided_content" if content else "abstract_or_summary_only",
            "problem": problem,
            "method": method or "Not explicitly identified in the supplied text.",
            "results": results or "Not explicitly identified in the supplied text.",
            "limitations": limitations or "Not explicitly identified in the supplied text.",
            "focus_match_terms": focus_matches,
            "key_takeaways": takeaways,
            "evidence_note": "This is an extractive summary of supplied text, not an independent verification of the paper's claims.",
        }
        item = {
            "title": summary["title"],
            "url": paper.get("url") or "",
            "source": paper.get("source") or "arXiv metadata",
            "summary": _summary_text(summary),
        }
        return {"tool": "summarize_paper", "summary": summary, "items": [item]}
    except Exception as exc:
        return err("summarize_paper", exc)
