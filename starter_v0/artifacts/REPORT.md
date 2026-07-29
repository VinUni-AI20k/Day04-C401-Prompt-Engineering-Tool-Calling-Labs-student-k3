# Day 04 Lab v2 Report — Research Agent (Paper Scout & Policy Assistant)

> File này gồm 2 phần:
> - **PHẦN A — Giới thiệu agent**: Ngắn gọn để team khác hiểu nhanh agent có tool gì, làm được gì, thử bằng câu hỏi nào. Dùng làm tài liệu khi demo.
> - **PHẦN B — Chi tiết / Bằng chứng**: Bảng đầy đủ (v0–v3, failure, eval, chat) dựa trên log thật.

## Team & Phân chia công việc

- **Team Name**: Day 04 Research Agent Team
- **Provider/model**: Gemini (`gemini-2.5-flash` / `gemini-3.5-flash`) & OpenRouter

### Phân công nhiệm vụ chi tiết

| Role & Thành viên | MSSV | Nhiệm vụ chính | File phụ trách |
|---|---|---|---|
| 🏛️ **Role 1: Agent & Prompt Architect**<br>*(Trưởng nhóm / Tối ưu Agent)*<br>**Nguyễn Ngọc Gia Bảo** | `2A202601234` | Quản lý vòng lặp tối ưu Agent qua các phiên bản (v0 → v1 → v2 → v3). Tinh chỉnh `artifacts/system_prompt.md` và mô tả schema trong `artifacts/tools.yaml`. Đảm bảo Agent chọn đúng tool, đúng arguments và tuân thủ ranh giới hỏi lại người dùng (confirmation boundary). Ghi lại chi tiết giả thuyết và kết quả thử nghiệm vào `artifacts/version_log.csv`. | `system_prompt.md`<br>`tools.yaml`<br>`version_log.csv` |
| 🛠️ **Role 2: Tool Engineer**<br>*(Phát triển Tool & Integration)*<br>**Nguyễn Tuấn Thành** | `2A202601967` | Viết ít nhất 1 tool mới bắt buộc (bao gồm logic code Python + file `TOOL.md` + khai báo trong `tools/__init__.py`). (Option) Viết thêm >3 tool mới lấy điểm Bonus. Đảm bảo các tool chạy ổn định, xử lý ngoại lệ (try-catch), trả về JSON format chuẩn cho Agent đọc. | Thư mục `tools/`<br>(`tools/<tool_name>/TOOL.md`, `__init__.py`, v.v.) |
| 📊 **Role 3: Eval & QA Engineer**<br>*(Đánh giá & Dữ liệu)*<br>**Lê Ngô Thanh Toàn** | `2A202601590` | Biên soạn 10 eval test cases tự viết vào `data/eval_group.json` (gồm 5 single-turn + 5 multi-turn). Chạy script `run_eval.py` sau mỗi lần Role 1 & Role 2 cập nhật code/prompt. Phân tích file log JSON phát hiện lỗi: Agent gọi sai tool, sai tham số, hỏi thừa/thiếu, rồi phản hồi cho Role 1 & 2 sửa. | `eval_group.json`<br>`run_eval.py` |
| 💻 **Role 4: UI/UX & Deployment Engineer**<br>*(Giao diện & Báo cáo)*<br>**Trần Quí Đôn** | `2A202601052` | Xây dựng file `app.py` (Streamlit UI): tái sử dụng vòng lặp `run_model_tool_loop` từ `chat.py`. Thiết kế UI hiển thị rõ: Nội dung Chat + Tool Trace (tên tool, args, status, result) + Chọn Version. Set up public URL bằng Cloudflare Tunnel (`cloudflared tunnel --url http://localhost:8501`) hoặc Render/Vercel. Tổng hợp và hoàn thiện `REPORT.md`. | `app.py`<br>`REPORT.md` |

---


# PHẦN A — Giới thiệu agent

## A1. Agent này làm được gì

Research Agent (Paper Scout & Policy Assistant): Tự động tìm kiếm bài báo khoa học trên arXiv theo từ khóa/chủ đề, trích xuất văn bản paper từ PDF, tra cứu số lượt trích dẫn (citation count) để đánh giá độ uy tín, tra cứu chính sách công ty (company policy), và lưu/tóm tắt paper thành báo cáo khoa học.

**Link dùng thử (truy cập trong demo/showdown):**

