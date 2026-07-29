from __future__ import annotations

from typing import Any
from tools._shared import err


def summarize_content(text: str = "", max_bullets: int = 3, language: str = "vi") -> dict[str, Any]:
    """Tóm tắt văn bản thành danh sách ý chính."""
    try:
        if not text.strip():
            return err("summarize_text", ValueError("Nội dung text không được để trống"))
        
        # Tách câu đơn giản và lọc các ý chính
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        if not lines:
            lines = [text]

        bullets = []
        for i, line in enumerate(lines[:max_bullets]):
            bullets.append(f"- {line}")

        summary = "\n".join(bullets)
        
        return {
            "tool": "summarize_text",
            "bullets_count": len(bullets),
            "language": language,
            "summary": summary
        }
    except Exception as exc:
        return err("summarize_text", exc)
