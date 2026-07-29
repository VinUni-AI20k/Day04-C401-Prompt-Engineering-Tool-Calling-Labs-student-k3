---
name: summarize_text
track: custom
kind: python_logic
provider: Local Python
inputs: [text, max_bullets, language]
outputs: [summary]
side_effect: false
---
# summarize_text

Tóm tắt một đoạn văn bản dài hoặc bài viết thành các ý chính ngắn gọn theo số lượng dòng yêu cầu.