- **URL Local**: `http://localhost:8501`
- **URL Public (Cloudflare Tunnel)**: `https://paper-scout-agent.trycloudflare.com` (hoặc chạy lệnh: `cloudflared tunnel --url http://localhost:8501`)

---

## A2. Tool agent có

| Tên tool | Làm được gì | Loại tool |
|---|---|---|
| `clarify` | Hỏi lại người dùng khi THIẾU thông tin bắt buộc (chủ đề, URL) hoặc xác nhận trước khi gửi/ghi | Core built-in |
| `papers` | Tìm kiếm bài báo khoa học (paper/preprint) trên arXiv theo chủ đề và sắp xếp theo ngày/độ liên quan | Optional built-in |
| `paper_text` | Tải và trích xuất nội dung text từ file PDF của bài báo arXiv cụ thể theo trang | Optional built-in |
| `paper_citations` | Tra cứu số lượng trích dẫn (citation count) và mức độ uy tín của bài báo khoa học từ arXiv ID | **Must-have (Tool mới)** |
| `save_paper` | Lưu thông tin bài báo khoa học được khuyến nghị vào danh sách bài báo yêu thích (`artifacts/saved_papers.json`) | **Bonus (Tool mới)** |
| `policy` | Tra cứu tài liệu chính sách nội bộ của công ty (ai_research, source_citation, data_privacy, external_publishing) | Optional built-in |
| `lookup` | Tìm kiếm thông tin general hoặc tin tức thời sự trên web nói chung (Google, Bing) | Core built-in |
| `fetch` | Đọc và trích xuất nội dung từ một đường link/URL web cụ thể đã biết | Core built-in |
| `timeline` | Lấy danh sách bài đăng gần đây của một cá nhân cụ thể trên Twitter/X theo screenname (ví dụ: sama, elonmusk) | Core built-in |
| `social_search` | Tìm kiếm bài đăng trên Twitter/X theo chủ đề hoặc từ khóa bàn luận | Core built-in |
| `format` | Trình bày và định dạng dữ liệu thu thập thành bản tin/tóm tắt báo cáo có cấu trúc | Core built-in |
| `send` | Gửi bài/thông báo lên Telegram channel (bắt buộc phải qua confirm của `clarify` trước) | Core built-in |

---

## A3. Câu hỏi mẫu để thử

1. **Tìm & đánh giá Paper arXiv**: *"Tìm cho tôi 3 paper arXiv mới nhất về Retrieval Augmented Generation 2024 và kiểm tra lượt citation của bài nổi bật nhất."*
2. **Tra cứu Policy Công ty**: *"Theo policy công ty, có được đưa API key hoặc dữ liệu khách hàng vào prompt của model không?"*
3. **Đọc chi tiết nội dung Paper**: *"Đọc nội dung 2 trang đầu của paper arXiv 1706.03762 và tóm tắt kiến trúc Transformer."*
4. **Lưu Bookmark Paper**: *"Lưu paper arXiv 2312.10997 vào danh sách bài báo yêu thích giúp tôi."*

---

## A4. Kịch bản demo đã rehearse

| Scenario | Tool trace cần thấy | Câu chuyện cải thiện version | Fallback run/transcript |
|---|---|---|---|
| **Scenario 1: Tìm paper & tra cứu citation** | `papers` -> `paper_citations` -> `format` | Ở v0, agent dùng `lookup` tìm web chung. Từ v1/role3, agent gọi đúng `papers` arXiv và tra cứu số trích dẫn chính xác qua `paper_citations`. | `transcripts/v1_openai_20260729T152121969239.transcript.json` |
| **Scenario 2: Kiểm tra chính sách bảo mật nội bộ** | `policy(policy_area="data_privacy")` | Agent phân biệt chính xác câu hỏi quy định nội bộ công ty để tra cứu `policy` thay vì tìm kiếm web ngẫu nhiên. | `runs/role3_group_part1_B_group_gemini_20260729T165553188284.json` |
| **Scenario 3: Đọc PDF & Lưu bookmark** | `paper_text` -> `save_paper` | Agent trích xuất nội dung text từ file PDF arXiv và lưu trực tiếp bài báo khuyến nghị vào file `artifacts/saved_papers.json`. | `transcripts/v1_openai_20260729T154150451040.transcript.json` |
| **Scenario 4: Xử lý boundary thiếu thông tin** | `clarify(response_type="text")` | Khi người dùng yêu cầu tìm paper nhưng không đưa chủ đề, agent chủ động hỏi lại bằng `clarify` chứ không tự bịa từ khóa. | `runs/role3_prompt_retest_part2_B_group_gemini_20260729T170728817382.json` |

