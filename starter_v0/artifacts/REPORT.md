# Day 04 Lab v2 Report — Research Paper Scout

## Team

- Team: chưa cung cấp tên nhóm
- Member:
  Ngô Thị Hằng - 2A202601365 - Thành viên
  Nguyễn Huy Hoàng - 2A202601113 - Thành viên
  Quách Xuân Trường - 2A202601371 - Nhóm trưởng
  Nguyễn Thị Hoàng Yến -2A202601959 - Thành viên
- Provider/model dùng cho evidence chính: OpenAI / `gpt-4o-mini`



---

# PHẦN A — Giới thiệu agent

## A1. Agent này làm được gì?

Research Paper Scout hỗ trợ quy trình tìm hiểu paper từ đầu đến cuối: tìm paper arXiv theo chủ đề, lấy metadata/abstract của một paper xác định, tải nội dung, lọc và xếp hạng danh sách, tóm tắt theo cấu trúc, phân tích citation, rồi trình bày kết quả. Agent cũng phân biệt đúng các nguồn web/X, hỏi lại khi thiếu dữ kiện

UI Streamlit hiển thị request, final response, từng round/tool call, arguments, tool result, trạng thái, transcript và artifact version. Chạy local bằng:

```bash
streamlit run app.py
```

- URL local: `http://localhost:8501`
- Public URL: chưa có bằng chứng URL deploy/tunnel trong repository; cần tạo lại nếu demo từ máy khác.

## A2. Tool agent có

| Tool                  | Chức năng                                                            | Phân loại      |
| --------------------- | ---------------------------------------------------------------------- | ---------------- |
| `clarify`           | Hỏi bổ sung dữ kiện hoặc xin xác nhận hành động nhạy cảm   | có sẵn         |
| `timeline`          | Lấy bài đăng mới nhất của một tài khoản X cụ thể           | có sẵn         |
| `social_search`     | Tìm bài đăng X theo chủ đề/keyword                              | có sẵn         |
| `lookup`            | Tìm thông tin công khai trên web                                   | có sẵn         |
| `fetch`             | Đọc nội dung từ URL cụ thể                                       | có sẵn         |
| `format`            | Định dạng các item đã có thành markdown digest                 | có sẵn         |
| `send`              | Gửi nội dung lên Telegram sau khi được xác nhận                | có sẵn         |
| `policy`            | Tra cứu policy nội bộ                                               | có sẵn         |
| `papers`            | Tìm paper trên arXiv theo chủ đề                                  | có sẵn         |
| `paper_text`        | Tải và trích text paper arXiv                                       | có sẵn         |
| `get_paper_details` | Lấy metadata và abstract của đúng một arXiv ID/URL               | Tool nhóm thêm |
| `filter_papers`     | Lọc danh sách paper đã có theo keyword, tác giả, category, năm | Tool nhóm thêm |
| `rank_papers`       | Xếp hạng danh sách theo relevance, recency hoặc balanced           | Tool nhóm thêm |
| `summarize_paper`   | Tóm tắt problem, method, results, limitations từ input có sẵn     | Tool nhóm thêm |
| `citation_analysis` | Phân tích citation số/author-year và reference trong text          | Tool nhóm thêm |

Nhóm có 5 tool tự viết; vượt ngưỡng “hơn 3 tool mới” để đủ điều kiện xét bonus (UI là deliverable bắt buộc, không tính bonus).

## A3. Câu hỏi mẫu để thử

1. “Tìm cho mình 8 paper arXiv mới về retrieval augmented generation.”
2. “Lấy metadata và abstract của paper arXiv `1706.03762`.”
3. “Trong danh sách này, chỉ giữ paper thuộc `cs.CV`, rồi xếp top 3 ưu tiên paper mới nhất.”
4. “Tóm tắt abstract sau thành problem, method, results và limitations, tối đa 3 ý.”

## A4. Kịch bản demo đã rehearse

