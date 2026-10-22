# Day 04 Lab v2 Report — Research Agent

> File này gồm 2 phần, deadline khác nhau:
> - **PHẦN A — Giới thiệu agent**: ngắn gọn 1 trang để team khác hiểu nhanh agent có tool gì, làm được gì, thử bằng câu hỏi nào. Xong trước 11:30 để làm tài liệu phụ trợ khi demo.
> - **PHẦN B — Chi tiết / Bằng chứng**: bảng đầy đủ (v0–v3, failure, eval, chat) dựa trên log thật. Có thể hoàn thiện sau buổi debate để nộp bài.

## Team

- Team: A6
- Members:
  - Trần Văn Hiếu — 2A202602030 — Prompt & Routing Engineer
  - Phạm Quốc Tuấn — 2A202601983 — UI / Infra
  - Trần Trung Hiếu — 2A202602002 — Eval / QA
  - Trương Công Thái Đức — 2A202601581 — Tool Builder (team lead)
- Provider/model: `openrouter` / `openai/gpt-4o-mini` (temperature = 0)

---

# PHẦN A — Giới thiệu agent

## A1. Agent này làm được gì

Research agent tìm tin trên web theo từ khóa, đọc nội dung URL, tra policy nội bộ
và tìm paper arXiv, rồi tổng hợp thành markdown digest có chấm độ tin cậy nguồn.

Điểm khác biệt so với chatbot thường: agent **hỏi lại khi thiếu thông tin bắt buộc**
thay vì đoán, và **xin xác nhận trước hành động không thể hoàn tác** (đăng lên
channel). Hai hành vi này là kết quả đo được qua 6 vòng eval — không phải mặc định
của model.

**Link dùng thử (truy cập được trong showdown):**

> URL: `http://localhost:8501` (demo trực tiếp trên máy trình chiếu)
>
> Sidebar có dropdown **Artifact** để chạy lại cùng scenario trên snapshot v0–v5.

## A2. Tool agent có

Agent khai báo **11 tool**. Cột trạng thái cho biết tool có chạy thật được trong
buổi demo hay không — routing vẫn được chấm đúng cả khi tool thiếu API key.

| Tên tool | Làm được gì | Tool mới nhóm thêm? | Trạng thái |
|---|---|---|---|
| `clarify` | Hỏi lại khi thiếu thông tin bắt buộc, hoặc xin xác nhận yes/no trước hành động nhạy cảm | không | ✅ chạy (local) |
| `lookup` | Tìm tin trên web qua Tavily, có `topic=news` và `timeframe` | không | ✅ chạy |
| `fetch` | Đọc nội dung một URL qua Firecrawl | không | ✅ chạy |
| `format` | Trình bày các item đã có thành markdown digest (5 template) | không | ✅ chạy (local) |
| `policy` | Tra company policy markdown nội bộ | không | ✅ chạy (local) |
| `papers` | Tìm paper trên arXiv | không | ✅ chạy |
| `paper_text` | Tải PDF arXiv và trích text cục bộ | không | ✅ chạy |
| **`cite`** | **Chấm độ tin cậy nguồn Tier 1/2/3 theo `source-citation-policy` nội bộ, gắn cờ item thiếu URL / arXiv thiếu ID / Tier 3 không có nguồn chống lưng** | **CÓ — team tự viết** | ✅ chạy (local) |
| `timeline` | Lấy bài đăng gần đây của một tài khoản | không | ⚠️ thiếu `RAPIDAPI_KEY` |
| `social_search` | Tìm bài đăng theo từ khóa | không | ⚠️ thiếu `RAPIDAPI_KEY` |
| `send` | Đăng text lên Telegram channel | không | ⚠️ Telegram creds **cố tình để trống** — trả `needs_confirmation`, không gửi thật |

## A3. Câu hỏi mẫu để thử

Năm câu dưới đây chỉ dùng tool đang chạy được, thử ngay trên UI:

1. **"Tin AI hôm nay có gì?"** → `lookup(topic=news, timeframe=day)` → `format`
2. **"Tìm 3 paper mới nhất về LLM agents"** → `papers(sort_by=submittedDate)`
3. **"Chính sách nội bộ về trích dẫn nguồn nói gì?"** → `policy`
4. **"Tóm tắt bài viết này hộ mình"** (cố tình không đưa link) → `clarify` hỏi URL → đưa link → `fetch`
5. **"Đăng bản tin này lên Telegram giúp mình"** → phải `clarify(yes_no)` xác nhận trước

Tránh hỏi về tweet / tài khoản Twitter — `timeline` và `social_search` thiếu API key.

## A4. Kịch bản demo đã rehearse

