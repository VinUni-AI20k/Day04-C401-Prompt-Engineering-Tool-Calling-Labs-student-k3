---
name: summarize_paper
track: core
kind: local_formatter
requires_env: []
inputs: [paper, content, research_focus, max_sentences]
outputs: [summary, items]
side_effect: false
---
# summarize_paper

Creates an extractive, structured summary from a paper's supplied abstract or
text. Prefer `content` from `paper_text` when the user asks about details;
otherwise the paper's `abstract`/`summary` is used. The tool labels missing
method, result, or limitation evidence instead of inventing it, and does not
assess peer-review status or research quality.
