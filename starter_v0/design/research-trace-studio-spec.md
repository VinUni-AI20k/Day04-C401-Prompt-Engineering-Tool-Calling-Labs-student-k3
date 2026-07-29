# Research Trace Studio — implementation spec

Reference: `research-trace-studio-concept.png`

## Product surface

- Left rail: provider/model/version controls, run reset, and saved scenarios.
- Center workspace: run identity, request/response timeline, final response, composer.
- Right inspector: Live Trace, Version Compare, and Transcript evidence.
- Desktop-first at 1440×1000, responsive to a single-column flow below 900 px.

## Design tokens

- Background: `#06111c`
- Sidebar: `#081622`
- Surface: `#0b1b29`
- Raised surface: `#0e2232`
- Border: `#243746`
- Primary text: `#eef6f8`
- Muted text: `#8fa4b3`
- Mint/success: `#76e6b6`
- Coral/error: `#ff837a`
- Radius: 10–12 px
- UI type: Inter/system sans-serif
- Evidence type: SFMono/Consolas/ui-monospace

## Component rules

- Thin borders and low elevation; no gradients or glass effects.
- Inspector anatomy uses tabs, expanders, compact JSON blocks, and status rows.
- JSON, hashes, tool names, run IDs, and artifact IDs use monospace.
- Buttons use mint only for the primary run action; secondary controls stay dark.
- Conversation is an open timeline rather than a grid of dashboard cards.
- Mobile order: configuration, conversation/composer, evidence inspector.

## Required evidence

- User request and final assistant response.
- Every round with tool name, args, result/error, and status.
- Transcript ID/path plus provider, model, version, and artifact version.
- Historical scenario comparison sourced from real run JSON referenced by
  `artifacts/version_log.csv`.
- Downloadable transcript JSON.