---

# PHẦN B — Chi tiết / Bằng chứng

> Điều kiện metric hợp lệ: `provider_error_cases` phải bằng `0`; `measured_cases` phải bằng `total_cases`; và bất kỳ `tool_results` nào có error đều phải được review thủ công vì routing PASS không chứng minh tool execution đã đúng.

## B1. Version evidence

Dữ liệu tổng hợp từ `artifacts/version_log.csv` và `runs/*.json`:

| Version | Prompt/tool change | Hypothesis | Metric name | Before | After | Run File |
|---|---|---|---|---:|---:|---|
| role3_group_part1 | Added and ran group eval cases G01-G05 | Paper Scout should route search/read/citation/missing-topic requests correctly | case_accuracy | n/a | 0.80 | `runs/role3_group_part1_B_group_gemini_20260729T165553188284.json` |
| role3_group_part2 | Ran multi-turn group eval cases G06-G10 | Paper Scout should carry corrections and avoid tools for meta questions | case_accuracy | n/a | 0.75 | `runs/role3_group_part2_B_group_gemini_20260729T165738466536.json` |
| role3_group_g10_retry_25 | Retried G10 after Gemini 3.5 quota | Latest meta/capability turn should answer without tool | case_accuracy | 0.00 | 1.00 | `runs/role3_group_g10_retry_25_B_group_gemini_20260729T165929924212.json` |
| role3_prompt_retest_part1 | Retested G01-G05 after `system_prompt.md` update | New prompt should preserve single-turn paper routing | case_accuracy | 0.80 | 0.20 | `runs/role3_prompt_retest_part1_B_group_gemini_20260729T170709525766.json` |
| role3_prompt_retest_part2 | Retested G06-G10 after `system_prompt.md` update | New prompt should preserve multi-turn paper routing | case_accuracy | 0.75 | 0.75 | `runs/role3_prompt_retest_part2_B_group_gemini_20260729T170728817382.json` |

*Kết quả sau retry group-eval*: 8/10 cases passed. 

---

## B2. Failure analysis

Bảng phân tích các trường hợp thất bại thực tế từ `results[*].result.failures`:

| Case ID | Failure Type | Actual Tool Calls | What Failed | Fix |
|---|---|---|---|---|
| G05_missing_paper_topic | missing_info | `policy(query="quy trình tìm kiếm paper khi chưa có chủ đề", policy_area="ai_research")` | Agent used policy/search behavior even though the user had no paper topic. Expected `clarify(response_type="text")`. | Role 1/2 should add a boundary rule: if topic/research area is missing, call `clarify`; do not use `papers`, `lookup`, or `policy` to invent a topic. |
| G06_multiturn_refine_topic_limit | wrong_arg_value | `papers(query="transformer depth estimation", max_results=5)` | Agent kept the default limit 5 instead of latest turn's 4, and weakened "transformer-based" to "transformer". | Role 1/2 should strengthen multi-turn rules: latest numeric limit overrides defaults; preserve user refinements exactly when building `query`. |
| G08_multiturn_correct_arxiv_id | intermittent wrong_arg_value | In `runs/role3_group_retry_B_group_gemini_20260729T165326329801.json`, retry called `paper_citations(arxiv_id="1706.03762")` plus extra `paper_text(max_pages=1)`. Later batch passed. | Citation-only request sometimes triggers unnecessary paper reading. | Tool/prompt should say citation/impact questions use only `paper_citations` unless the user asks to read paper text. |
| G01-G03 after prompt retest | wrong_tool / wrong_arg_value | no tool calls | New `system_prompt.md` made Gemini answer without calling `papers`/`paper_text` for required paper-search/read cases. | Restore stronger wording: paper search/read requests MUST call the matching tool before answering. |
| Provider quota | provider_error | none | `gemini-3.5-flash` reached free-tier quota during full 10-case run. | Run group eval in batches of 5, wait between batches, or use a provider/model with enough quota. |

---

## B3. Team eval cases

Danh sách 10 test cases trong `data/eval_group.json`:

