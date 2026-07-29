# Day 04 Lab v2 Report — Research Agent

> File này gồm 2 phần, deadline khác nhau:
>
> - **PHẦN A — Giới thiệu agent**: ngắn gọn 1 trang để team khác hiểu nhanh agent có tool gì, làm được gì, thử bằng câu hỏi nào. Xong trước 11:30 để làm tài liệu phụ trợ khi demo.
> - **PHẦN B — Chi tiết / Bằng chứng**: bảng đầy đủ (v0–v3, failure, eval, chat) dựa trên log thật. Có thể hoàn thiện sau buổi debate để nộp bài.

## Team

- Team:
- Members:
- Provider/model:

---

# PHẦN A — Giới thiệu agent

## A1. Agent này làm được gì

> Research paper: tìm, lọc và tổng hợp thông tin của bài báo

Ví dụ: "Research agent: tìm tin theo từ khóa / theo tài khoản, đọc URL và tổng hợp thành digest."

**Link dùng thử (truy cập được trong showdown):**

> Dán public URL nếu người khác cần mở từ máy riêng; localhost cũng được nếu demo trực tiếp trên máy trình chiếu. Streamlit được khuyến nghị, nhưng nhóm có thể dùng bất kỳ framework nào.
>
> URL:

## A2. Tool agent có

> Liệt kê các tool agent đang dùng. Mỗi tool 1 dòng: tên + làm được gì.

| Tên tool          | Làm được gì                                                                                                                                                                                                                                                                                                                                                                    | Tool mới nhóm thêm? |
| ------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------- |
| clarify            | hỏi lại người dùng khi thiếu thông tin                                                                                                                                                                                                                                                                                                                                       | không                 |
| timeline           | lấy các bài đăng gần đây                                                                                                                                                                                                                                                                                                                                                    | không                 |
| social_search      | tìm trên mạng xã hội                                                                                                                                                                                                                                                                                                                                                           | không                 |
| lookup             | tra cứu thông tin trên Internet                                                                                                                                                                                                                                                                                                                                                  | không                 |
| fetch              | lấy nội dung từ 1 địa chỉ                                                                                                                                                                                                                                                                                                                                                     | không                 |
| format             | trình bày dữ liệu đã có thành văn bản                                                                                                                                                                                                                                                                                                                                     | không                 |
| send               | gửi 1 đoạn văn bản đi                                                                                                                                                                                                                                                                                                                                                         | không                 |
| policy             | tìm trong tài liệu nội bộ                                                                                                                                                                                                                                                                                                                                                      | không                 |
| papers             | tìm bài báo khoa học                                                                                                                                                                                                                                                                                                                                                            | không                 |
| paper_text         | lấy nội dung text của 1 bài báo                                                                                                                                                                                                                                                                                                                                                | không                 |
| get_paper_detalils | Lấy metadata và abstract chuẩn hóa của đúng một paper arXiv khi đã có arXiv ID hoặc URL. Chỉ dùng để tra một paper xác định; không dùng để tìm paper theo chủ đề, không tải PDF và không khẳng định paper đã peer-reviewed.                                                                                                                    | có                    |
| filter_papers      | Lọc danh sách paper đã theo keyword, tác giả, arXiv category và khoảng năm. Dùng sau khi đã tìm/lấy dữ liệu paper; không tìm API, không xếp hạng và giữ nguyên thứ tự input. Tất cả include_keywords phải xuất hiện trong title hoặc abstract; include_authors chỉ cần khớp một tác giả; một exclude keyword/tác giả khớp là loại paper | có                    |
| rank_papers        | Xếp thứ tự danh sách paper đã có để chọn paper nên đọc trước. Dùng sau khi đã tìm/lọc paper; không tìm API và không đánh giá chất lượng, impact hay peer-review. relevance chấm match query với title/abstract; recency so năm xuất bản tương đối trong danh sách; balanced = 70% relevance + 30% recency.                                  | có                    |
| summarize_paper    | Tóm tắt một paper theo cấu trúc problem, method, results, limitations từ abstract hoặc text đã được cung cấp. Nếu hỏi chi tiết paper, hãy gọi paper_text trước rồi truyền text vào content. Tool chỉ trích xuất evidence có trong input; không tự xác minh claim, không tự đánh giá chất lượng hay peer-review                                | có                    |
| citation_analysis  | Phân tích cấu trúc citation/reference trong text đã có. Nhận diện citation dạng số như [1, 3] và author-year như (Smith et al., 2024), tìm References/Bibliography, đối chiếu citation số với reference có nhãn, và trích DOI/arXiv ID/URL. Không tìm Internet và không xác minh nguồn có tồn tại, đúng format hoặc hỗ trợ claim              | có                    |

