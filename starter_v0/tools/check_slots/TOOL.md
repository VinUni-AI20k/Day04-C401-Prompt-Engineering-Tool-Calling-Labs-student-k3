---
name: check_slots
track: core
kind: local_knowledge
requires_env: []
inputs: [doctor_id, appointment_date]
outputs: [doctor, slots]
side_effect: false
---
# check_slots

Returns current in-memory appointment slots for one stable `doctor_id` and date.
It does not create or reserve an appointment.

