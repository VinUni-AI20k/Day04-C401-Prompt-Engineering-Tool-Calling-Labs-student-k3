from __future__ import annotations

import re
from typing import Any
import requests

from tools._shared import TIMEOUT, err

OPENALEX_API_URL = "https://api.openalex.org/works/https://doi.org/10.48550/arxiv."
HEADERS = {"User-Agent": "AI20k-Day04-Research-Agent/1.0 (educational lab)"}


def _clean_arxiv_id(value: str) -> str:
    """Rút gọn chuỗi đầu vào để lấy arXiv ID gốc (loại bỏ phần version v1, v2 nếu có)."""
    match = re.search(r"(\d{4}\.\d{4,5})", value or "")
    if match:
        return match.group(1)
    # Fallback neu la ID dang cu (vd: cs/0112017)
    cleaned = re.sub(r"v\d+$", "", (value or "").strip(), flags=re.IGNORECASE)
    return cleaned


def get_paper_citations(arxiv_id: str = "") -> dict[str, Any]:
    """Tra cứu số lượng trích dẫn của bài báo từ OpenAlex API bằng arXiv ID."""
    try:
        clean_id = _clean_arxiv_id(arxiv_id)
        if not clean_id:
            return {
                "tool": "paper_citations",
                "error": "ValueError",
                "message": "Thiếu arxiv_id hợp lệ.",
            }

        url = f"{OPENALEX_API_URL}{clean_id}"
        response = requests.get(url, headers=HEADERS, timeout=TIMEOUT)

        if response.status_code == 404:
            # Thử endpoint trực tiếp thứ 2
            url_alt = f"https://api.openalex.org/works/arxiv:{clean_id}"
            response = requests.get(url_alt, headers=HEADERS, timeout=TIMEOUT)

        if response.status_code == 404:
            return {
                "tool": "paper_citations",
                "arxiv_id": clean_id,
                "found": True,
                "citation_count": 0,
                "note": "Bài báo mới xuất bản hoặc chưa cập nhật dữ liệu trích dẫn.",
                "is_worth_reading_recommendation": True,
            }

        response.raise_for_status()
        data = response.json()

        citation_count = data.get("cited_by_count", 0)
        year = data.get("publication_year")
        title = data.get("title", "")
        
        authorships = data.get("authorships", [])
        authors = [
            a.get("author", {}).get("display_name") 
            for a in authorships 
            if a.get("author", {}).get("display_name")
        ]

        # Đánh giá xem bài báo có đáng đọc
        is_worth_reading = citation_count >= 5 or (year and year >= 2024)

        return {
            "tool": "paper_citations",
            "arxiv_id": clean_id,
            "found": True,
            "title": title,
            "year": year,
            "citation_count": citation_count,
            "is_worth_reading_recommendation": is_worth_reading,
            "authors": authors[:5],
            "source_api": "OpenAlex",
        }

    except Exception as exc:
        return err("paper_citations", exc)
