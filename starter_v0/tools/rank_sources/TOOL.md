---
name: rank_sources
track: team
kind: local_analyzer
requires_env: []
inputs: [items, prefer_recent]
outputs: [items, item_count]
side_effect: false
---
# rank_sources

Ranks sources that have already been collected. Official sources rank above
papers, news, social posts, and other sources. Recency breaks ties when
`prefer_recent` is true. This tool does not fetch or publish anything.
