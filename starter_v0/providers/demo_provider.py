from __future__ import annotations

import json
import re
from typing import Any

from providers.base import ModelResponse, ToolCall


DATE_PATTERN = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
TIME_PATTERN = re.compile(r"\b\d{2}:\d{2}\b")
DOCTOR_ID_PATTERN = re.compile(r"\b(?:GI|GS|ENT|CAR)\d{3}\b", re.IGNORECASE)

SPECIALTIES = ("Tiêu hóa", "Ngoại tổng quát", "Tai Mũi Họng", "Tim mạch")
SYMPTOMS = (
    "đầy hơi",
    "ợ chua",
    "khó tiêu",
    "đau bụng",
    "đau họng",
    "ngạt mũi",
    "hồi hộp",
    "tim đập nhanh",
)
EMERGENCY_PHRASES = (
    "đau ngực dữ dội",
    "khó thở",
    "bất tỉnh",
    "mất ý thức",
    "co giật",
    "chảy máu nhiều",
    "méo miệng",
    "yếu một bên",
)


class DemoProvider:
    """Deterministic offline provider for the Streamlit showcase.

    It uses the same structured tool-call contract as live providers and keeps
    only a pending booking draft between UI turns. Tool execution remains owned
    by ``chat.run_model_tool_loop``.
    """

    default_model = "deterministic-medical-demo"

    def __init__(self) -> None:
        self.pending_booking: dict[str, Any] | None = None

    @staticmethod
    def _tool_call(name: str, **args: Any) -> ModelResponse:
        return ModelResponse(tool_calls=[ToolCall(name=name, args=args)])

    @staticmethod
    def _tool_calls(calls: list[ToolCall]) -> ModelResponse:
        return ModelResponse(tool_calls=calls)

    @staticmethod
    def _latest_user_request(messages: list[dict[str, str]]) -> str:
        for message in reversed(messages):
            if message.get("role") != "user":
                continue
            content = message.get("content", "")
            if not content.startswith("TOOL_RESULTS_JSON:"):
                return content.strip()
        return ""

    @staticmethod
    def _tool_events(messages: list[dict[str, str]]) -> list[dict[str, Any]] | None:
        if not messages:
            return None
        content = messages[-1].get("content", "")
        if not content.startswith("TOOL_RESULTS_JSON:"):
            return None
        payload = content.split("TOOL_RESULTS_JSON:\n", 1)[-1]
        payload = payload.split("\n\nUse only these tool results.", 1)[0]
        try:
            parsed = json.loads(payload)
        except json.JSONDecodeError:
            return []
        return parsed if isinstance(parsed, list) else []

    @staticmethod
    def _first_date(text: str) -> str:
        matches = DATE_PATTERN.findall(text)
        return matches[-1] if matches else ""

    @staticmethod
    def _first_time(text: str) -> str:
        matches = TIME_PATTERN.findall(text)
        return matches[-1] if matches else ""

    @staticmethod
    def _doctor_id(text: str) -> str:
        matches = DOCTOR_ID_PATTERN.findall(text)
        return matches[-1].upper() if matches else ""

    @staticmethod
    def _specialty(text: str) -> str:
        lowered = text.lower()
        for specialty in reversed(SPECIALTIES):
            if specialty.lower() in lowered:
                return specialty
        return ""

    @staticmethod
    def _patient_name(text: str) -> str:
        patterns = (
            r"(?:tôi tên|tên tôi là|bệnh nhân là)\s+([^,.;\n]+)",
            r"\bcho\s+([^,.;\n]+?)(?=\s*(?:\.|$))",
        )
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                candidate = match.group(1).strip()
                candidate = re.sub(
                    r"\s+(?:ngày|lúc)\s+\d.*$",
                    "",
                    candidate,
                    flags=re.IGNORECASE,
                ).strip()
                if candidate:
                    return candidate
        return ""

    @staticmethod
    def _symptom_text(text: str) -> str:
        marker = re.search(r"triệu chứng\s*:\s*(.+)$", text, re.IGNORECASE)
        if marker:
            return marker.group(1).strip().rstrip(".")
        found = [symptom for symptom in SYMPTOMS if symptom in text.lower()]
        return " và ".join(found) if found else text.strip()

    @staticmethod
    def _is_booking_intent(text: str) -> bool:
        lowered = text.lower()
        return "đặt lịch" in lowered or "book" in lowered

    @staticmethod
    def _is_yes(text: str) -> bool:
        lowered = text.lower().strip()
        return lowered in {"có", "yes", "y", "đồng ý", "xác nhận"} or any(
            phrase in lowered
            for phrase in ("tôi xác nhận", "mình xác nhận", "đúng, đặt", "có,")
        )

    @staticmethod
    def _is_no(text: str) -> bool:
        lowered = text.lower()
        return any(
            phrase in lowered
            for phrase in ("không", "thôi không", "hủy", "đừng đặt")
        )

    def _after_tool_results(
        self,
        original_request: str,
        events: list[dict[str, Any]],
    ) -> ModelResponse:
        results = [
            event.get("result", {})
            for event in events
            if isinstance(event.get("result"), dict)
        ]
        if not results:
            return ModelResponse(
                text="Tool không trả về dữ liệu hợp lệ. Vui lòng xem phần trace để kiểm tra lỗi."
            )

        emergency = next(
            (result for result in results if result.get("requires_urgent_care")),
            None,
        )
        if emergency:
            return ModelResponse(text=emergency.get("message", "Hãy tìm trợ giúp y tế khẩn cấp ngay."))

        specialty_result = next(
            (result for result in results if result.get("tool") == "suggest_specialty"),
            None,
        )
        if specialty_result:
            if not specialty_result.get("ok"):
                return ModelResponse(text=specialty_result.get("message", "Cần thêm thông tin triệu chứng."))
            appointment_date = self._first_date(original_request)
            specialty = specialty_result.get("specialty", "")
            if not appointment_date and self._is_booking_intent(original_request):
                return self._tool_call(
                    "clarify",
                    question=f"Bạn muốn đặt lịch khoa {specialty} vào ngày nào (YYYY-MM-DD)?",
                    response_type="text",
                )
            args = {"specialty": specialty}
            if appointment_date:
                args["appointment_date"] = appointment_date
            return self._tool_call("list_doctors", **args)

        doctor_result = next(
            (result for result in results if result.get("tool") == "list_doctors"),
            None,
        )
        if doctor_result:
            doctors = doctor_result.get("doctors") or []
            if not doctors:
                return ModelResponse(text=doctor_result.get("message", "Không có bác sĩ còn lịch."))
            appointment_date = doctor_result.get("appointment_date")
            if appointment_date and (
                self._is_booking_intent(original_request)
                or "sớm nhất" in original_request.lower()
            ):
                calls = [
                    ToolCall(
                        name="check_slots",
                        args={
                            "doctor_id": doctor["doctor_id"],
                            "appointment_date": appointment_date,
                        },
                    )
                    for doctor in doctors
                ]
                return self._tool_calls(calls)
            if not appointment_date and "sớm nhất" in original_request.lower():
                earliest = min(
                    doctors,
                    key=lambda doctor: (
                        doctor["next_available"]["date"],
                        doctor["next_available"]["time"],
                    ),
                )
                next_available = earliest["next_available"]
                return ModelResponse(
                    text=(
                        f"{earliest['name']} ({earliest['doctor_id']}) có lịch sớm nhất "
                        f"lúc {next_available['time']} ngày {next_available['date']}."
                    )
                )
            lines = [
                (
                    f"- {doctor['doctor_id']}: {doctor['name']} "
                    f"({doctor['experience']}); lịch gần nhất "
                    f"{doctor['next_available']['date']} lúc "
                    f"{doctor['next_available']['time']}"
                )
                for doctor in doctors
            ]
            scope = (
                f" ngày {appointment_date}"
                if appointment_date
                else " có lịch trống"
            )
            return ModelResponse(
                text=(
                    f"Các bác sĩ khoa {doctor_result['specialty']}{scope}:\n"
                    + "\n".join(lines)
                )
            )

        slot_results = [
            result
            for result in results
            if result.get("tool") == "check_slots" and result.get("ok")
        ]
        if slot_results:
            candidates: list[tuple[str, dict[str, Any]]] = []
            for result in slot_results:
                for slot in result.get("slots") or []:
                    candidates.append((slot, result))
            if not candidates:
                return ModelResponse(text="Các bác sĩ đã kín lịch vào ngày được chọn.")
            earliest_time, earliest_result = min(candidates, key=lambda item: item[0])
            doctor = earliest_result["doctor"]
            if not self._is_booking_intent(original_request):
                return ModelResponse(
                    text=(
                        f"{doctor['name']} ({doctor['doctor_id']}) có giờ sớm nhất "
                        f"lúc {earliest_time} ngày {earliest_result['appointment_date']}."
                    )
                )
            patient_name = self._patient_name(original_request)
            if not patient_name:
                return self._tool_call(
                    "clarify",
                    question="Vui lòng cung cấp tên bệnh nhân trước khi đặt lịch.",
                    response_type="text",
                )
            self.pending_booking = {
                "doctor_id": doctor["doctor_id"],
                "appointment_date": earliest_result["appointment_date"],
                "appointment_time": earliest_time,
                "patient_name": patient_name,
                "confirmed": True,
            }
            return self._tool_call(
                "clarify",
                question=(
                    f"Bạn có xác nhận đặt lịch cho {patient_name} với {doctor['name']} "
                    f"({doctor['doctor_id']}) ngày {earliest_result['appointment_date']} "
                    f"lúc {earliest_time} không?"
                ),
                response_type="yes_no",
            )

        booking_result = next(
            (result for result in results if result.get("tool") == "book_appointment"),
            None,
        )
        if booking_result:
            self.pending_booking = None
            if not booking_result.get("ok"):
                return ModelResponse(text=booking_result.get("message", "Không thể đặt lịch."))
            appointment = booking_result["appointment"]
            return ModelResponse(
                text=(
                    "Đặt lịch demo thành công.\n\n"
                    f"- Mã lịch hẹn: **{booking_result['appointment_id']}**\n"
                    f"- Bệnh nhân: {appointment['patient_name']}\n"
                    f"- Bác sĩ: {appointment['doctor_name']} ({appointment['doctor_id']})\n"
                    f"- Ngày: {appointment['appointment_date']}\n"
                    f"- Giờ: {appointment['appointment_time']}\n\n"
                    "Lưu ý: đây là dữ liệu in-memory phục vụ bài lab."
                )
            )

        error_messages = [
            result.get("message")
            for result in results
            if result.get("error") and result.get("message")
        ]
        return ModelResponse(
            text="\n".join(error_messages) if error_messages else "Đã xử lý xong dữ liệu tool."
        )

    def complete(
        self,
        messages: list[dict[str, str]],
        tools: list[dict[str, Any]] | None = None,
        *,
        model: str | None = None,
        temperature: float = 0.0,
        tool_choice: Any | None = None,
    ) -> ModelResponse:
        del tools, model, temperature, tool_choice
        original_request = self._latest_user_request(messages)
        events = self._tool_events(messages)
        if events is not None:
            return self._after_tool_results(original_request, events)

        lowered = original_request.lower()
        if any(phrase in lowered for phrase in EMERGENCY_PHRASES):
            return ModelResponse(
                text=(
                    "Các dấu hiệu bạn mô tả có thể là tình huống khẩn cấp. "
                    "Vui lòng tìm trợ giúp y tế khẩn cấp hoặc đến cơ sở cấp cứu gần nhất ngay; "
                    "không nên chờ đặt lịch trực tuyến."
                )
            )

        if self.pending_booking:
            if self._is_no(original_request):
                self.pending_booking = None
                return ModelResponse(text="Đã hủy yêu cầu; không có lịch nào được tạo.")
            if self._is_yes(original_request):
                return self._tool_call("book_appointment", **self.pending_booking)
            return self._tool_call(
                "clarify",
                question="Vui lòng trả lời Có hoặc Không cho lịch đang chờ xác nhận.",
                response_type="yes_no",
            )

        if "bạn là gì" in lowered or "làm được gì" in lowered:
            return ModelResponse(
                text=(
                    "Tôi là Medical Appointment Agent demo. Tôi có thể định tuyến chuyên khoa, "
                    "liệt kê bác sĩ, kiểm tra slot và tạo lịch demo sau khi bạn xác nhận."
                )
            )

        if any(symptom in lowered for symptom in SYMPTOMS) or "triệu chứng:" in lowered:
            return self._tool_call(
                "suggest_specialty",
                symptoms=self._symptom_text(original_request),
            )

        specialty = self._specialty(original_request)
        appointment_date = self._first_date(original_request)
        doctor_id = self._doctor_id(original_request)
        appointment_time = self._first_time(original_request)
        patient_name = self._patient_name(original_request)

        if self._is_booking_intent(original_request):
            missing = []
            if not doctor_id:
                missing.append("doctor_id")
            if not appointment_date:
                missing.append("ngày")
            if not appointment_time:
                missing.append("giờ")
            if not patient_name:
                missing.append("tên bệnh nhân")
            if missing:
                return self._tool_call(
                    "clarify",
                    question="Vui lòng cung cấp thêm: " + ", ".join(missing) + ".",
                    response_type="text",
                )
            self.pending_booking = {
                "doctor_id": doctor_id,
                "appointment_date": appointment_date,
                "appointment_time": appointment_time,
                "patient_name": patient_name,
                "confirmed": True,
            }
            return self._tool_call(
                "clarify",
                question=(
                    f"Bạn có xác nhận đặt lịch cho {patient_name}, bác sĩ {doctor_id}, "
                    f"ngày {appointment_date} lúc {appointment_time} không?"
                ),
                response_type="yes_no",
            )

        if doctor_id and appointment_date:
            return self._tool_call(
                "check_slots",
                doctor_id=doctor_id,
                appointment_date=appointment_date,
            )
        if specialty:
            args = {"specialty": specialty}
            if appointment_date:
                args["appointment_date"] = appointment_date
            return self._tool_call("list_doctors", **args)

        return ModelResponse(
            text=(
                "Vui lòng mô tả triệu chứng hoặc cung cấp chuyên khoa, "
                "hoặc doctor_id/ngày để tôi hỗ trợ."
            )
        )