| Scenario                                                       | Tool trace cần thấy                                                    | Câu chuyện cải thiện                                                                                | Evidence dự phòng                                                                                        |
| -------------------------------------------------------------- | ------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------- |
| Tìm 2 paper RAG, xem paper                                    | `papers` → `get_paper_details` → `clarify(response_type=yes_no)` | v0 sai kiểu câu hỏi xác nhận; v2 sửa schema và ví dụ boundary; v3 giữ đúng boundary         | `transcripts/v3_openai_20260729T121349353216.transcript.json`                                            |
| Yêu cầu tóm tắt khi chưa có paper, sau đó cung cấp ID | hỏi lại ở turn 1;`get_paper_details(paper_id=1706.03762)` ở turn 2 | Prompt/tool declaration giúp không đoán paper và không tải PDF thừa                             | `transcripts/v3_openai_20260729T121555636669.transcript.json`                                            |
| Tìm và phân tích paper temporal relation extraction        | `papers` → `get_paper_details` → `paper_text`                    | Multi-turn giữ đúng ngữ cảnh paper được chọn và chỉ tải full text khi cần phân tích sâu | `transcripts/v3_openai_20260729T122035506136.transcript.json`                                            |
| Chuyển từ tìm social sang chỉ lấy web news                | chỉ`lookup`, không gọi thêm `social_search`                      | v2 còn extra call ở M06; v3 thêm source-switch rule và đạt PASS                                   | `runs/v2_B_base_openai_20260729T120453203201.json`, `runs/v3_B_base_openai_20260729T120946665366.json` |

---

# PHẦN B — Chi tiết và bằng chứng

## B1. Version evidence

Các metric dưới đây lấy đúng theo `artifacts/version_log.csv`. Mỗi run được chọn đều có `provider_error_cases=0` và `measured_cases=total_cases=20`.

| Version | Prompt/tool change                                                            | Hypothesis                                                 | Case accuracy | Routing | Argument | Multi-turn | Run file                                             |
| ------- | ----------------------------------------------------------------------------- | ---------------------------------------------------------- | ------------: | ------: | -------: | ---------: | ---------------------------------------------------- |
| v0      | Baseline Research Paper Scout                                                 | Đo hành vi routing/argument ban đầu                    |           95% |    100% |      95% |       100% | `runs/v0_B_base_openai_20260729T113136652982.json` |
| v1      | Prompt: ưu tiên xác nhận action trước việc hỏi thiếu text            | Action boundary rõ sẽ sửa R12                           |           90% |    100% |      90% |       100% | `runs/v1_B_base_openai_20260729T120122984755.json` |
| v2      | Prompt + tools: bắt buộc`clarify.response_type`, thêm ví dụ xác nhận | Schema và ví dụ rõ sẽ sửa R11/R12                    |           95% |     95% |      95% |     83.33% | `runs/v2_B_base_openai_20260729T120453203201.json` |
| v3      | Prompt: nguồn bị loại phải được bỏ khỏi tool plan                    | Source-switch rule sẽ ngăn extra`social_search` ở M06 |          100% |    100% |     100% |       100% | `runs/v3_B_base_openai_20260729T120946665366.json` |

Kết quả cuối so với baseline: case accuracy tăng 5 điểm phần trăm (95% → 100%); argument accuracy tăng 5 điểm; routing và multi-turn đạt 100%. v1 làm metric giảm, nhưng failure tạo bằng chứng để bổ sung schema ở v2 thay vì bị che giấu.

Run `v1_B_base_openai_20260729T114615943954.json` có 20/20 provider errors và 0 measured cases do `APIConnectionError`; đây là run không hợp lệ nên không dùng để so sánh chất lượng agent.

## B2. Failure analysis

