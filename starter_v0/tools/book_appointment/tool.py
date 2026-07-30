from __future__ import annotations

from typing import Any

from tools._medical_shared import (
    AVAILABLE_SLOTS,
    BOOKED_APPOINTMENTS,
    DOCTORS,
    appointment_key,
    existing_booking_id,
    next_appointment_id,
    remember_booking,
    validate_appointment_date,
    validate_appointment_time,
    validate_patient_name,
)


def book_appointment(
    doctor_id: str = "",
    appointment_date: str = "",
    appointment_time: str = "",
    patient_name: str = "",
    confirmed: bool = False,
) -> dict[str, Any]:
    if confirmed is not True:
        return {
            "tool": "book_appointment",
            "ok": False,
            "status": "needs_confirmation",
            "error": "confirmation_required",
            "message": "Chỉ đặt lịch sau khi người dùng xác nhận rõ ràng.",
        }

    _, date_error = validate_appointment_date(appointment_date)
    if date_error:
        return {"tool": "book_appointment", "status": "rejected", **date_error}

    time_error = validate_appointment_time(appointment_time)
    if time_error:
        return {"tool": "book_appointment", "status": "rejected", **time_error}

    name_error = validate_patient_name(patient_name)
    if name_error:
        return {"tool": "book_appointment", "status": "rejected", **name_error}

    normalized_id = doctor_id.strip().upper() if isinstance(doctor_id, str) else ""
    doctor = DOCTORS.get(normalized_id)
    if doctor is None:
        return {
            "tool": "book_appointment",
            "ok": False,
            "status": "rejected",
            "error": "unknown_doctor",
            "message": f"Không tìm thấy bác sĩ có ID {normalized_id or '<empty>'}.",
        }

    normalized_date = appointment_date.strip()
    normalized_time = appointment_time.strip()
    normalized_name = patient_name.strip()
    request_key = appointment_key(
        normalized_id,
        normalized_date,
        normalized_time,
        normalized_name,
    )
    previous_id = existing_booking_id(request_key)
    if previous_id:
        return {
            "tool": "book_appointment",
            "ok": True,
            "status": "already_booked",
            "appointment_id": previous_id,
            "appointment": BOOKED_APPOINTMENTS[previous_id],
            "message": "Yêu cầu giống hệt đã được xử lý; không tạo lịch trùng.",
        }

    slots = AVAILABLE_SLOTS.get(normalized_id, {}).get(normalized_date, [])
    if normalized_time not in slots:
        return {
            "tool": "book_appointment",
            "ok": False,
            "status": "rejected",
            "error": "slot_unavailable",
            "message": "Khung giờ đã được đặt hoặc không tồn tại.",
        }

    slots.remove(normalized_time)
    appointment_id = next_appointment_id(normalized_date)
    appointment = {
        "patient_name": normalized_name,
        "doctor_id": normalized_id,
        "doctor_name": doctor["name"],
        "specialty": doctor["specialty"],
        "appointment_date": normalized_date,
        "appointment_time": normalized_time,
        "demo_only": True,
    }
    BOOKED_APPOINTMENTS[appointment_id] = appointment
    remember_booking(request_key, appointment_id)
    return {
        "tool": "book_appointment",
        "ok": True,
        "status": "booked",
        "appointment_id": appointment_id,
        "appointment": appointment,
        "message": "Đặt lịch demo thành công.",
    }

