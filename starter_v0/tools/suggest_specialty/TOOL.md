---
name: suggest_specialty
track: core
kind: local_knowledge
requires_env: []
inputs: [symptoms]
outputs: [specialty, matched_symptoms, disclaimer, requires_urgent_care]
side_effect: false
---
# suggest_specialty

Routes a symptom description to a booking specialty. It is not a diagnosis.
Emergency symptoms return an urgent-care stop result instead of a specialty.