| Case / version            | Failure type        | Actual tool calls                                               | Điều bị sai                                                                                                    | Fix và kết quả                                                                                     |
| ------------------------- | ------------------- | --------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------- |
| R12 / v0                  | `wrong_arg_value` | `clarify(response_type="text")`                               | Yêu cầu đăng Telegram nhưng agent hỏi lấy nội dung trước, thay vì xác nhận yes/no action bên ngoài | v1 ưu tiên action confirmation; v2 bắt buộc`response_type` và thêm ví dụ. R12 PASS ở v2/v3 |
| R11 / v1                  | `wrong_arg_value` | `clarify(question=..., response_type bị thiếu)`             | Agent hỏi đúng dữ kiện nhưng bỏ argument bắt buộc                                                        | v2 sửa prompt và schema: luôn truyền rõ`response_type`. R11 PASS ở v2/v3                      |
| M06 / v2                  | `extra_tool_call` | `lookup(OpenAI, news, week)` + `social_search(OpenAI, Top)` | Sau khi user đổi nguồn sang web news, agent vẫn giữ social search từ lượt trước                         | v3 thêm source-switch rule: yêu cầu mới thay thế nguồn cũ. M06 PASS; v3 đạt 20/20            |
| Toàn suite / một run v1 | `provider_error`  | Không có                                                      | Kết nối provider lỗi, không đo được hành vi agent                                                        | Loại khỏi metric; chạy lại với cùng artifact và chỉ dùng run có 20/20 measured cases        |

## B3. Team eval cases

Suite `runs/v3_B_group_openai_20260729T121221319145.json` có 10/10 measured cases, 0 provider errors và đạt 100% ở case accuracy, routing, argument và multi-turn.

| Case | Loại  | Điều được kiểm tra                          | Expected                                     | Result |
| ---- | ------ | ------------------------------------------------- | -------------------------------------------- | ------ |
| G01  | Single | Academic discovery và số lượng 8              | `papers(max_results=8)`                    | PASS   |
| G02  | Single | Metadata đúng một paper, không tải full text | `get_paper_details(paper_id="1706.03762")` | PASS   |
| G03  | Single | Phân tích citation số trên text có sẵn      | `citation_analysis(mode="numeric")`        | PASS   |
| G04  | Single | Thiếu paper/ID/URL/abstract                      | `clarify(response_type="text")`            | PASS   |
| G05  | Single | Dịch thuật ngoài scope                         | Từ chối, không gọi tool                  | PASS   |
| G06  | Multi  | Lọc danh sách sẵn có theo category            | `filter_papers(categories=["cs.CV"])`      | PASS   |
| G07  | Multi  | Ưu tiên mới nhất, lấy top 3                  | `rank_papers(criteria="recency", top_k=3)` | PASS   |
| G08  | Multi  | Tóm tắt abstract sẵn có, không tải PDF      | `summarize_paper(max_sentences=3)`         | PASS   |
| G09  | Multi  | Hủy task cũ rồi hỏi cách làm                | Trả lời trực tiếp, không gọi tool      | PASS   |
| G10  | Multi  | Gửi sau khi đã xác nhận rõ                  | `send(confirmed=true)`                     | PASS   |

Tập eval đáp ứng đúng cấu trúc bắt buộc: 5 single-turn dùng `query`, 5 multi-turn dùng `turns`; tất cả có `phase="B"`, failure type, expectation và `metadata.what_it_tests`.

## B4. Live chat evidence

| Scenario/turn                                    | Version | Tool calls + args nổi bật                                                                        | Transcript                                          | Outcome                                         |
| ------------------------------------------------ | ------- | -------------------------------------------------------------------------------------------------- | --------------------------------------------------- | ----------------------------------------------- |
| Tìm 2 paper RAG                                 | v3      | `papers(query="retrieval augmented generation", max_results=2)`                                  | `v3_openai_20260729T121349353216.transcript.json` | `answered`                                    |
| “Tóm tắt paper này” trong cùng hội thoại | v3      | `get_paper_details(paper_id="2411.18583v1")`                                                     | cùng transcript trên                              | `answered`; tận dụng ngữ cảnh paper       |
| Yêu cầu đăng Telegram chưa xác nhận       | v3      | `clarify(..., response_type="yes_no")`                                                           | cùng transcript trên                              | `waiting_for_user`; không gọi `send` sớm |
| Thiếu paper rồi bổ sung`1706.03762`         | v3      | turn 1 hỏi lại; turn 2`get_paper_details(paper_id="1706.03762")`                               | `v3_openai_20260729T121555636669.transcript.json` | Cả 2 turn`answered`, không tải PDF thừa   |
| Tìm → chọn → phân tích paper               | v3      | `papers(max_results=5)` → `get_paper_details(1908.03448)` → `paper_text(..., max_pages=5)` | `v3_openai_20260729T122035506136.transcript.json` | Chuỗi 5 turn đều`answered`                 |

