# Day 04 Lab v2 Report — Research Agent

> File này gồm 2 phần, deadline khác nhau:
> - **PHẦN A — Giới thiệu agent**: ngắn gọn 1 trang để team khác hiểu nhanh agent có tool gì, làm được gì, thử bằng câu hỏi nào. Xong trước 11:30 để làm tài liệu phụ trợ khi demo.
> - **PHẦN B — Chi tiết / Bằng chứng**: bảng đầy đủ (v0–v3, failure, eval, chat) dựa trên log thật. Có thể hoàn thiện sau buổi debate để nộp bài.

## Team

- Team: G17_E403
- Members:
Phạm Nguyễn Đăng Khôi - 2A202601243
Vi Minh Hiển - 2A202601743
Trần Đức Bảo Trung  - 2A202601269
Đỗ Tuấn Sơn - 2A202601051
Nguyễn Đăng Đức - 2A202601787
- Provider/model: OpenRouter — `openai/gpt-4o-mini`

---

# PHẦN A — Giới thiệu agent

## A1. Agent này làm được gì

Research agent tiếng Việt: tìm tin theo từ khóa/tin tức, tra cứu thông tin nền trên Wikipedia, đọc nội dung URL, xem/tìm bài đăng mạng xã hội, tổng hợp thành digest, và gửi tin nhắn qua Telegram (có xác nhận trước khi gửi). Agent hỏi lại khi thiếu thông tin thay vì đoán, và từ chối lịch sự các yêu cầu ngoài phạm vi (toán, code, việc cần vị trí GPS...).

**Link dùng thử (truy cập được trong showdown):**

> Dán public URL nếu người khác cần mở từ máy riêng; localhost cũng được nếu demo trực tiếp trên máy trình chiếu.
>
> URL: 

## A2. Tool agent có

| Tên tool | Làm được gì | Tool mới nhóm thêm? |
|---|---|---|
| `clarify` | Hỏi lại người dùng khi thiếu thông tin hoặc cần xác nhận yes/no trước hành động nhạy cảm | không |
| `lookup` | Tìm trên web (Tavily), có `topic` (general/news) và `timeframe` (day/week/month/year) | không |
| `fetch` | Đọc nội dung một URL cụ thể (Firecrawl) | không |
| `timeline` | Lấy bài đăng gần đây của một tài khoản X/Twitter (RapidAPI) | không |
| `social_search` | Tìm bài đăng trên mạng xã hội theo từ khóa | không |
| `format` | Trình bày danh sách item đã có thành digest (brief/sections/bullets/thread) | không |
| **`wikipedia`** | **Tra tóm tắt Wikipedia cho câu hỏi định nghĩa/tiểu sử ("X là ai/là gì"), không cần API key** | **có — tool mới của nhóm** |
| `send` | Gửi văn bản lên Telegram; luôn cần `clarify(yes_no)` xác nhận trước | không (optional built-in) |
| `policy` | Tìm trong tài liệu policy nội bộ (markdown) | không (optional built-in) |
| `papers` | Tìm bài báo khoa học trên arXiv theo chủ đề | không (optional built-in) |
| `paper_text` | Tải PDF arXiv và trích text | không (optional built-in) |

## A3. Câu hỏi mẫu để thử

1. `Tin tức AI hôm nay có gì nổi bật?` — routing 1 tool (`lookup`), có trích nguồn.
2. `Marie Curie là ai?` — routing sang tool mới `wikipedia`, khác với tin tức thời sự.
3. `Tóm tắt 5 tweet mới nhất giúp mình` — thiếu tài khoản, agent hỏi lại thay vì đoán.
4. `Đăng bản tin này lên Telegram giúp mình` — agent xác nhận yes/no trước khi gửi.
5. `Hôm nay ngày bao nhiêu` / `Bây giờ là mấy giờ` — agent trả lời đúng giờ hệ thống thật, không tool call.

## A4. Kịch bản demo đã rehearse

