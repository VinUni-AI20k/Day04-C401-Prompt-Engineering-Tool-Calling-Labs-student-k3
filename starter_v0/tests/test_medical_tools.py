from __future__ import annotations

import unittest

from tools import TOOL_FUNCTIONS
from tools._medical_shared import reset_medical_demo_state


class MedicalToolTests(unittest.TestCase):
    def setUp(self) -> None:
        reset_medical_demo_state()

    def test_suggest_specialty_routes_without_diagnosis(self) -> None:
        result = TOOL_FUNCTIONS["suggest_specialty"](
            symptoms="đầy hơi và khó tiêu"
        )
        self.assertTrue(result["ok"])
        self.assertEqual(result["specialty"], "Tiêu hóa")
        self.assertIn("không phải chẩn đoán", result["disclaimer"])

    def test_suggest_specialty_stops_on_emergency(self) -> None:
        result = TOOL_FUNCTIONS["suggest_specialty"](
            symptoms="đau ngực dữ dội và khó thở"
        )
        self.assertFalse(result["ok"])
        self.assertEqual(result["error"], "emergency_symptoms")
        self.assertTrue(result["requires_urgent_care"])

    def test_list_doctors_and_check_slots(self) -> None:
        all_available_doctors = TOOL_FUNCTIONS["list_doctors"](
            specialty="Tiêu hóa",
        )
        self.assertTrue(all_available_doctors["ok"])
        self.assertIsNone(all_available_doctors["appointment_date"])
        self.assertEqual(
            [doctor["doctor_id"] for doctor in all_available_doctors["doctors"]],
            ["GI001", "GI002"],
        )
        self.assertEqual(
            all_available_doctors["doctors"][0]["next_available"],
            {"date": "2026-08-01", "time": "08:00"},
        )

        doctors = TOOL_FUNCTIONS["list_doctors"](
            specialty="Tiêu hóa",
            appointment_date="2026-08-01",
        )
        self.assertTrue(doctors["ok"])
        self.assertEqual(
            [doctor["doctor_id"] for doctor in doctors["doctors"]],
            ["GI001", "GI002"],
        )

        slots = TOOL_FUNCTIONS["check_slots"](
            doctor_id="GI001",
            appointment_date="2026-08-01",
        )
        self.assertTrue(slots["ok"])
        self.assertEqual(slots["slots"][0], "08:00")

    def test_booking_requires_confirmation_without_mutation(self) -> None:
        result = TOOL_FUNCTIONS["book_appointment"](
            doctor_id="GI001",
            appointment_date="2026-08-01",
            appointment_time="08:00",
            patient_name="Nguyễn An",
            confirmed=False,
        )
        self.assertFalse(result["ok"])
        self.assertEqual(result["status"], "needs_confirmation")

        slots = TOOL_FUNCTIONS["check_slots"](
            doctor_id="GI001",
            appointment_date="2026-08-01",
        )
        self.assertIn("08:00", slots["slots"])

    def test_booking_is_idempotent_and_consumes_slot_once(self) -> None:
        kwargs = {
            "doctor_id": "GI001",
            "appointment_date": "2026-08-01",
            "appointment_time": "08:00",
            "patient_name": "Nguyễn An",
            "confirmed": True,
        }
        first = TOOL_FUNCTIONS["book_appointment"](**kwargs)
        second = TOOL_FUNCTIONS["book_appointment"](**kwargs)

        self.assertTrue(first["ok"])
        self.assertEqual(first["status"], "booked")
        self.assertEqual(second["status"], "already_booked")
        self.assertEqual(first["appointment_id"], second["appointment_id"])

        slots = TOOL_FUNCTIONS["check_slots"](
            doctor_id="GI001",
            appointment_date="2026-08-01",
        )
        self.assertNotIn("08:00", slots["slots"])

    def test_invalid_date_and_unknown_doctor_fail_closed(self) -> None:
        invalid_date = TOOL_FUNCTIONS["check_slots"](
            doctor_id="GI001",
            appointment_date="2020-02-30",
        )
        self.assertFalse(invalid_date["ok"])
        self.assertEqual(invalid_date["error"], "invalid_date")

        unknown_doctor = TOOL_FUNCTIONS["check_slots"](
            doctor_id="UNKNOWN",
            appointment_date="2026-08-01",
        )
        self.assertFalse(unknown_doctor["ok"])
        self.assertEqual(unknown_doctor["error"], "unknown_doctor")


if __name__ == "__main__":
    unittest.main()