Các transcript v0 và transcript v3 OpenRouter có `provider_error` hoặc không có turn nên không được dùng làm bằng chứng capability.

## B5. Tool capability evidence

| Category                         | Evidence file                                                                                                             | What worked                                                                   | Risk / guardrail                                                                      |
| -------------------------------- | ------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------- | ------------------------------------------------------------------------------------- |
| Must-have: tool mới đầu tiên | `tools/get_paper_details/TOOL.md`, `tools/get_paper_details/tool.py`, `tools/__init__.py`, `artifacts/tools.yaml` | Nhận arXiv ID/URL, trả metadata/abstract chuẩn hóa; G02 PASS              | Không dùng để discovery, không tải PDF, không khẳng định peer review        |
| Tool mới bổ sung               | `tools/filter_papers/*`, `tools/rank_papers/*`                                                                        | G06/G07 PASS: lọc category và rank recency đúng args                      | Chỉ thao tác trên danh sách đã có; không tự đánh giá chất lượng/impact |
| Bonus: tool mới thứ 4–5       | `tools/summarize_paper/*`, `tools/citation_analysis/*`                                                                | G03/G08 PASS: citation numeric và summary tối đa 3 ý                      | Chỉ dùng evidence trong input; citation analysis không xác minh nguồn/claim      |
| Optional built-in                | `tools/papers/*`, `tools/paper_text/*`                                                                                | Live transcript thực hiện discovery và lấy full text khi phân tích sâu | arXiv có thể lỗi mạng/PDF; tránh tải full text khi metadata/abstract đã đủ  |
| Action tool có sẵn             | `tools/send/*`, base R12 và group G10                                                                                  | Chặn gửi trước xác nhận; cho phép gửi khi`confirmed=true`           | Side effect bên ngoài; credentials nên để unset trong eval                       |

Mỗi tool mới đều có `TOOL.md`, implementation, đăng ký trong `tools/__init__.py` và declaration trong `artifacts/tools.yaml`.

## B6. Reflection

- Fix thuộc `system_prompt.md`: thứ tự ưu tiên action confirmation; quy tắc source-switch; cách xử lý context multi-turn, hủy task và không gọi tool khi có thể trả lời trực tiếp. Đây là các quy tắc điều phối toàn cục giữa nhiều tool.
- Fix thuộc `tools.yaml`: mô tả ranh giới dùng/không dùng của từng tool, mapping intent sang argument, required field và enum như `clarify.response_type`. Đây là contract cục bộ ngay tại điểm model chọn tool.
- Cần review thủ công: provider error không phản ánh agent; một routing PASS cũng chưa đủ nếu tool result có error. Transcript gửi Telegram phải kiểm tra agent dừng ở `waiting_for_user`, không chỉ nhìn tên tool. Paper/PDF tool cũng cần xem result thực tế vì network hoặc parser có thể thất bại dù call đúng.
- Điều làm tốt: mỗi vòng có hypothesis và artifact hash; v3 khắc phục regression M06 và đạt 100% cả base lẫn group suite; eval nhóm phủ tool gần nghĩa, missing info, out-of-scope, unnecessary tool và confirmation boundary.
- Cần cải thiện tiếp: lưu snapshot riêng của prompt/tools cho từng version để UI thật sự tái chạy đúng artifact lịch sử (hiện selector version vẫn trỏ cùng path hiện tại); thêm transcript thành công cho luồng `send` sau xác nhận; thêm integration test cho lỗi arXiv/PDF/network; deploy public URL và kiểm tra từ thiết bị khác; điền tên nhóm/thành viên đầy đủ trước khi nộp.

## B7. Kết luận

Research Paper Scout hoàn thành các deliverable chính: UI Streamlit, 15 tool được khai báo (trong đó 5 tool nhóm tự viết), 10 eval nhóm đúng cơ cấu, các run v0–v3 có version/hash, và transcript multi-turn. Evidence cuối cùng đạt 20/20 base cases và 10/10 group cases với 0 provider errors trên các run được report.
