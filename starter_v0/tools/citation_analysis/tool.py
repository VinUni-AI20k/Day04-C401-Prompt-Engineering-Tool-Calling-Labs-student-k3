from __future__ import annotations

import re
from typing import Any

from tools._shared import err


REFERENCE_HEADING = re.compile(r"(?im)^\s*(references|bibliography|tài liệu tham khảo)\s*$")
NUMERIC_CITATION = re.compile(r"\[(\d+(?:\s*[-,]\s*\d+)*)\]")
PARENTHETICAL_AUTHOR_YEAR = re.compile(r"\([A-Z][A-Za-z'’-]+(?:\s+et al\.)?,\s*(?:19|20)\d{2}[a-z]?(?:;\s*[A-Z][A-Za-z'’-]+(?:\s+et al\.)?,\s*(?:19|20)\d{2}[a-z]?)*\)")
NARRATIVE_AUTHOR_YEAR = re.compile(r"\b[A-Z][A-Za-z'’-]+(?:\s+et al\.)?\s+\((?:19|20)\d{2}[a-z]?\)")
DOI = re.compile(r"\b10\.\d{4,9}/[-._;()/:A-Z0-9]+\b", re.IGNORECASE)
ARXIV_ID = re.compile(r"\b\d{4}\.\d{4,5}(?:v\d+)?\b")
URL = re.compile(r"https?://[^\s)>]+", re.IGNORECASE)


def _reference_section(text: str) -> tuple[str, str | None]:
    match = REFERENCE_HEADING.search(text)
    if not match:
        return text, None
    return text[:match.start()], text[match.end():].strip()


def _citation_numbers(raw: str) -> set[int]:
    numbers: set[int] = set()
    for part in raw.split(","):
        values = [int(value) for value in re.findall(r"\d+", part)]
        if "-" in part and len(values) == 2:
            start, end = values
            if start <= end and end - start <= 100:
                numbers.update(range(start, end + 1))
        else:
            numbers.update(values)
    return numbers


def _reference_entries(section: str | None, max_references: int) -> tuple[list[str], set[int]]:
    if not section:
        return [], set()
    chunks = re.split(r"\n(?=\s*(?:\[?\d+\]?|\d+[.)])\s+)", section)
    entries = [" ".join(chunk.split()) for chunk in chunks if " ".join(chunk.split())]
    entries = entries[:max_references]
    labels = set()
    for entry in entries:
        match = re.match(r"^\s*\[?(\d+)\]?[.)]?\s+", entry)
        if match:
            labels.add(int(match.group(1)))
    return entries, labels


def citation_analysis(text: str = "", mode: str = "all", max_references: int = 20) -> dict[str, Any]:
    """Perform structural citation analysis on text already supplied by the user or a tool."""
    try:
        if mode not in {"all", "numeric", "author_year"}:
            raise ValueError("mode must be all, numeric, or author_year")
        if not text or not text.strip():
            raise ValueError("text is required for citation analysis")
        limit = max(1, min(int(max_references or 20), 100))
        body, reference_section = _reference_section(text)

        numeric = []
        numeric_numbers: set[int] = set()
        if mode in {"all", "numeric"}:
            for match in NUMERIC_CITATION.finditer(body):
                marker = f"[{match.group(1)}]"
                numeric.append(marker)
                numeric_numbers.update(_citation_numbers(match.group(1)))

        author_year = []
        if mode in {"all", "author_year"}:
            author_year = PARENTHETICAL_AUTHOR_YEAR.findall(body) + NARRATIVE_AUTHOR_YEAR.findall(body)

        references, reference_labels = _reference_entries(reference_section, limit)
        missing_numeric_references = sorted(numeric_numbers - reference_labels) if reference_labels else sorted(numeric_numbers)
        identifiers = {
            "dois": sorted(set(DOI.findall(reference_section or ""))),
            "arxiv_ids": sorted(set(ARXIV_ID.findall(reference_section or ""))),
            "urls": sorted(set(URL.findall(reference_section or ""))),
        }
        warnings = []
        if not numeric and not author_year:
            warnings.append("No supported citation markers were found in the body text.")
        if (numeric or author_year) and reference_section is None:
            warnings.append("Citation markers were found, but no References/Bibliography heading was detected.")
        if missing_numeric_references:
            warnings.append(f"Numeric citations without a matching numbered reference: {missing_numeric_references}.")
        if reference_section is not None and not references:
            warnings.append("A reference heading was found, but no reference entries were extracted.")
        if references and not any(identifiers.values()):
            warnings.append("No DOI, arXiv ID, or URL was found in the extracted references.")

        citations = {"numeric": numeric, "author_year": author_year}
        citation_summary = {
            "mode": mode,
            "numeric_marker_count": len(numeric),
            "author_year_marker_count": len(author_year),
            "unique_numeric_references": sorted(numeric_numbers),
            "reference_section_detected": reference_section is not None,
            "reference_entry_count": len(references),
            "numbered_reference_labels": sorted(reference_labels),
            "missing_numeric_references": missing_numeric_references,
            "stable_identifiers": identifiers,
            "trust_boundary": "Structural analysis only; it does not verify that sources exist or support the surrounding claims.",
        }
        return {
            "tool": "citation_analysis",
            "citation_summary": citation_summary,
            "citations": citations,
            "references": references,
            "warnings": warnings,
        }
    except Exception as exc:
        return err("citation_analysis", exc)
