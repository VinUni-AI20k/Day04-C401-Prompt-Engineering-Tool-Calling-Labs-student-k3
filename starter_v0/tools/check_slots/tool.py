from __future__ import annotations

from typing import Any

from tools._medical_shared import AVAILABLE_SLOTS, DOCTORS, validate_appointment_date


def check_slots(doctor_id: str = "", appointment_date: str = "") -> dict[str, Any]:
    _, date_error = validate_appointment_date(appointment_date)
    if date_error:
        return {"tool": "check_slots", **date_error}

    normalized_id = doctor_id.strip().upper() if isinstance(doctor_id, str) else ""
    if not normalized_id:
        return {
            "tool": "check_slots",
            "ok": False,
            "error": "missing_doctor_id",
            "message": "doctor_id là bắt buộc.",
        }
    doctor = DOCTORS.get(normalized_id)
    if doctor is None:
        return {
            "tool": "check_slots",
            "ok": False,
            "error": "unknown_doctor",
            "message": f"Không tìm thấy bác sĩ có ID {normalized_id}.",
        }

    normalized_date = appointment_date.strip()
    slots = list(AVAILABLE_SLOTS.get(normalized_id, {}).get(normalized_date, []))
    return {
        "tool": "check_slots",
        "ok": True,
        "doctor": {"doctor_id": normalized_id, **doctor},
        "appointment_date": normalized_date,
        "slots": slots,
        "message": (
            f"Còn {len(slots)} khung giờ."
            if slots
            else "Bác sĩ đã kín lịch hoặc không có lịch vào ngày này."
        ),
    }

