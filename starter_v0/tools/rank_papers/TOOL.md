---
name: rank_papers
track: core
kind: local_formatter
requires_env: []
inputs: [papers, query, criteria, top_k]
outputs: [ranked_papers, items, recommendation]
side_effect: false
---
# rank_papers

Ranks an existing paper list without fetching data. `relevance` scores matches
between the query and the title/abstract, `recency` scores publication year
relative to the supplied list, and `balanced` weights relevance at 70% and
recency at 30%. Scores communicate prioritization only; they are not a quality,
impact, or peer-review assessment.
