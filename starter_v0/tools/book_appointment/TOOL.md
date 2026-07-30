---
name: book_appointment
track: core
kind: action
requires_env: []
inputs: [doctor_id, appointment_date, appointment_time, patient_name, confirmed]
outputs: [status, appointment_id, appointment]
side_effect: true
requires_confirmation: true
---
# book_appointment

Creates one in-memory demo appointment. It refuses to mutate state unless
`confirmed=true`, validates the selected slot, and is idempotent for an
identical patient/doctor/date/time request.