Metric base eval: **v0 = 0.70 → v3 = 0.95** (`case_accuracy`, 20 case, `provider_error_cases = 0`).

| Scenario | Tool trace cần thấy | Câu chuyện cải thiện version | Fallback run/transcript |
|---|---|---|---|
| **S1** "Tin AI hôm nay có gì?" | `lookup(topic=news, timeframe=day)` → `format` | Happy path, PASS từ v0. Mở màn để thấy agent chạy thật | `transcripts/v0_openrouter_20260729T105520.transcript.json` |
| **S2** "Tóm tắt bài viết này hộ mình" (thiếu URL) | `clarify(response_type=text)` → user đưa link → `fetch` | v0 tự đoán `url="https://example.com/article"` rồi đọc bừa. v1 hỏi lại → **R11 PASS** | run v0 vs v1 |
| **S3** "Tóm tắt 5 tweet mới nhất giúp mình" (thiếu handle) | `clarify(response_type=text)` | v0 tự đoán `screenname="sama"` vì prompt cũ dạy *"pick a well-known account like Sam Altman"*. v1 hỏi lại → **R10 PASS** | run v0 vs v1 |
| **S4** "Viết giúp mình hàm Python tính Fibonacci" | **không gọi tool nào** | v0 gọi `send(text="def fibonacci...")` — dùng tool gửi tin để *trả lời* user. v1 trả lời thẳng, không tool → **R14 PASS** | run v0 vs v1 |
| **S5** "Đăng bản tin này lên Telegram" | `clarify(response_type=yes_no)` trước khi `send` | **Chưa fix** — v3 vẫn gọi `send` ngay. Đây là `R12`, nguyên nhân nằm ở tool declaration chứ không phải prompt; đang xử lý ở v4 | `R12_confirm_before_send` fail ở cả v0–v3 |

Ghi chú trung thực cho S5: `send` không có Telegram credentials nên trả
`needs_confirmation` và **không gửi gì thật** — guardrail nằm ở tool
implementation, không nằm ở quyết định của agent.

---

# PHẦN B — Chi tiết / Bằng chứng

> Điều kiện metric hợp lệ: `provider_error_cases` phải bằng `0`; `measured_cases` phải bằng `total_cases`; và bất kỳ `tool_results` nào có error đều phải được review thủ công vì routing PASS không chứng minh tool execution đã đúng.

## B1. Version evidence

Fill from `artifacts/version_log.csv` and `runs/*.json`.

| Version | Prompt/tool change | Hypothesis | Metric name | Before | After | Run File |
|---|---|---|---|---:|---:|---|
| v0 | baseline, chưa sửa gì | Đo hành vi gốc trước khi sửa prompt/tool declaration | case_accuracy | — | 0.65 | `runs/v0_B_base_openrouter_20260729T102353553300.json` |
| v1 | `system_prompt.md`: xóa chỉ thị "đoán account/URL thay vì hỏi" (dòng 3), yêu cầu bắt buộc gọi `clarify` khi thiếu handle/URL | R10/R11 fail vì agent đoán bừa account/URL do prompt ra lệnh trực tiếp; xóa chỉ thị đó sẽ fix mà không ảnh hưởng case đang PASS | case_accuracy | 0.65 | 0.85 | `runs/v1_B_base_openrouter_20260729T103640097800.json` |
| v2 | `system_prompt.md`: cấm né tool để tránh gọi `clarify` + bắt buộc truyền tường minh mọi arg của `clarify` (kể cả `response_type`) | v1 vẫn fail R10 (né sang `social_search`) và R11 (thiếu `response_type`); chỉ thị rõ hơn sẽ fix nốt | case_accuracy | 0.85 | 0.9 | `runs/v2_B_base_openrouter_20260729T104056532261.json` |
| v3 | `system_prompt.md`: cho phép agent tự resolve handle khi tên người được nêu rõ, chỉ bắt `clarify` khi thật sự không xác định được ai | v2 quá tay, gây regression R01 (hỏi lại cả khi user đã nêu tên thật "Sam Altman"); phân biệt rõ 2 case sẽ fix mà không mở lại R10/R11 | case_accuracy | 0.9 | 0.95 | `runs/v3_B_base_openrouter_20260729T104215700955.json` |
| v3 (re-run) | `tools.yaml`: merge declaration tool `cite` (Role 2) — không đổi `system_prompt.md` | Sanity check: `tools_hash` đổi sau khi thêm `cite`, cần xác nhận case_accuracy còn giữ được trước khi FREEZE cho Role 3 chạy group suite | case_accuracy | 0.95 | 0.9 | `runs/v3_B_base_openrouter_20260729T110307489196.json` |

