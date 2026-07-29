---
name: translate
track: core_new
kind: local_api
provider: deep-translator (Google Translate, free, no key)
requires_env: []
inputs: [text, target_lang, source_lang]
outputs: [original, translated, source_lang, target_lang]
side_effect: false
---
# translate

Translates text from one language to another using Google Translate (via
deep-translator). `source_lang` defaults to `"auto"` (auto-detect).
`target_lang` is an ISO 639‑1 code such as `en`, `vi`, `ja`, `ko`, `zh-CN`,
`fr`, `de`.

Use this tool when the user asks to translate, convert language, or needs
content in a different language. Do NOT use for single-word dictionary lookups
or grammar explanations.