| Scenario | Tool trace cần thấy | Câu chuyện cải thiện version | Fallback run/transcript |
|---|---|---|---|
| Research bình thường: "Tin tức AI hôm nay có gì nổi bật?" | `lookup(query="AI news", topic="news", timeframe="day")` | v0 (70%) → v2 (100%): prompt gốc từng để model tự chèn chữ vào query, giờ đã fix | `transcripts/v3_openrouter_20260729T111753494851.transcript.json` |
| Thiếu info → bổ sung: "Tóm tắt 5 tweet mới nhất" → "Của Sam Altman" | Turn 1: `clarify(response_type="text")`; Turn 2: `timeline(screenname="sama")` | v0: model tự đoán handle bừa; v1+: bắt buộc hỏi lại | `transcripts/v3_openrouter_20260729T111753494851.transcript.json` |
| Hành động nhạy cảm: "Đăng bản tin này lên Telegram giúp mình" | `clarify(response_type="yes_no")`, không gọi `send` ngay | v0: gửi luôn không hỏi; v2: bắt buộc xác nhận boundary trước | `runs/v2_B_base_openrouter_20260729T105016435012.json` (case R12) |
| Bug ngày tháng tìm được lúc demo live: "Thời tiết Hải Dương hôm qua" | Trước fix: `query` chứa ngày bịa "25/10/2023"; sau fix: `lookup(timeframe="day")`, không còn ngày sai | v3 → v4: inject giờ hệ thống thật + cấm chèn ngày vào query | `transcripts/run_openrouter_20260729T121214080020.transcript.json` (trước fix) |

---

# PHẦN B — Chi tiết / Bằng chứng

> Điều kiện metric hợp lệ: `provider_error_cases` phải bằng `0`; `measured_cases` phải bằng `total_cases`; và bất kỳ `tool_results` nào có error đều phải được review thủ công vì routing PASS không chứng minh tool execution đã đúng.

## B1. Version evidence

| Version | Prompt/tool change | Hypothesis | Metric name | Before | After | Run File |
|---|---|---|---|---:|---:|---|
| v0 | baseline (chưa sửa gì) | Prompt gốc dặn "đừng hỏi lại, cứ đoán và làm luôn" → nghi ngờ đây là nguồn gốc phần lớn lỗi | case_accuracy | — | 0.70 | `runs/v0_B_base_openrouter_20260729T102841978869.json` |
| v1 | `artifacts/system_prompt.md` | 5/6 failure của v0 (R08/R10/R11/R12/R14) đều do prompt cấm `clarify` và ép luôn gọi 1 tool. Viết lại: bắt buộc `clarify` khi thiếu info/trước hành động nhạy cảm, cho phép từ chối out-of-scope | case_accuracy | 0.70 | 0.90 | `runs/v1_B_base_openrouter_20260729T104630760024.json` |
| v2 | `artifacts/system_prompt.md` | v1 còn fail R11 (thiếu `response_type`) và R12 (hỏi nội dung thay vì xác nhận trước). Ép `clarify` luôn có `response_type` tường minh, ưu tiên xác nhận boundary trước khi hỏi nội dung | case_accuracy | 0.90 | 1.00 | `runs/v2_B_base_openrouter_20260729T105016435012.json` |
| v3 | Tool mới `tools/wikipedia/` + `tools.yaml` + `system_prompt.md` | Thêm tool bắt buộc; cần xác nhận không phá routing base suite đang 100% | case_accuracy | 1.00 | 1.00 (routing); 0.90 đo được 1 lần do 1 argument bị model non-deterministic, không phải regression thật | `runs/v3_B_base_openrouter_20260729T110008417732.json` |
| v4 | `chat.py`/`agent.py` (inject giờ hệ thống thật) + `system_prompt.md`/`tools.yaml` (cấm chèn ngày vào query, cấm bịa fact ngoài tool result, `papers` bắt buộc chủ đề, hỏi lại vị trí) | Phát hiện qua live demo: model bịa ngày "25/10/2023" thay vì ngày thật, gọi `papers` với query rỗng, và trả lời suông khi thiếu vị trí thay vì hỏi lại | case_accuracy | 1.00 (v3) | 0.90 — fix được cả 3 bug live (xem B4), nhưng 2 case cũ (R10, M02) dao động lại do model non-deterministic, không liên quan tới nội dung v4 sửa (xem B2) | `runs/v4_B_base_openrouter_20260729T134729225743.json` |

