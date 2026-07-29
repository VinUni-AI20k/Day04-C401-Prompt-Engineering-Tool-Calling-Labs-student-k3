---
name: save_paper
track: bonus
kind: action
provider: Local File System
requires_env: []
inputs: [arxiv_id, title, summary, citation_count]
outputs: [saved, file_path, total_saved]
side_effect: local_file_write
requires_confirmation: false
---

# Save Paper Tool

Lưu trữ bài báo khoa học được đề xuất vào danh sách bài báo yêu thích local (`artifacts/saved_papers.json`).
Dùng khi người dùng yêu cầu lưu, bookmark hoặc bookmarking một bài báo khoa học.
