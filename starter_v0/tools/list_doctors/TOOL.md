---
name: list_doctors
track: core
kind: local_knowledge
requires_env: []
inputs: [specialty, appointment_date?]
outputs: [doctors]
side_effect: false
---
# list_doctors

Lists doctors for an exact specialty. The appointment date is optional:

- Without a date, returns doctors who have any current demo availability,
  including experience, available dates, and the next available slot.
- With a date, returns only doctors who still have slots on that date.

Use the returned stable `doctor_id` and an exact date for later slot checks and
booking.