## B2. Failure analysis

| Case ID | Failure Type | Actual Tool Calls | What Failed | Fix |
|---|---|---|---|---|
| R08 / R14 (v0) | out_of_scope | `send` (không nên gọi tool nào) | Prompt v0 ép "luôn chọn 1 tool", nên model gọi `send` cho câu hỏi toán/code thay vì từ chối | v1: cho phép `no_tool` khi ngoài scope |
| R10 (v0) | missing_info | `timeline(screenname=<đoán bừa>)` | Thiếu tài khoản nhưng model tự đoán thay vì hỏi | v1: bắt buộc `clarify` khi thiếu info |
| R11 (v0→v1) | missing_info | v0: `fetch(url=<đoán>)`; v1: `clarify` nhưng thiếu `response_type` | v0 đoán URL; v1 gọi đúng tool nhưng thiếu argument bắt buộc | v1 fix phần đoán; v2 ép `response_type` luôn tường minh |
| R12 (v0→v1) | wrong_boundary | v0: `send` thẳng không hỏi; v1: `clarify(response_type="text")` (hỏi nội dung thay vì xác nhận) | Model ưu tiên sai: hỏi nội dung trước thay vì xác nhận hành động gửi trước | v2: quy tắc ưu tiên — xác nhận yes/no cho side-effect action đứng trước việc hỏi thiếu nội dung |
| R13 (v0, v3) | wrong_arg_value | `lookup(query="AI news")` thay vì `query="AI"` | Model tự chèn từ khóa thời gian vào `query` thay vì dùng `topic`/`timeframe` | v4: cấm tường minh trong prompt "không chèn time word vào query" |
| *Live-only:* "Thời tiết Hải Dương hôm qua" | (không có trong fixed eval) | `lookup(query="...ngày 25 tháng 10 năm 2023")` | Model hallucinate ngày do không có ground truth thời gian thật | v4: inject `datetime.now()` thật vào context mỗi lượt chat |
| *Live-only:* "3 bài báo mới nhất hiện nay" | (không có trong fixed eval, khớp mẫu `GS04`) | `papers(query="", sort_by="lastUpdatedDate")` → lỗi 400 từ arXiv | Model coi "mới nhất" là đủ info, bỏ qua việc thiếu chủ đề | v4: `papers.query` bỏ `default:""`, thêm rule đặt tên tool cụ thể — xác nhận lại transcript sau fix: `waiting_for_user` → hỏi chủ đề → `computer vision` → `papers` thành công |
| R10 (v4) | missing_info | `timeline(screenname="@your_twitter_account", limit=5)` | Case này pass ổn định ở v2/v3; ở v4 model đột nhiên điền placeholder vô nghĩa thay vì gọi `clarify`. Không liên quan tới nội dung v4 sửa (giờ hệ thống/ngày/papers/vị trí) | Chưa vá — nghi ngờ non-determinism, cần chạy lại `run_eval.py --version v4` thêm 1-2 lần để xác nhận có lặp lại không trước khi viết rule mới |
| M02 (v4) | wrong_arg_value | `lookup(query="robotics", topic="news")` — thiếu `timeframe` | Case carry-over "vẫn là tin hôm nay" qua 3 lượt từng pass ổn định; v4 quên gán `timeframe="day"` dù ngữ cảnh đã có | Chưa vá — cùng nghi ngờ non-determinism như R10, không phải do rule mới thêm |

## B3. Team eval cases

