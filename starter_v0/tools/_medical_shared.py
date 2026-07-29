from __future__ import annotations

from datetime import date, datetime
from itertools import count
import re
from typing import Any

from tools._shared import fold_text


SPECIALTY_KEYWORDS: dict[str, list[str]] = {
    "Tiêu hóa": [
        "đau dạ dày",
        "đau bụng",
        "tiêu chảy",
        "ợ chua",
        "đầy hơi",
        "khó tiêu",
    ],
    "Ngoại tổng quát": [
        "đau bụng dưới bên phải",
        "viêm ruột thừa",
        "vết thương",
        "gãy xương",
        "sưng",
        "chấn thương",
    ],
    "Tai Mũi Họng": [
        "đau họng",
        "viêm họng",
        "ngạt mũi",
        "ho",
        "viêm amidan",
    ],
    "Tim mạch": [
        "tim đập nhanh",
        "cao huyết áp",
        "hồi hộp",
    ],
}

EMERGENCY_KEYWORDS = [
    "khó thở",
    "bất tỉnh",
    "mất ý thức",
    "đau ngực dữ dội",
    "chảy máu nhiều",
    "co giật",
    "méo miệng",
    "yếu một bên",
]

DOCTORS: dict[str, dict[str, str]] = {
    "GI001": {
        "name": "BS. Nguyễn Văn Minh",
        "specialty": "Tiêu hóa",
        "experience": "15 năm",
    },
    "GI002": {
        "name": "BS. Trần Thu Hà",
        "specialty": "Tiêu hóa",
        "experience": "8 năm",
    },
    "GS001": {
        "name": "BS. Lê Hoàng Nam",
        "specialty": "Ngoại tổng quát",
        "experience": "12 năm",
    },
    "ENT001": {
        "name": "BS. Nguyễn Đức Long",
        "specialty": "Tai Mũi Họng",
        "experience": "10 năm",
    },
    "CAR001": {
        "name": "BS. Võ Minh Quân",
        "specialty": "Tim mạch",
        "experience": "20 năm",
    },
}

INITIAL_SLOTS: dict[str, dict[str, list[str]]] = {
    "GI001": {
        "2026-08-01": ["08:00", "09:30", "10:30"],
        "2026-08-02": ["08:30", "14:00"],
    },
    "GI002": {
        "2026-08-01": ["09:00", "13:30", "15:00"],
        "2026-08-02": ["10:00", "15:30"],
    },
    "GS001": {
        "2026-08-01": ["08:30", "10:00"],
        "2026-08-02": ["09:30"],
    },
    "ENT001": {
        "2026-08-01": ["09:00", "11:00"],
        "2026-08-02": ["13:00"],
    },
    "CAR001": {
        "2026-08-01": ["08:00", "10:00", "14:00"],
        "2026-08-02": ["08:30", "11:30"],
    },
}

AVAILABLE_SLOTS: dict[str, dict[str, list[str]]] = {
    doctor_id: {
        appointment_date: list(slots)
        for appointment_date, slots in schedule.items()
    }
    for doctor_id, schedule in INITIAL_SLOTS.items()
}

BOOKED_APPOINTMENTS: dict[str, dict[str, Any]] = {}
_BOOKING_BY_REQUEST: dict[tuple[str, str, str, str], str] = {}
_APPOINTMENT_SEQUENCE = count(100)


def normalize_specialty(value: str) -> str | None:
    folded = fold_text(value.strip())
    for specialty in SPECIALTY_KEYWORDS:
        if fold_text(specialty) == folded:
            return specialty
    return None


def validate_appointment_date(value: str) -> tuple[date | None, dict[str, Any] | None]:
    if not isinstance(value, str) or not value.strip():
        return None, {
            "ok": False,
            "error": "missing_date",
            "message": "Ngày khám là bắt buộc và phải có dạng YYYY-MM-DD.",
        }
    try:
        parsed = datetime.strptime(value.strip(), "%Y-%m-%d").date()
    except ValueError:
        return None, {
            "ok": False,
            "error": "invalid_date",
            "message": "Ngày khám không tồn tại hoặc sai định dạng YYYY-MM-DD.",
        }
    if parsed < date.today():
        return None, {
            "ok": False,
            "error": "past_date",
            "message": "Không thể tra cứu hoặc đặt lịch vào ngày trong quá khứ.",
        }
    return parsed, None


def validate_appointment_time(value: str) -> dict[str, Any] | None:
    if not isinstance(value, str) or not re.fullmatch(r"\d{2}:\d{2}", value.strip()):
        return {
            "ok": False,
            "error": "invalid_time",
            "message": "Giờ khám phải có dạng HH:MM.",
        }
    try:
        datetime.strptime(value.strip(), "%H:%M")
    except ValueError:
        return {
            "ok": False,
            "error": "invalid_time",
            "message": "Giờ khám không tồn tại.",
        }
    return None


def validate_patient_name(value: str) -> dict[str, Any] | None:
    if not isinstance(value, str):
        return {
            "ok": False,
            "error": "missing_patient_name",
            "message": "Tên bệnh nhân là bắt buộc.",
        }
    name = value.strip()
    if not 2 <= len(name) <= 100:
        return {
            "ok": False,
            "error": "invalid_patient_name",
            "message": "Tên bệnh nhân phải có từ 2 đến 100 ký tự.",
        }
    if not any(char.isalpha() for char in name):
        return {
            "ok": False,
            "error": "invalid_patient_name",
            "message": "Tên bệnh nhân phải chứa chữ cái.",
        }
    if not all(char.isalpha() or char in " .'-" for char in name):
        return {
            "ok": False,
            "error": "invalid_patient_name",
            "message": "Tên bệnh nhân chứa ký tự không hợp lệ.",
        }
    return None


def appointment_key(
    doctor_id: str,
    appointment_date: str,
    appointment_time: str,
    patient_name: str,
) -> tuple[str, str, str, str]:
    return (
        doctor_id.strip().upper(),
        appointment_date.strip(),
        appointment_time.strip(),
        fold_text(patient_name.strip()),
    )


def next_appointment_id(appointment_date: str) -> str:
    return f"APT-{appointment_date.replace('-', '')}-{next(_APPOINTMENT_SEQUENCE)}"


def remember_booking(key: tuple[str, str, str, str], appointment_id: str) -> None:
    _BOOKING_BY_REQUEST[key] = appointment_id


def existing_booking_id(key: tuple[str, str, str, str]) -> str | None:
    return _BOOKING_BY_REQUEST.get(key)


def reset_medical_demo_state() -> None:
    """Reset in-memory slots/bookings for tests and the UI reset button."""
    global _APPOINTMENT_SEQUENCE
    AVAILABLE_SLOTS.clear()
    AVAILABLE_SLOTS.update(
        {
            doctor_id: {
                appointment_date: list(slots)
                for appointment_date, slots in schedule.items()
            }
            for doctor_id, schedule in INITIAL_SLOTS.items()
        }
    )
    BOOKED_APPOINTMENTS.clear()
    _BOOKING_BY_REQUEST.clear()
    _APPOINTMENT_SEQUENCE = count(100)