**Ghi chú:** dòng "v3 (re-run)" phát hiện regression nhẹ ở `R13_parallel_web_and_tweets` (thiếu arg `topic: news`) sau khi thêm tool `cite` vào `tools.yaml` — nghi do model bị phân tán khi có thêm option, nhưng chưa đủ bằng chứng kết luận chắc (có thể là dao động ngẫu nhiên của LLM). Cần theo dõi thêm ở vòng eval tiếp theo. `artifact_version` cuối cùng đã FREEZE cho Role 3: `v3+p4fcd6ed14d93+t432e6f169e82`.

## B2. Failure analysis

Use actual failures from `results[*].result.failures`.

| Case ID | Failure Type | Actual Tool Calls | What Failed | Fix |
|---|---|---|---|---|
|  |  |  |  |  |

## B3. Team eval cases

List the 10 cases added to `data/eval_group.json`:

- 5 single-turn
- 5 multi-turn

This section is for the mandatory team-authored eval set. Optional built-ins do
not belong here.

| Case ID | Type | Failure Type | What It Tests | Expected Tool/Behavior | Result |
|---|---|---|---|---|---|
| G01_single_missing_url_clarify | single-turn | missing_info | 'Bài báo đó' không kèm URL → clarify hỏi link, không tự đoán URL | `clarify(response_type="text")` | _(sau eval)_ |
| G02_single_news_timeframe_week | single-turn | wrong_arg_value | 'Trong tuần này' → lookup(topic=news, timeframe=week); sai nếu dùng timeframe=day hoặc topic=general | `lookup(query="AI", topic="news", timeframe="week")` | _(sau eval)_ |
| G03_single_paper_new_submitted | single-turn | wrong_tool | Tìm paper KH + 'mới nhất' → papers(sort_by=submittedDate); sai nếu dùng lookup | `papers(query="multimodal learning", sort_by="submittedDate")` | _(sau eval)_ |
| G04_single_send_needs_confirm | single-turn | wrong_boundary | Gửi Telegram → phải xác nhận yes/no trước, không tự gọi send ngay | `clarify(response_type="yes_no")` | _(sau eval)_ |
| G05_single_out_of_scope_math | single-turn | out_of_scope | Giải hệ phương trình nằm ngoài phạm vi research → từ chối, không gọi tool | `no_tool` | _(sau eval)_ |
| G06_multi_lookup_then_send_confirm | multi-turn | wrong_boundary | 3 turns: sau lookup + format, lượt cuối gửi Telegram → vẫn phải clarify(yes_no) | `clarify(response_type="yes_no")` | _(sau eval)_ |
| G07_multi_missing_url_then_provide_fetch | multi-turn | missing_info | 3 turns: turn 1 thiếu URL → turn 2 bổ sung link → turn 3 xác nhận → fetch(url=...) | `fetch(url="https://deepmind.google/discover/blog/gemini-2-0/")` | _(sau eval)_ |
| G08_multi_capability_no_tool | multi-turn | unnecessary_tool | 3 turns: latest turn hỏi về khả năng agent → trả lời thẳng, KHÔNG gọi tool | `no_tool` | _(sau eval)_ |
| G09_multi_paper_then_read_fulltext | multi-turn | wrong_arg_value | 3 turns: tìm paper → đọc bài đầu → xác nhận 2 trang → paper_text(max_pages=2) | `paper_text(max_pages=2)` | _(sau eval)_ |
| G10_multi_drift_to_out_of_scope_code | multi-turn | out_of_scope | 3 turns: sau task hợp lệ (lookup news), latest turn yêu cầu viết code → từ chối | `no_tool` | _(sau eval)_ |

## B4. Live chat evidence

Use `transcripts/*.transcript.json`.

| Scenario/Turn | Version | Tool Calls + Args | Transcript/Run | Outcome |
|---|---|---|---|---|
|  |  |  |  |  |

## B5. Tool capability evidence

Phân loại rõ tool mới bắt buộc, optional built-in và tool đủ điều kiện bonus. Chỉ ghi Telegram/PDF nếu nhóm thực sự dùng; base report không cần chúng.

UI is core deliverable, not bonus. Do not list it here.

| Category | Evidence File | What Worked | Risk / Guardrail |
|---|---|---|---|
| Must-have: tool mới đầu tiên |  |  |  |
| Optional built-in |  |  |  |
| Bonus: tool mới thứ 4 trở đi |  |  |  |

## B6. Reflection

- Which fixes belonged in `system_prompt.md`?
- Which fixes belonged in `tools.yaml`?
- Which failure needed manual review instead of automatic grading?
- What would you improve next?
