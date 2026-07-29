---
name: citation_analysis
track: core
kind: local_formatter
requires_env: []
inputs: [text, mode, max_references]
outputs: [citation_summary, citations, references, warnings]
side_effect: false
---
# citation_analysis

Analyzes supplied text locally for numeric and author-year citation markers,
reference-section entries, and stable identifiers such as DOI, arXiv IDs, and
URLs. Numeric citations are compared only against numbered reference entries
found in the text. The output is a structural check, not a verification that a
source exists, supports a claim, or is correctly formatted.
