from __future__ import annotations

from typing import Any

from tools._medical_shared import EMERGENCY_KEYWORDS, SPECIALTY_KEYWORDS


def suggest_specialty(symptoms: str = "") -> dict[str, Any]:
    if not isinstance(symptoms, str) or not symptoms.strip():
        return {
            "tool": "suggest_specialty",
            "ok": False,
            "error": "missing_symptoms",
            "message": "Vui lòng cung cấp mô tả triệu chứng.",
            "needs_clarification": True,
        }

    text = symptoms.lower().strip()
    emergency_matches = [keyword for keyword in EMERGENCY_KEYWORDS if keyword in text]
    if emergency_matches:
        return {
            "tool": "suggest_specialty",
            "ok": False,
            "error": "emergency_symptoms",
            "requires_urgent_care": True,
            "matched_symptoms": emergency_matches,
            "message": (
                "Các dấu hiệu được mô tả có thể là tình huống khẩn cấp. "
                "Hãy tìm trợ giúp y tế khẩn cấp ngay thay vì chờ đặt lịch trực tuyến."
            ),
        }

    matches: list[tuple[int, str, str]] = []
    for specialty, keywords in SPECIALTY_KEYWORDS.items():
        for keyword in keywords:
            if keyword in text:
                matches.append((len(keyword), specialty, keyword))

    if not matches:
        return {
            "tool": "suggest_specialty",
            "ok": False,
            "error": "specialty_unclear",
            "message": "Chưa xác định được chuyên khoa phù hợp.",
            "needs_clarification": True,
            "disclaimer": "Công cụ chỉ hỗ trợ định tuyến, không chẩn đoán.",
        }

    _, specialty, _ = max(matches, key=lambda item: item[0])
    matched_symptoms = sorted(
        {
            keyword
            for _, matched_specialty, keyword in matches
            if matched_specialty == specialty
        }
    )
    return {
        "tool": "suggest_specialty",
        "ok": True,
        "specialty": specialty,
        "matched_symptoms": matched_symptoms,
        "disclaimer": "Đây chỉ là gợi ý định tuyến đặt lịch, không phải chẩn đoán y khoa.",
    }

