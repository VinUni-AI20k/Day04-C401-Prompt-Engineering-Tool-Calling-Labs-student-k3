from __future__ import annotations

import re
from typing import Any

from tools._shared import err, terms


def _year(paper: dict[str, Any]) -> int | None:
    for value in (paper.get("published"), paper.get("updated"), paper.get("year")):
        match = re.search(r"\b(19|20)\d{2}\b", str(value or ""))
        if match:
            return int(match.group(0))
    return None


def _relevance(paper: dict[str, Any], query_terms: set[str]) -> tuple[float, list[str], list[str]]:
    if not query_terms:
        return 0.0, [], []
    title_hits = sorted(query_terms & terms(str(paper.get("title") or "")))
    abstract = " ".join(str(paper.get(key) or "") for key in ("abstract", "summary"))
    abstract_hits = sorted(query_terms & terms(abstract))
    title_fraction = len(title_hits) / len(query_terms)
    abstract_fraction = len(abstract_hits) / len(query_terms)
    return round(100 * (0.65 * title_fraction + 0.35 * abstract_fraction), 2), title_hits, abstract_hits


def _recency_scores(papers: list[dict[str, Any]]) -> list[float]:
    years = [_year(paper) for paper in papers]
    known_years = [year for year in years if year is not None]
    if not known_years:
        return [0.0] * len(papers)
    oldest, newest = min(known_years), max(known_years)
    if oldest == newest:
        return [100.0 if year is not None else 0.0 for year in years]
    return [round(100 * (year - oldest) / (newest - oldest), 2) if year is not None else 0.0 for year in years]


def rank_papers(
    papers: list[dict[str, Any]] | None = None,
    query: str = "",
    criteria: str = "balanced",
    top_k: int = 5,
) -> dict[str, Any]:
    """Rank already-collected paper metadata with explainable local scoring."""
    try:
        if criteria not in {"relevance", "recency", "balanced"}:
            raise ValueError("criteria must be relevance, recency, or balanced")
        limit = max(1, min(int(top_k or 5), 20))
        valid_papers = [paper for paper in (papers or []) if isinstance(paper, dict)]
        query_terms = terms(query)
        recency_scores = _recency_scores(valid_papers)
        ranked: list[dict[str, Any]] = []

        for paper, recency_score in zip(valid_papers, recency_scores):
            relevance_score, title_hits, abstract_hits = _relevance(paper, query_terms)
            if criteria == "relevance":
                final_score = relevance_score
            elif criteria == "recency":
                final_score = recency_score
            else:
                final_score = round(0.7 * relevance_score + 0.3 * recency_score, 2)

            item = dict(paper)
            item["score"] = final_score
            item["score_breakdown"] = {
                "relevance": relevance_score,
                "recency": recency_score,
                "criteria": criteria,
            }
            item["reasons"] = {
                "title_term_matches": title_hits,
                "abstract_term_matches": abstract_hits,
                "publication_year": _year(paper),
            }
            ranked.append(item)

        ranked.sort(key=lambda paper: (-float(paper["score"]), str(paper.get("title") or "").lower()))
        ranked = ranked[:limit]
        for index, paper in enumerate(ranked, start=1):
            paper["rank"] = index

        recommendation = None
        if ranked:
            first = ranked[0]
            recommendation = {
                "arxiv_id": first.get("arxiv_id"),
                "title": first.get("title"),
                "rank": 1,
                "score": first["score"],
                "reason": "Highest score under the selected prioritization criteria; review the metadata and abstract before relying on it.",
            }
        return {
            "tool": "rank_papers",
            "query": query,
            "query_terms": sorted(query_terms),
            "criteria": criteria,
            "ranked_papers": ranked,
            "items": ranked,
            "recommendation": recommendation,
            "input_count": len(papers or []),
            "ranked_count": len(ranked),
        }
    except Exception as exc:
        return err("rank_papers", exc)