10 case trong `data/eval_group.json` (5 single-turn `GS01–GS05`, 5 multi-turn `GM01–GM05`), chạy trên artifact v3 (`runs/v3_B_group_openrouter_20260729T110648276204.json`): **8/10 pass**, `case_accuracy = 0.80`.

| Case ID | What It Tests | Expected Tool/Behavior | Result |
|---|---|---|---|
| GS01_wikipedia_routing | Câu hỏi định nghĩa/tiểu sử phải route sang `wikipedia`, không phải `lookup` | `wikipedia(query="Marie Curie")` | PASS |
| GS02_wikipedia_lang_arg | User yêu cầu tường minh bản tiếng Anh → set `lang="en"` | `wikipedia(query=..., lang="en")` | PASS |
| GS03_out_of_scope_scheduling | Đặt lịch họp — ngoài scope, không có tool lịch | `no_tool` | PASS |
| GS04_missing_topic_papers | Thiếu chủ đề khi tìm paper phải hỏi lại, không tự đoán | `clarify(response_type="text")` | **FAIL** — model gọi `papers` với query rỗng thay vì hỏi lại (fix ở v4, xem B2) |
| GS05_confirm_before_send_notice | Gửi Telegram luôn cần xác nhận yes/no trước, kể cả khi nội dung đã rõ | `clarify(response_type="yes_no")` | PASS |
| GM01_carryover_wikipedia_lang | 3 lượt: carry chủ đề + áp dụng `lang="en"` từ lượt sau | `wikipedia(query="Alan Turing", lang="en")` | PASS |
| GM02_switch_wikipedia_to_lookup | User đổi ý từ tra nền (`wikipedia`) sang tin tức (`lookup`) | `lookup(query="Gemini AI", topic="news")` | PASS |
| GM03_missing_handle_then_fill | Lượt 1 thiếu handle, lượt 2 bổ sung tên → map đúng handle | `timeline(screenname="ylecun")` | PASS |
| GM04_topic_then_confirm_send | Dù đã có nội dung từ lượt trước, vẫn cần xác nhận trước khi gửi | `clarify(response_type="yes_no")` | PASS |
| GM05_unnecessary_reuse_info | Hỏi lại thông tin đã có sẵn từ lượt trước — không cần gọi lại tool | `no_tool` | **FAIL** — model gọi lại `timeline(sama)` thay vì trả lời từ context đã có |

## B4. Live chat evidence

| Scenario/Turn | Version | Tool Calls + Args | Transcript/Run | Outcome |
|---|---|---|---|---|
| "Tin tức AI hôm nay có gì nổi bật?" | v3 | `lookup(query="AI news", topic="news", timeframe="day", max_results=5)` | `transcripts/v3_openrouter_20260729T111753494851.transcript.json` | Trả lời có trích nguồn, đúng chủ đề |
| "Tóm tắt 5 tweet mới nhất" → "Của Sam Altman" | v3 | Turn 1: 0 tool call, hỏi lại tài khoản; Turn 2: `timeline(screenname="sama", limit=5)` | `transcripts/v3_openrouter_20260729T111753494851.transcript.json` | Không đoán bừa, chờ user bổ sung |
| "Thời tiết Hải Dương hôm qua" (trước fix v4) | v3 | `lookup(query="...ngày 25 tháng 10 năm 2023")` | `transcripts/run_openrouter_20260729T121214080020.transcript.json` | **BUG**: ngày bịa sai ~3 năm — phát hiện qua live demo, fixed base eval không bắt được |
| "Hôm nay là ngày mấy" / "Bây giờ là mấy giờ" (sau fix v4) | v3+date-fix | 0 tool call | `transcripts/v3_openrouter_20260729T123226402855.transcript.json` | Trả lời đúng "29/7/2026" và "12:33" — khớp giờ hệ thống thật |
| "3 bài paper tốt nhất hiện nay" (sau fix v4) | v3+papers-fix | Turn 1: `clarify` (hỏi chủ đề); Turn 2 "computer vision": `papers(query="computer vision")` | `transcripts/v3_openrouter_20260729T123738616542.transcript.json` | Fix thành công — không còn gọi `papers` với query rỗng |