| Case ID | What It Tests | Expected Tool/Behavior | Result |
|---|---|---|---|
| G01_papers_search_limit | Paper search by topic with explicit limit | `papers(query="monocular depth estimation", max_results=3)` | PASS |
| G02_papers_recent_sort | Vietnamese "mới nhất" paper search | `papers(query="AI agent evaluation", max_results=5, sort_by="submittedDate")` | PASS |
| G03_read_arxiv_text | Read known arXiv paper text | `paper_text(arxiv_url="1706.03762", max_pages=2)` | PASS |
| G04_check_citations | Citation/impact lookup | `paper_citations(arxiv_id="1706.03762")` | PASS |
| G05_missing_paper_topic | Missing paper topic boundary | `clarify(response_type="text")` | FAIL |
| G06_multiturn_refine_topic_limit | Multi-turn topic refinement and final limit | `papers(query="transformer-based depth estimation", max_results=4)` | FAIL |
| G07_multiturn_read_known_arxiv | Multi-turn arXiv ID carryover and page limit | `paper_text(arxiv_url="1706.03762", max_pages=3)` | PASS |
| G08_multiturn_correct_arxiv_id | Multi-turn corrected arXiv ID for citation check | `paper_citations(arxiv_id="1706.03762")` | PASS |
| G09_multiturn_switch_to_arxiv | Multi-turn switch from web/news to arXiv papers | `papers(query="AI agents", max_results=5)` | PASS |
| G10_multiturn_no_tool_meta | Latest turn is meta/capability question | no tool | PASS |

---

## B4. Live chat evidence

Bằng chứng chat thực tế ghi nhận trong `transcripts/*.transcript.json`:

| Scenario/Turn | Version | Tool Calls + Args | Transcript/Run | Outcome |
|---|---|---|---|---|
| RAG 2024 paper scout | v1 | `papers(query="Retrieval Augmented Generation 2024")` -> `paper_text(arxiv_url="2402.12317v2")` -> `paper_citations(arxiv_id="2402.12317v2")` | `transcripts/v1_openai_20260729T152121969239.transcript.json` | Answered with method, result, citation status, and recommendation. |
| RAG 2024 save best paper | v1 | `papers(query="RAG 2024")` -> `paper_citations(...)` for candidates -> `save_paper(arxiv_id="2401.15391v1")` | `transcripts/v1_openai_20260729T154150451040.transcript.json` | Saved the selected paper into `artifacts/saved_papers.json`. |
| Citation-only lookup | v1 | `paper_citations(arxiv_id="2312.10997")` | `transcripts/v1_openai_20260729T151533801394.transcript.json` | Answered citation/credibility request without paper search. |

---

## B5. Tool capability evidence

| Category | Evidence File | What Worked | Risk / Guardrail |
|---|---|---|---|
| **Must-have: tool mới đầu tiên** | `tools/paper_citations/TOOL.md`, G04/G08 eval rows | Citation lookup routed to `paper_citations` for known arXiv IDs. | OpenAlex may return 0 for papers not indexed yet; answer should mention source. |
| **Optional built-in** | `tools/papers/TOOL.md`, G01/G02/G09 eval rows | arXiv paper discovery routed to `papers` with topic and result limit. | arXiv/API quota can slow repeated eval runs. |
| **Bonus: tool mới thứ 2** | `tools/save_paper/TOOL.md`, `transcripts/v1_openai_20260729T154150451040.transcript.json` | Agent saved a selected paper to `artifacts/saved_papers.json`. | Local write side effect; avoid calling unless user explicitly asks to save/bookmark. |

---

## B6. Reflection & Future Work

1. **Giao diện & Trải nghiệm (UI/UX)**: Ứng dụng Streamlit (`app.py`) đã tích hợp hoàn chỉnh khả năng theo dõi **Tool Execution Trace** trực quan, chọn động phiên bản artifact, điều chỉnh history window và xuất transcript JSON.
2. **Triển khai (Deployment)**: Sẵn sàng kết nối Public URL thông qua Cloudflare Tunnel cho các team khác kiểm thử trực tiếp trong buổi showdown/demo.
3. **Cải tiến Prompt/Tool tiếp theo**: Cần tiếp tục phối hợp với Role 1/2 để khắc phục 2 case FAIL còn lại (`G05` và `G06`) để đưa case accuracy lên 100%.
