from __future__ import annotations

import json
import re
from datetime import datetime
from typing import Any

from tools._shared import ROOT, err

ARTIFACTS_DIR = ROOT / "artifacts"
SAVED_PAPERS_FILE = ARTIFACTS_DIR / "saved_papers.json"


def _clean_arxiv_id(value: str) -> str:
    match = re.search(r"(\d{4}\.\d{4,5})", value or "")
    return match.group(1) if match else (value or "").strip()


def save_paper(
    arxiv_id: str = "",
    title: str = "",
    summary: str = "",
    citation_count: int | None = None,
) -> dict[str, Any]:
    """Lưu bài báo vào danh sách bài báo yêu thích tại artifacts/saved_papers.json."""
    try:
        clean_id = _clean_arxiv_id(arxiv_id)
        if not clean_id and not title:
            return {
                "tool": "save_paper",
                "error": "ValueError",
                "message": "Cần cung cấp ít nhất arxiv_id hoặc tiêu đề bài báo để lưu.",
            }

        ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)

        saved_items: list[dict[str, Any]] = []
        if SAVED_PAPERS_FILE.exists():
            try:
                saved_items = json.loads(SAVED_PAPERS_FILE.read_text(encoding="utf-8"))
            except Exception:
                saved_items = []

        # Kiểm tra nếu bài báo đã tồn tại thì cập nhật (Upsert)
        existing_index = -1
        for idx, item in enumerate(saved_items):
            if clean_id and item.get("arxiv_id") == clean_id:
                existing_index = idx
                break

        if existing_index >= 0:
            existing = saved_items[existing_index]
            existing["title"] = title or existing.get("title") or f"arXiv:{clean_id}"
            if summary:
                existing["summary"] = summary
            if citation_count is not None and citation_count > 0:
                existing["citation_count"] = citation_count
            existing["updated_at"] = datetime.now().isoformat(timespec="seconds")
            saved_items[existing_index] = existing
            msg = f"Đã cập nhật bài báo '{existing['title']}' trong danh sách yêu thích."
        else:
            new_entry = {
                "arxiv_id": clean_id,
                "title": title or f"arXiv:{clean_id}",
                "summary": summary or "",
                "citation_count": citation_count or 0,
                "saved_at": datetime.now().isoformat(timespec="seconds"),
            }
            saved_items.insert(0, new_entry)
            msg = f"Đã lưu thành công bài báo '{new_entry['title']}' vào danh sách yêu thích."

        SAVED_PAPERS_FILE.write_text(
            json.dumps(saved_items, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        return {
            "tool": "save_paper",
            "saved": True,
            "arxiv_id": clean_id,
            "title": title or f"arXiv:{clean_id}",
            "total_saved": len(saved_items),
            "file_path": str(SAVED_PAPERS_FILE),
            "message": msg,
        }

    except Exception as exc:
        return err("save_paper", exc)