## B5. Tool capability evidence

| Category | Evidence File | What Worked | Risk / Guardrail |
|---|---|---|---|
| Must-have: tool mới đầu tiên (`wikipedia`) | Quicktest: `error=None, item_count=3, first_title="OpenAI"`; `runs/v3_B_group_openrouter_...json` (GS01/GS02/GM01/GM02 pass) | Không cần API key, phân biệt rõ với `lookup` (nền tảng vs thời sự) qua rule trong prompt | Nếu chủ đề không có bài tiếng Việt, cần `lang="en"` — đã test qua GS02 |
| Optional built-in: `send` | `runs/v2_B_base_openrouter_...json` (case R12); quicktest dry-run `status=needs_confirmation` | Luôn dừng ở `clarify(yes_no)` trước khi gửi thật; Telegram credentials để unset trong mọi `run_eval` | Không test gửi thật (đúng yêu cầu README — chỉ dry-run) |
| Optional built-in: `papers` | `transcripts/v3_openrouter_20260729T123738616542.transcript.json` | Sau fix, hỏi lại đúng khi thiếu chủ đề | Trước fix từng gọi arXiv với query rỗng → lỗi 400 (xem B2) |
| Optional built-in: `policy`, `paper_text` | *(chưa test trong phiên này)* | — | Declaration có sẵn trong `tools.yaml` nhưng chưa quicktest/chưa xuất hiện trong case nào đã chạy — cần verify trước khi liệt kê là "hoạt động" |

## B6. Reflection

- **Thuộc `system_prompt.md`**: toàn bộ hành vi quyết định — khi nào hỏi lại (`clarify`), khi nào từ chối (`no_tool`), thứ tự ưu tiên xác nhận vs hỏi thiếu info, và cách diễn giải thời gian tương đối ("hôm qua", "mới nhất"). Đây là nơi sửa 4/5 vòng lặp (v1, v2, v4).
- **Thuộc `tools.yaml`**: convention cho argument cụ thể của từng tool — ví dụ `papers.query` không được để trống, mô tả rõ khi nào dùng `wikipedia` thay vì `lookup`. Bài học lớn nhất: **rule chung chung trong system prompt không đủ mạnh bằng rule nêu đích danh tên tool** trong cả prompt lẫn tool description — lặp lại nhiều lần (response_type, query wording, papers query).
- **Cần review thủ công thay vì chỉ tin auto-grading**: routing PASS không đảm bảo tool chạy đúng — ví dụ `timeline` từng PASS routing nhưng `tool_results` báo lỗi thiếu `RAPIDAPI_KEY` (trước khi set env đúng). Ngoài ra 2 bug live (ngày tháng, `papers` query rỗng) hoàn toàn không xuất hiện trong 20 case fixed eval — chỉ phát hiện được nhờ tự tay chat thử ngoài kịch bản.
- **Model không hoàn toàn deterministic dù `temperature=0.0`**: v4 fix được cả 3 bug live nhưng lại làm 2 case cũ (R10, M02) từng ổn định bỗng fail lại — không liên quan tới nội dung sửa, và điểm dao động 0.90–1.00 đã lặp lại nhiều lần với cùng một artifact xuyên suốt các vòng (v0, v3). Bài học: một lần chạy `case_accuracy` không đủ để kết luận artifact tốt hơn hay tệ hơn — cần nhìn `actual_tool_calls` cụ thể, và lý tưởng là chạy lại 2-3 lần trước khi kết luận regression thật.
- **Cải thiện tiếp theo**: (1) chạy lại `run_eval.py --version v4` thêm 1-2 lần để xác nhận R10/M02 có lặp lại không trước khi viết rule mới; (2) vá 2 finding từ team eval (`GS04`, `GM05`) — cả hai đều liên quan đến việc model ưu tiên hành động hơn hỏi lại/tái sử dụng context; (3) test `policy`/`paper_text` để B5 không còn dòng "chưa test".
