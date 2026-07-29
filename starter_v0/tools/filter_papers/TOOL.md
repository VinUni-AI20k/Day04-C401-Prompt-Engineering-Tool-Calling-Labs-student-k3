---
name: filter_papers
track: core
kind: local_formatter
requires_env: []
inputs: [papers, include_keywords, exclude_keywords, include_authors, exclude_authors, categories, year_from, year_to, max_results]
outputs: [filtered_papers, items, excluded_count, applied_filters, exclusion_reasons]
side_effect: false
---
# filter_papers

Filters an existing list of paper metadata. It never searches for papers or
changes their order. Include keywords must all occur in a paper's title or
abstract; exclude keywords remove a paper when any occurs. Category filtering
keeps papers matching at least one requested arXiv category.

Author filtering is case-insensitive: a paper is kept when it matches at least
one `include_author`, and removed when it matches any `exclude_author`.
