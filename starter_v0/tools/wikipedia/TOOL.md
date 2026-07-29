---
name: wikipedia
track: team (custom)
kind: live_api
provider: Wikipedia REST API
requires_env: []
inputs: [query, lang, max_results]
outputs: [items]
side_effect: false
---
# wikipedia

Tra cứu tóm tắt bách khoa toàn thư trên Wikipedia theo `query`. Trả về danh sách
bài viết khớp nhất, mỗi item có `title`, `url`, `source`, `summary` (đoạn trích
ngắn). Không cần API key.

Dùng khi: câu hỏi cần thông tin nền/định nghĩa/canonical về một người, tổ chức,
khái niệm (ví dụ "OpenAI là gì?", "Sam Altman là ai?").

Không dùng khi: cần tin mới nhất/theo thời gian thực (dùng `lookup` với
`topic="news"`), hoặc đã biết sẵn URL cụ thể cần đọc (dùng `fetch`).

`lang`: mã ngôn ngữ Wikipedia, mặc định `"vi"`. Đổi sang `"en"` nếu chủ đề khả
năng thiếu bài tiếng Việt (thuật ngữ kỹ thuật hẹp, người/tổ chức ít nổi tiếng
ở Việt Nam).
