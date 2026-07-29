---
name: source_ranker
track: core
kind: local_formatter
provider: local
requires_env: []
inputs: [items, prefer_recent, top_k]
outputs: [items, ranking_notes]
side_effect: false
requires_confirmation: false
---

# source_ranker

Ranks research items by practical credibility signals before the agent formats or cites them.

Use this tool after `lookup`, `fetch`, `social_search`, `papers`, or `policy` when:

- the user asks for credible or best sources;
- there are many candidate items and the agent needs a top subset;
- a digest should prioritize official, paper, policy, or high-signal sources.

The tool is local and deterministic. It does not call external APIs.
