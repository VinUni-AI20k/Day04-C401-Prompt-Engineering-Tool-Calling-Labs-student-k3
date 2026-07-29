from __future__ import annotations

from typing import Any

from tools._medical_shared import (
    AVAILABLE_SLOTS,
    DOCTORS,
    normalize_specialty,
    validate_appointment_date,
)


def list_doctors(specialty: str = "", appointment_date: str = "") -> dict[str, Any]:
    if not isinstance(specialty, str) or not specialty.strip():
        return {
            "tool": "list_doctors",
            "ok": False,
            "error": "missing_specialty",
            "message": "Chuyên khoa là bắt buộc.",
        }

    canonical_specialty = normalize_specialty(specialty)
    if canonical_specialty is None:
        return {
            "tool": "list_doctors",
            "ok": False,
            "error": "unknown_specialty",
            "message": f"Không tìm thấy chuyên khoa '{specialty.strip()}'.",
        }

    normalized_date = appointment_date.strip() if isinstance(appointment_date, str) else ""
    if normalized_date:
        _, date_error = validate_appointment_date(normalized_date)
        if date_error:
            return {"tool": "list_doctors", **date_error}

    doctors = []
    for doctor_id, doctor in DOCTORS.items():
        if doctor["specialty"] != canonical_specialty:
            continue

        schedule = AVAILABLE_SLOTS.get(doctor_id, {})
        available_by_date = {
            date_value: list(slots)
            for date_value, slots in sorted(schedule.items())
            if slots and (not normalized_date or date_value == normalized_date)
        }
        if not available_by_date:
            continue

        first_date = next(iter(available_by_date))
        first_time = available_by_date[first_date][0]
        doctors.append(
            {
                "doctor_id": doctor_id,
                "name": doctor["name"],
                "specialty": doctor["specialty"],
                "experience": doctor["experience"],
                "available_dates": list(available_by_date),
                "available_slot_count": sum(
                    len(slots) for slots in available_by_date.values()
                ),
                "next_available": {
                    "date": first_date,
                    "time": first_time,
                },
            }
        )

    return {
        "tool": "list_doctors",
        "ok": True,
        "specialty": canonical_specialty,
        "appointment_date": normalized_date or None,
        "doctors": doctors,
        "message": (
            f"Tìm thấy {len(doctors)} bác sĩ còn lịch"
            + (f" vào ngày {normalized_date}." if normalized_date else " trong lịch hiện có.")
            if doctors
            else (
                "Không có bác sĩ còn lịch vào ngày đã chọn."
                if normalized_date
                else "Không có bác sĩ còn lịch trong dữ liệu hiện có."
            )
        ),
    }
