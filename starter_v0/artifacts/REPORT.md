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
| role3_group_part1 | Added and ran group eval cases G01-G05 | Paper Scout should route search/read/citation/missing-topic requests correctly | case_accuracy | n/a | 0.80 | `runs/role3_group_part1_B_group_gemini_20260729T165553188284.json` |
| role3_group_part2 | Ran multi-turn group eval cases G06-G10 | Paper Scout should carry corrections and avoid tools for meta questions | case_accuracy | n/a | 0.75 | `runs/role3_group_part2_B_group_gemini_20260729T165738466536.json` |
| role3_group_g10_retry_25 | Retried G10 after Gemini 3.5 quota | Latest meta/capability turn should answer without tool | case_accuracy | 0.00 | 1.00 | `runs/role3_group_g10_retry_25_B_group_gemini_20260729T165929924212.json` |
| role3_prompt_retest_part1 | Retested G01-G05 after `system_prompt.md` update | New prompt should preserve single-turn paper routing | case_accuracy | 0.80 | 0.20 | `runs/role3_prompt_retest_part1_B_group_gemini_20260729T170709525766.json` |
| role3_prompt_retest_part2 | Retested G06-G10 after `system_prompt.md` update | New prompt should preserve multi-turn paper routing | case_accuracy | 0.75 | 0.75 | `runs/role3_prompt_retest_part2_B_group_gemini_20260729T170728817382.json` |

Selected group-eval result after retry: 8/10 cases passed. Main remaining failures: G05 missing-info boundary and G06 multi-turn argument carryover. Gemini 3.5 hit free-tier quota during full runs, so G10 was retried with `gemini-2.5-flash`.

Prompt retest result: G01-G05 regressed to 1/5 pass because the model skipped required paper tools for G01-G03 and skipped `clarify` for G05. G06-G10 measured 3/4 pass, with G07 blocked by Gemini minute quota.

Existing base runs `runs/v0_B_base_openrouter_20260729T144952408430.json` and `runs/v1_B_base_openrouter_20260729T161310058277.json` are not valid metrics because both have `provider_error_cases=20` from missing `OPENROUTER_API_KEY`.

## B2. Failure analysis

Use actual failures from `results[*].result.failures`.

| Case ID | Failure Type | Actual Tool Calls | What Failed | Fix |
|---|---|---|---|---|
| G05_missing_paper_topic | missing_info | `policy(query="quy trình tìm kiếm paper khi chưa có chủ đề", policy_area="ai_research")` | Agent used policy/search behavior even though the user had no paper topic. Expected `clarify(response_type="text")`. | Role 1/2 should add a boundary rule: if topic/research area is missing, call `clarify`; do not use `papers`, `lookup`, or `policy` to invent a topic. |
| G06_multiturn_refine_topic_limit | wrong_arg_value | `papers(query="transformer depth estimation", max_results=5)` | Agent kept the default limit 5 instead of latest turn's 4, and weakened "transformer-based" to "transformer". | Role 1/2 should strengthen multi-turn rules: latest numeric limit overrides defaults; preserve user refinements exactly when building `query`. |
| G08_multiturn_correct_arxiv_id | intermittent wrong_arg_value | In `runs/role3_group_retry_B_group_gemini_20260729T165326329801.json`, retry called `paper_citations(arxiv_id="1706.03762")` plus extra `paper_text(max_pages=1)`. Later batch passed. | Citation-only request sometimes triggers unnecessary paper reading. | Tool/prompt should say citation/impact questions use only `paper_citations` unless the user asks to read paper text. |
| G01-G03 after prompt retest | wrong_tool / wrong_arg_value | no tool calls | New `system_prompt.md` made Gemini answer without calling `papers`/`paper_text` for required paper-search/read cases. | Restore stronger wording: paper search/read requests MUST call the matching tool before answering. |
| Provider quota | provider_error | none | `gemini-3.5-flash` reached free-tier quota during full 10-case run. | Run group eval in batches of 5, wait between batches, or use a provider/model with enough quota. |

## B3. Team eval cases

List the 10 cases added to `data/eval_group.json`:

- 5 single-turn
- 5 multi-turn

This section is for the mandatory team-authored eval set. Optional built-ins do
not belong here.

File template để trống có chủ đích; nhóm phải tự thiết kế đủ 10 case.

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

## B4. Live chat evidence

Use `transcripts/*.transcript.json`.

| Scenario/Turn | Version | Tool Calls + Args | Transcript/Run | Outcome |
|---|---|---|---|---|
| RAG 2024 paper scout | v1 | `papers(query="Retrieval Augmented Generation 2024")` -> `paper_text(arxiv_url="2402.12317v2")` -> `paper_citations(arxiv_id="2402.12317v2")` | `transcripts/v1_openai_20260729T152121969239.transcript.json` | Answered with method, result, citation status, and recommendation. |
| RAG 2024 save best paper | v1 | `papers(query="RAG 2024")` -> `paper_citations(...)` for candidates -> `save_paper(arxiv_id="2401.15391v1")` | `transcripts/v1_openai_20260729T154150451040.transcript.json` | Saved the selected paper into `artifacts/saved_papers.json`. |
| Citation-only lookup | v1 | `paper_citations(arxiv_id="2312.10997")` | `transcripts/v1_openai_20260729T151533801394.transcript.json` | Answered citation/credibility request without paper search. |

## B5. Tool capability evidence

Phân loại rõ tool mới bắt buộc, optional built-in và tool đủ điều kiện bonus. Chỉ ghi Telegram/PDF nếu nhóm thực sự dùng; base report không cần chúng.

UI is core deliverable, not bonus. Do not list it here.

| Category | Evidence File | What Worked | Risk / Guardrail |
|---|---|---|---|
| Must-have: tool mới đầu tiên | `tools/paper_citations/TOOL.md`, G04/G08 eval rows | Citation lookup routed to `paper_citations` for known arXiv IDs. | OpenAlex may return 0 for papers not indexed yet; answer should mention source. |
| Optional built-in | `tools/papers/TOOL.md`, G01/G02/G09 eval rows | arXiv paper discovery routed to `papers` with topic and result limit. | arXiv/API quota can slow repeated eval runs. |
| Bonus: tool mới thứ 4 trở đi | `tools/save_paper/TOOL.md`, `transcripts/v1_openai_20260729T154150451040.transcript.json` | Agent saved a selected paper to `artifacts/saved_papers.json`. | Local write side effect; avoid calling unless user explicitly asks to save/bookmark. |

## B6. Reflection

- `system_prompt.md`: add missing-topic boundary and multi-turn priority rules.
- `tools.yaml`: clarify that citation-only questions should not call `paper_text`.
- Manual review needed: provider quota errors and tool execution errors from missing third-party API keys; routing PASS alone does not prove the live API succeeded.
- Next improvement: rerun all 10 group cases after Role 1/2 fixes G05 and G06, then update this report with the new run file.
