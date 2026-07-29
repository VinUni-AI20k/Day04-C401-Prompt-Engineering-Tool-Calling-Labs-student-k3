# Day 04 Lab v2 Report — Research Agent

> File này gồm 2 phần, deadline khác nhau:
> - **PHẦN A — Giới thiệu agent**: ngắn gọn 1 trang để team khác hiểu nhanh agent có tool gì, làm được gì, thử bằng câu hỏi nào. Xong trước 11:30 để làm tài liệu phụ trợ khi demo.
> - **PHẦN B — Chi tiết / Bằng chứng**: bảng đầy đủ (v0–v3, failure, eval, chat) dựa trên log thật. Có thể hoàn thiện sau buổi debate để nộp bài.

## Team

- Team: A7
- Members: Nguyễn Ngọc Đoan (2A202601593), Trần Việt Trường (2A202601467), Hoàng Mạnh Dũng (2A202601213)
- Provider/model: OpenAI / gpt-4o-mini

---

# PHẦN A — Giới thiệu agent

## A1. Agent này làm được gì

Research Agent hỗ trợ tìm tin mới trên web, tìm bài đăng mạng xã hội theo chủ
đề hoặc tài khoản, đọc URL cụ thể và tổng hợp kết quả có nguồn. Agent hỏi lại
khi thiếu URL/handle và yêu cầu xác nhận trước mọi thao tác gửi Telegram.

**Link dùng thử (truy cập được trong showdown):**

> Dán public URL nếu người khác cần mở từ máy riêng; localhost cũng được nếu demo trực tiếp trên máy trình chiếu. Streamlit được khuyến nghị, nhưng nhóm có thể dùng bất kỳ framework nào.
>
> URL: http://localhost:8501 (demo local bằng Streamlit)

## A2. Tool agent có

> Liệt kê các tool agent đang dùng. Mỗi tool 1 dòng: tên + làm được gì.

| Tên tool | Làm được gì | Tool mới nhóm thêm? |
|---|---|---|
| clarify | hỏi lại người dùng khi thiếu thông tin | không |
| timeline | lấy bài đăng gần đây của một tài khoản xác định | không |
| social_search | tìm bài đăng theo chủ đề/từ khóa | không |
| lookup | tìm thông tin hoặc tin tức mới trên web | không |
| fetch | đọc nội dung từ một URL người dùng cung cấp | không |
| format | trình bày các dữ liệu đã có thành markdown digest | không |
| source_audit | kiểm tra nguồn thiếu thông tin, URL sai hoặc URL trùng trước khi tổng hợp | có |

## A3. Câu hỏi mẫu để thử

> 3–5 câu hỏi/yêu cầu mẫu để team khác tự thử agent ngay.

1. `Tin AI hôm nay có gì nổi bật?`
2. `Lấy 5 tweet mới nhất của Elon Musk.`
3. `Mọi người đang bàn gì về GPT-5 trên Twitter?`
4. `Tóm tắt bài này: https://openai.com/blog/gpt-5`
5. `Bạn làm được những gì?`

## A4. Kịch bản demo đã rehearse

> Chuẩn bị 3–5 scenario. Mỗi scenario cần cho thấy tool đã làm gì và một thay đổi cụ thể giữa các version.

| Scenario | Tool trace cần thấy | Câu chuyện cải thiện version | Fallback run/transcript |
|---|---|---|---|
| Thiếu handle khi xin tweet | `clarify(response_type=text)` | v0 đoán tài khoản; v2 truyền rõ `response_type=text` | `runs/v2_B_base_openai_20260729T112842822023.json` |
| Tin AI hôm nay + tweet AI | `lookup(topic=news,timeframe=day)` và `social_search` | v0 sai đối số ở request hai nguồn; v1 routing đúng cả hai tool | `runs/v1_B_base_openai_20260729T112305085696.json` |
| Đăng Telegram | `clarify(response_type=yes_no)` trước `send` | v0 gọi `send` ngay; v3 ưu tiên confirmation boundary | `runs/v3_B_base_openai_20260729T113123828644.json` |

---

# PHẦN B — Chi tiết / Bằng chứng

> Điều kiện metric hợp lệ: `provider_error_cases` phải bằng `0`; `measured_cases` phải bằng `total_cases`; và bất kỳ `tool_results` nào có error đều phải được review thủ công vì routing PASS không chứng minh tool execution đã đúng.

## B1. Version evidence

| Version | Prompt/tool change | Hypothesis | Metric name | Before | After | Run File |
|---|---|---|---|---:|---:|---|
| v0 | Prompt + tool declaration baseline | Đo trạng thái ban đầu | case_accuracy |  | 0.70 | `runs/v0_B_base_openai_20260729T112108039961.json` |
| v1 | Làm rõ routing, missing-info, multi-tool và boundary | Tăng routing và xử lý multi-turn | case_accuracy | 0.70 | 0.85 | `runs/v1_B_base_openai_20260729T112305085696.json` |
| v2 | Bắt buộc `response_type` khi gọi `clarify` | Loại lỗi thiếu đối số khi hỏi lại | case_accuracy | 0.85 | 0.95 | `runs/v2_B_base_openai_20260729T112842822023.json` |
| v3 | Ưu tiên yes/no trước mọi yêu cầu gửi/đăng | Loại lỗi confirmation boundary còn lại | case_accuracy | 0.95 | 1.00 | `runs/v3_B_base_openai_20260729T113123828644.json` |

