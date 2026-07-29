---
name: source_audit
track: team_required
kind: local_quality_check
requires_env: []
inputs: [items, require_url, require_source]
outputs: [valid_items, valid_count, issues, issue_count, ready_for_digest]
side_effect: false
---
# source_audit

Kiểm tra chất lượng một danh sách nguồn trước khi tạo digest hoặc chia sẻ kết
quả nghiên cứu. Tool phát hiện mục thiếu tiêu đề, thiếu tên nguồn, URL thiếu/sai
và URL trùng lặp. Tool không tìm kiếm, không tải URL và không xác minh tính đúng
đắn của nội dung bài viết.

## Khi nào dùng

Dùng khi người dùng muốn kiểm tra nguồn, kiểm tra trích dẫn hoặc cần bảo đảm
danh sách kết quả đã sẵn sàng để tổng hợp. Không cần gọi cho mỗi yêu cầu tìm
kiếm thông thường.

## Input

- `items`: danh sách item, mỗi item nên có `title`, `url`, `source` và có thể có
  `summary`.
- `require_url`: mặc định `true`; yêu cầu mỗi item phải có URL HTTP(S) hợp lệ.
- `require_source`: mặc định `true`; yêu cầu mỗi item phải nêu tên nguồn.

## Output

- `valid_items`: các item không có lỗi.
- `issues`: lỗi kèm vị trí và mã lỗi, gồm `missing_title`, `missing_source`,
  `missing_url`, `invalid_url`, `duplicate_url` hoặc `invalid_item`.
- `ready_for_digest`: `true` khi danh sách không rỗng và không có lỗi.
