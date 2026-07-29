---
name: source_audit
track: bonus
kind: local_formatter
provider: local_python
requires_env: []
inputs: [items, min_unique_sources]
outputs: [item_count, unique_source_count, unique_sources, source_counts, duplicate_urls, missing_url_count, missing_source_count, diversity_ok, warnings]
side_effect: false
---
# source_audit

Audits a list of research items without making network requests. It normalizes
source domains and URLs, counts unique sources, detects duplicate URLs, reports
missing URLs/source metadata, and checks the result against a configurable
minimum source-diversity threshold.

Use this after collecting research results when the user asks whether the
evidence comes from sufficiently diverse sources or contains duplicates.
