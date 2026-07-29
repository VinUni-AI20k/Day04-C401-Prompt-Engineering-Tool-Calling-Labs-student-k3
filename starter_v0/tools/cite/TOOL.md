---
name: cite
track: core
kind: analysis
requires_env: []
inputs: [items, strict]
outputs: [checked, tier_counts, flagged, items, markdown, policy_ok]
side_effect: false
---
# cite

Chấm độ tin cậy nguồn cho danh sách item đã thu thập, theo
`company_policy/source-citation-policy.md`.

Mỗi item được gán `tier`:

- **Tier 1** — nguồn gốc: blog/doc chính thức, paper, dataset, hồ sơ pháp lý.
- **Tier 2** — báo chí uy tín có dẫn lại bằng chứng gốc.
- **Tier 3** — social post, forum, ảnh chụp, tóm tắt chưa kiểm chứng. Chỉ là
  *signal*, không được trình bày như fact đã xác nhận nếu digest không có
  item Tier 1 hoặc Tier 2 nào chống lưng.

Gắn cờ (`flagged`) khi:

- `missing_url` — item không có URL (policy: *every factual item needs a source URL*).
- `tier3_unsupported` — item Tier 3 mà cả digest không có Tier 1/2 nào.
- `arxiv_incomplete` — link arXiv nhưng thiếu arXiv ID hoặc thiếu title.

`strict=false` (mặc định) chỉ gắn nhãn `early signal / unverified` vào markdown.
`strict=true` loại hẳn item bị flag khỏi markdown.

Dùng **sau** `lookup`/`papers` khi đã có item, và **trước** `format`.
Không dùng để tìm kiếm hay đọc URL.
