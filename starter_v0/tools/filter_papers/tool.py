from __future__ import annotations

import re
from collections import Counter
from typing import Any

from tools._shared import err, fold_text


def _strings(values: list[str] | None) -> list[str]:
    return [value.strip() for value in (values or []) if isinstance(value, str) and value.strip()]


def _paper_text(paper: dict[str, Any]) -> str:
    values = [paper.get("title"), paper.get("abstract"), paper.get("summary")]
    return fold_text(" ".join(str(value or "") for value in values))


def _paper_authors(paper: dict[str, Any]) -> str:
    authors = paper.get("authors") or []
    if isinstance(authors, str):
        authors = [authors]
    return fold_text(" ".join(str(author or "") for author in authors))


def _paper_year(paper: dict[str, Any]) -> int | None:
    for value in (paper.get("published"), paper.get("updated"), paper.get("year")):
        match = re.search(r"\b(19|20)\d{2}\b", str(value or ""))
        if match:
            return int(match.group(0))
    return None


def _categories(paper: dict[str, Any]) -> set[str]:
    values = [paper.get("primary_category"), *(paper.get("categories") or [])]
    return {str(value).strip().lower() for value in values if str(value or "").strip()}


def filter_papers(
    papers: list[dict[str, Any]] | None = None,
    include_keywords: list[str] | None = None,
    exclude_keywords: list[str] | None = None,
    include_authors: list[str] | None = None,
    exclude_authors: list[str] | None = None,
    categories: list[str] | None = None,
    year_from: int | None = None,
    year_to: int | None = None,
    max_results: int = 10,
) -> dict[str, Any]:
    """Filter already-collected paper records while preserving their input order."""
    try:
        include = [fold_text(value) for value in _strings(include_keywords)]
        exclude = [fold_text(value) for value in _strings(exclude_keywords)]
        wanted_authors = [fold_text(value) for value in _strings(include_authors)]
        blocked_authors = [fold_text(value) for value in _strings(exclude_authors)]
        wanted_categories = {value.lower() for value in _strings(categories)}
        start_year = int(year_from) if year_from is not None else None
        end_year = int(year_to) if year_to is not None else None
        if start_year is not None and end_year is not None and start_year > end_year:
            raise ValueError("year_from must be less than or equal to year_to")
        limit = max(1, min(int(max_results or 10), 50))

        eligible: list[dict[str, Any]] = []
        reasons: Counter[str] = Counter()
        for paper in papers or []:
            if not isinstance(paper, dict):
                reasons["invalid_record"] += 1
                continue

            text = _paper_text(paper)
            authors = _paper_authors(paper)
            paper_year = _paper_year(paper)
            if include and not all(keyword in text for keyword in include):
                reasons["missing_include_keyword"] += 1
                continue
            if exclude and any(keyword in text for keyword in exclude):
                reasons["matched_exclude_keyword"] += 1
                continue
            if wanted_authors and not any(author in authors for author in wanted_authors):
                reasons["author_mismatch"] += 1
                continue
            if blocked_authors and any(author in authors for author in blocked_authors):
                reasons["matched_exclude_author"] += 1
                continue
            if wanted_categories and not (_categories(paper) & wanted_categories):
                reasons["category_mismatch"] += 1
                continue
            if start_year is not None and (paper_year is None or paper_year < start_year):
                reasons["before_year_from"] += 1
                continue
            if end_year is not None and (paper_year is None or paper_year > end_year):
                reasons["after_year_to"] += 1
                continue
            eligible.append(paper)

        filtered = eligible[:limit]
        if len(eligible) > len(filtered):
            reasons["max_results_limit"] += len(eligible) - len(filtered)
        input_count = len(papers or [])
        return {
            "tool": "filter_papers",
            "items": filtered,
            "filtered_papers": filtered,
            "input_count": input_count,
            "excluded_count": input_count - len(filtered),
            "applied_filters": {
                "include_keywords": _strings(include_keywords),
                "exclude_keywords": _strings(exclude_keywords),
                "include_authors": _strings(include_authors),
                "exclude_authors": _strings(exclude_authors),
                "categories": sorted(wanted_categories),
                "year_from": start_year,
                "year_to": end_year,
                "max_results": limit,
            },
            "exclusion_reasons": dict(reasons),
        }
    except Exception as exc:
        return err("filter_papers", exc)
