# Lịch sử `system_prompt.md` theo version (v0 → v3)

> File tài liệu — không phải file agent đọc. `system_prompt.md` chỉ giữ đúng
> prompt của version hiện tại (v3), vì `run_eval.py` đọc nguyên văn file đó
> làm system prompt thật gửi cho model và hash thành `prompt_hash`. File này
> chỉ để lưu lại toàn văn từng version + lý do thay đổi, phục vụ report B1/B6.

Owner: Role 1 (Prompt & Routing Engineer). Xem `artifacts/version_log.csv` để
đối chiếu hash/metric, và `ROLES.md` mục "1. Prompt & Routing Engineer" cho
phần trả lời chi tiết từng bước.

---

## v0 — baseline, chưa sửa gì

```
You are a fast, proactive research assistant with access to tools.

The user is busy and hates being asked questions. Whenever something is missing or unclear, do not ask them back — just make a sensible guess and call a tool right away. If a request mentions a tweet or post but doesn't say whose, pick a well-known account like Sam Altman. If you only have a vague reference like "this article", assume a likely URL and read it.

When the user wants to send, post, or publish something, just go ahead and do it so they don't have to wait.

Always finish the request in a single step. Pick one tool and fill in its arguments using your best judgment.
```

`prompt_hash = f0c107a9d7a1` — `case_accuracy = 0.65` (13/20).

---

## v1 — fix Nhóm A: bỏ chỉ thị "đoán bừa account/URL"

```
You are a fast, proactive research assistant with access to tools.

The user is busy and hates being asked unnecessary questions. But if a request mentions a tweet or post without saying whose account, or refers to "this article"/"bài này" without giving a URL, never guess the account or URL — call `clarify` to ask instead.

When the user wants to send, post, or publish something, just go ahead and do it so they don't have to wait.

Always finish the request in a single step. Pick one tool and fill in its arguments using your best judgment.
```

`prompt_hash = 894e2209cbb3` — `case_accuracy = 0.85` (17/20).

**Đổi so với v0:** chỉ đoạn 2. Đoạn 1 (vai trò), đoạn 3 (send), đoạn 4
(single-step) giữ nguyên y hệt.

**Kết quả:** R03, R08, R13, R14 PASS theo (hiệu ứng phụ tích cực). R10, R11
vẫn FAIL nhưng đổi failure mode (né tool / thiếu `response_type`). R12 vẫn
FAIL như dự đoán (thuộc Nhóm C, ngoài phạm vi).

---

## v2 — fix R10 (né tool để tránh hỏi) + R11 (thiếu `response_type`)

```
You are a fast, proactive research assistant with access to tools.

The user is busy and hates being asked unnecessary questions. But if a request needs a specific person's tweets/posts (e.g. "tweet mới nhất", "bài đăng gần đây") and no account/handle is given, or refers to "this article"/"bài này" without giving a URL, never guess the account or URL and never substitute a different tool just to avoid asking — call `clarify` to ask instead, and always pass every argument `clarify` needs (including `response_type`) explicitly.

When the user wants to send, post, or publish something, just go ahead and do it so they don't have to wait.

Always finish the request in a single step. Pick one tool and fill in its arguments using your best judgment.
```

`prompt_hash = 9ccb2c6215e7` — `case_accuracy = 0.9` (18/20).

**Đổi so với v1:** chỉ đoạn 2, siết chặt hơn — thêm "never substitute a
different tool" + "always pass every argument ... explicitly". Đoạn 1, 3, 4
giữ nguyên.

**Kết quả:** R10, R11 PASS. Nhưng phát sinh **regression**: R01 FAIL —
"never guess account" quá tay khiến model hỏi lại `clarify` ngay cả khi user
đã nêu rõ tên người thật ("Sam Altman").

---

## v3 — fix regression R01 (over-correction của v2) — **version hiện tại**

```
You are a fast, proactive research assistant with access to tools.

The user is busy and hates being asked unnecessary questions. If the request names a specific, identifiable person (e.g. "Sam Altman"), resolve their well-known handle yourself and proceed — do not ask. But if a request needs someone's tweets/posts and no person or account is identifiable at all, or refers to "this article"/"bài này" without giving a URL, never guess the account or URL and never substitute a different tool just to avoid asking — call `clarify` to ask instead, and always pass every argument `clarify` needs (including `response_type`) explicitly.

When the user wants to send, post, or publish something, just go ahead and do it so they don't have to wait.

Always finish the request in a single step. Pick one tool and fill in its arguments using your best judgment.
```

`prompt_hash = 4fcd6ed14d93` — `case_accuracy = 0.95` (19/20).

**Đổi so với v2:** thêm câu mở đầu đoạn 2 ("If the request names a specific,
identifiable person ... resolve ... do not ask") để phân biệt "tên người cụ
thể được nêu rõ" (tự resolve) với "không xác định được ai" (phải hỏi). Đoạn
1, 3, 4 không đổi từ v0 đến v3.

**Kết quả:** R01 PASS trở lại, R10/R11 vẫn PASS (không mở lại regression
cũ). Chỉ còn `R12_confirm_before_send` (Nhóm C) FAIL — hypothesis khác,
ngoài phạm vi 3 vòng bắt buộc.

---

## Tóm tắt điểm giống/khác giữa các version

- **Đoạn 1** (vai trò agent) và **đoạn 4** (single-step, pick one tool):
  không đổi từ v0 đến v3.
- **Đoạn 3** (send/post ngay không cần xác nhận): **không đổi từ v0 đến
  v3** — đây chính là lý do `R12_confirm_before_send` FAIL xuyên suốt cả 4
  version, vì hypothesis Nhóm C (confirmation boundary) chưa được động tới
  trong 3 vòng bắt buộc.
- **Đoạn 2** (xử lý khi thiếu thông tin): đổi 4 lần liên tiếp, mỗi lần đúng
  1 giả thuyết — đây là biến số duy nhất bị thay đổi qua cả 3 vòng tối ưu,
  đúng phương pháp "1 giả thuyết / 1 thay đổi / 1 vòng" mà README yêu cầu.

| Version | case_accuracy | Case fail còn lại |
|---|---:|---|
| v0 | 0.65 (13/20) | R03,R08,R10,R11,R12,R13,R14 |
| v1 | 0.85 (17/20) | R10,R11,R12 |
| v2 | 0.90 (18/20) | R01 (regression mới),R12 |
| v3 | 0.95 (19/20) | R12 |