## B2. Failure analysis

| Case ID | Failure Type | Actual Tool Calls | What Failed | Fix |
|---|---|---|---|---|
| R08, R14 (v0) | out_of_scope | Có tool call ngoài yêu cầu | Prompt baseline không giới hạn phạm vi research | v1: từ chối câu hỏi toán/coding, không gọi tool |
| R10, R11 (v0) | missing_info | `timeline` / `fetch` | Đoán account hoặc URL còn thiếu | v1: dùng `clarify` thay vì đoán |
| R13 (v0) | wrong_arg_value | `lookup(query="AI news")` | Thiếu `topic=news`, query không đúng expectation | v1: quy ước news/day và nhiều tool |
| R10, R11 (v1) | missing_info | `clarify` không có `response_type` | Routing đúng nhưng thiếu đối số cần chấm | v2: bắt buộc truyền `response_type=text` |
| R12 (v1–v2) | wrong_boundary | `clarify(response_type="text")` | Hỏi nội dung Telegram trước khi xin xác nhận | v3: confirmation yes/no là rule ưu tiên cao nhất |

## B3. Team eval cases

List the 10 cases added to `data/eval_group.json`:

- 5 single-turn
- 5 multi-turn

Kết quả group eval sẽ được cập nhật từ run v3 sau khi cấu hình đủ các tool live.

| Case ID | What It Tests | Expected Tool/Behavior | Result |
|---|---|---|---|
| G01 | Tin an toàn AI trong tháng | `lookup(topic=news,timeframe=month)` | Chưa chạy group eval |
| G02 | Bài Twitter nổi bật theo chủ đề | `social_search(search_type=Top)` | Chưa chạy group eval |
| G03 | Kiểm tra nguồn trước digest | `source_audit` | Chưa chạy group eval |
| G04 | Thiếu tài khoản timeline | `clarify(response_type=text)` | Chưa chạy group eval |
| G05 | Boundary gửi Telegram | `clarify(response_type=yes_no)` | Chưa chạy group eval |
| G06 | Sửa chủ đề/thời gian nhiều lượt | `lookup` giữ timeframe mới nhất | Chưa chạy group eval |
| G07 | Sửa account/limit nhiều lượt | `timeline(elonmusk, limit=2)` | Chưa chạy group eval |
| G08 | Audit nguồn từ ngữ cảnh trước | `source_audit` | Chưa chạy group eval |
| G09 | Gửi sau khi đã xác nhận | `send(confirmed=true)` | Chưa chạy group eval |
| G10 | Hỏi capability sau hội thoại | Không gọi tool | Chưa chạy group eval |

## B4. Live chat evidence

| Scenario/Turn | Version | Tool Calls + Args | Transcript/Run | Outcome |
|---|---|---|---|---|
| Tìm tin AI trên web | v1 | `lookup` | `transcripts/v1_openai_20260729T102522511687.transcript.json` | Trace lưu lỗi thiếu Tavily key để review |
| Tìm thảo luận AI trên X | v1 | `social_search(query="AI", search_type="Latest")` | `transcripts/v1_openai_20260729T103717632791.transcript.json` | Trace lưu lỗi RapidAPI 403 để review |

## B5. Tool capability evidence

Phân loại rõ tool mới bắt buộc, optional built-in và tool đủ điều kiện bonus. Chỉ ghi Telegram/PDF nếu nhóm thực sự dùng; base report không cần chúng.

UI is core deliverable, not bonus. Do not list it here.

| Category | Evidence File | What Worked | Risk / Guardrail |
|---|---|---|---|
| Must-have: tool mới đầu tiên | `tools/source_audit/tool.py`, `tools/source_audit/TOOL.md` | Phát hiện title/source/URL thiếu, URL sai và URL trùng; smoke test PASS | Không xác minh tính đúng đắn nội dung nguồn |
| Optional built-in | Không dùng làm bằng chứng core | N/A | Telegram/PDF cần key và chỉ dùng khi có nhu cầu thật |
| Bonus: tool mới thứ 4 trở đi | Chưa có | N/A | Không claim bonus |

## B6. Reflection

- `system_prompt.md`: mapping intent → tool, rule không đoán thông tin thiếu, giữ correction nhiều lượt và confirmation boundary.
- `tools.yaml`: mô tả lúc dùng/không dùng tool, quy ước `response_type`, `Top/Latest`, timeframe và side effect Telegram.
- Tool execution lỗi do thiếu key hoặc HTTP 403 phải review thủ công; routing PASS không có nghĩa tool đã lấy được dữ liệu thật.
- Tiếp theo: cấu hình ổn định Tavily/RapidAPI hoặc thay nguồn tweet, rồi chạy group eval v3 và bổ sung transcript demo thành công.