A3. Câu hỏi mẫu để thử

> 3–5 câu hỏi/yêu cầu mẫu để team khác tự thử agent ngay.

## A4. Kịch bản demo đã rehearse

> Chuẩn bị 3–5 scenario. Mỗi scenario cần cho thấy tool đã làm gì và một thay đổi cụ thể giữa các version.

| Scenario | Tool trace cần thấy | Câu chuyện cải thiện version | Fallback run/transcript |
| -------- | --------------------- | -------------------------------- | ----------------------- |
|          |                       |                                  |                         |

---

# PHẦN B — Chi tiết / Bằng chứng

> Điều kiện metric hợp lệ: `provider_error_cases` phải bằng `0`; `measured_cases` phải bằng `total_cases`; và bất kỳ `tool_results` nào có error đều phải được review thủ công vì routing PASS không chứng minh tool execution đã đúng.

## B1. Version evidence

Fill from `artifacts/version_log.csv` and `runs/*.json`.

| Version | Prompt/tool change | Hypothesis | Metric name | Before | After | Run File |
| ------- | ------------------ | ---------- | ----------- | -----: | ----: | -------- |
| v0      | baseline           |            |             |        |       |          |
| v1      |                    |            |             |        |       |          |
| v2      |                    |            |             |        |       |          |
| v3      |                    |            |             |        |       |          |

## B2. Failure analysis

Use actual failures from `results[*].result.failures`.

| Case ID | Failure Type | Actual Tool Calls | What Failed | Fix |
| ------- | ------------ | ----------------- | ----------- | --- |
|         |              |                   |             |     |

## B3. Team eval cases

List the 10 cases added to `data/eval_group.json`:

- 5 single-turn
- 5 multi-turn

This section is for the mandatory team-authored eval set. Optional built-ins do
not belong here.

File template để trống có chủ đích; nhóm phải tự thiết kế đủ 10 case.

| Case ID | What It Tests | Expected Tool/Behavior | Result |
| ------- | ------------- | ---------------------- | ------ |
|         |               |                        |        |

## B4. Live chat evidence

Use `transcripts/*.transcript.json`.

| Scenario/Turn | Version | Tool Calls + Args | Transcript/Run | Outcome |
| ------------- | ------- | ----------------- | -------------- | ------- |
|               |         |                   |                |         |

## B5. Tool capability evidence

Phân loại rõ tool mới bắt buộc, optional built-in và tool đủ điều kiện bonus. Chỉ ghi Telegram/PDF nếu nhóm thực sự dùng; base report không cần chúng.

UI is core deliverable, not bonus. Do not list it here.

| Category                         | Evidence File | What Worked | Risk / Guardrail |
| -------------------------------- | ------------- | ----------- | ---------------- |
| Must-have: tool mới đầu tiên |               |             |                  |
| Optional built-in                |               |             |                  |
| Bonus: tool mới thứ 4 trở đi |               |             |                  |

## B6. Reflection

- Which fixes belonged in `system_prompt.md`?
- Which fixes belonged in `tools.yaml`?
- Which failure needed manual review instead of automatic grading?
- What would you improve next?
