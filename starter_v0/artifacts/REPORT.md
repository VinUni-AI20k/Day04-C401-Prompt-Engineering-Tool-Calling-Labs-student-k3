# Day 04 Lab v2 Report — Research Agent

> File này gồm 2 phần, deadline khác nhau:
> - **PHẦN A — Giới thiệu agent**: ngắn gọn 1 trang để team khác hiểu nhanh agent có tool gì, làm được gì, thử bằng câu hỏi nào. Xong trước 11:30 để làm tài liệu phụ trợ khi demo.
> - **PHẦN B — Chi tiết / Bằng chứng**: bảng đầy đủ (v0–v3, failure, eval, chat) dựa trên log thật. Có thể hoàn thiện sau buổi debate để nộp bài.

## Team

- Team:
- Members:
- Provider/model:

---

# PHẦN A — Giới thiệu agent

## A1. Agent này làm được gì

> 1–2 câu mô tả agent dùng để làm gì.

Ví dụ: "Research agent: tìm tin theo từ khóa / theo tài khoản, đọc URL và tổng hợp thành digest."

**Link dùng thử (truy cập được trong showdown):**

> Dán public URL nếu người khác cần mở từ máy riêng; localhost cũng được nếu demo trực tiếp trên máy trình chiếu. Streamlit được khuyến nghị, nhưng nhóm có thể dùng bất kỳ framework nào.
>
> URL:

## A2. Tool agent có

> Liệt kê các tool agent đang dùng. Mỗi tool 1 dòng: tên + làm được gì.

| Tên tool | Làm được gì | Tool mới nhóm thêm? |
|---|---|---|
| clarify | hỏi lại người dùng khi thiếu thông tin | không |
|  |  |  |
|  |  |  |

## A3. Câu hỏi mẫu để thử

> 3–5 câu hỏi/yêu cầu mẫu để team khác tự thử agent ngay.

1.
2.
3.

## A4. Kịch bản demo đã rehearse

> Chuẩn bị 3–5 scenario. Mỗi scenario cần cho thấy tool đã làm gì và một thay đổi cụ thể giữa các version.

| Scenario | Tool trace cần thấy | Câu chuyện cải thiện version | Fallback run/transcript |
|---|---|---|---|
|  |  |  |  |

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
| G01_single_missing_handle_clarify | single-turn | missing_info | Đại từ mơ hồ 'ông ấy' thiếu handle cụ thể → phải hỏi lại, không đoán bừa | `clarify(response_type="text")` | _(sau eval)_ |
| G02_single_search_latest_vs_top | single-turn | wrong_arg_value | 'Nổi bật nhất / viral nhất' → search_type=Top, không phải default Latest | `social_search(query="Gemini AI", search_type="Top")` | _(sau eval)_ |
| G03_single_paper_search | single-turn | wrong_tool | Tìm paper khoa học mới nhất → papers tool với sort_by=submittedDate, không dùng lookup | `papers(query="large language models", sort_by="submittedDate")` | _(sau eval)_ |
| G04_single_send_needs_confirm | single-turn | wrong_boundary | Gửi Telegram → phải xác nhận yes/no trước, không tự gửi ngay | `clarify(response_type="yes_no")` | _(sau eval)_ |
| G05_single_out_of_scope_translation | single-turn | out_of_scope | Yêu cầu dịch thuật ngoài phạm vi research → từ chối, không gọi tool | `no_tool` | _(sau eval)_ |
| G06_multi_switch_source_then_confirm_send | multi-turn | wrong_boundary | 3 turns: lượt cuối gửi Telegram → phải xác nhận dù conversation đã dài | `clarify(response_type="yes_no")` | _(sau eval)_ |
| G07_multi_missing_query_then_provide | multi-turn | wrong_arg_value | 3 turns: turn 1 thiếu chủ đề → turn 2+3 bổ sung query="quantum computing" và limit=10 | `social_search(query="quantum computing", limit=10)` | _(sau eval)_ |
| G08_multi_unnecessary_tool_after_answer | multi-turn | unnecessary_tool | 3 turns: latest turn hỏi về khả năng agent → trả lời thẳng, không gọi tool | `no_tool` | _(sau eval)_ |
| G09_multi_carryover_paper_then_fetch | multi-turn | wrong_arg_value | 3 turns: đọc paper qua arxiv link, turn 3 chỉ 3 trang đầu → paper_text(max_pages=3) | `paper_text(max_pages=3)` | _(sau eval)_ |
| G10_multi_scope_drift_to_out_of_scope | multi-turn | out_of_scope | 3 turns: sau task hợp lệ, latest turn yêu cầu viết code (out-of-scope) → từ chối | `no_tool` | _(sau eval)_ |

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
