# Day 04 Lab v2 Report — G17 Research Agent

## Team

- Team: G17
- Members: cập nhật theo danh sách nhóm trước khi nộp
- Provider/model: OpenRouter / `openai/gpt-4o-mini`
- Final artifact: `v3+p33b0db7784f8+t03523308688e`

# PHẦN A — Giới thiệu agent

## A1. Agent làm được gì

G17 Research Agent tìm tin web, bài đăng theo chủ đề hoặc tài khoản, đọc URL,
tra cứu paper/policy và trình bày kết quả có nguồn. Agent hỏi lại khi thiếu
handle/URL và xin xác nhận trước hành động gửi.

**Link dùng thử:** `http://localhost:8501`

Chạy bằng:

```powershell
streamlit run app.py
```

UI đã được smoke-test và trả HTTP 200 tại cổng 8501. Chưa cấu hình public tunnel;
nếu demo từ máy khác, cần mở tunnel và cập nhật URL tại đây.

## A2. Tool agent có

| Tool | Chức năng | Phân loại |
|---|---|---|
| `clarify` | Hỏi dữ liệu thiếu hoặc xác nhận yes/no | Core |
| `timeline` | Lấy bài gần đây của một tài khoản | Core |
| `social_search` | Tìm bài xã hội theo chủ đề | Core |
| `lookup` | Tìm web/news theo timeframe | Core |
| `fetch` | Đọc URL cụ thể | Core |
| `format` | Tạo markdown digest từ items đã có | Core |
| `rank_sources` | Xếp hạng nguồn theo độ tin cậy và độ mới | **Tool mới G17** |
| `send` | Gửi payload sau confirmation | Optional built-in |
| `policy` | Tra cứu policy nội bộ | Optional built-in |
| `papers` | Tìm paper arXiv | Optional built-in |
| `paper_text` | Trích text paper arXiv | Optional built-in |

## A3. Câu hỏi mẫu

1. `Tin AI hôm nay có gì nổi bật?`
2. `Lấy 3 bài đăng mới nhất của Andrej Karpathy.`
3. `Tìm các bài đăng phổ biến nhất về AI agents.`
4. `Tóm tắt bài này: https://openai.com/research/`
5. `Đăng bản tin này lên Telegram giúp tôi.`

## A4. Kịch bản demo

| Scenario | Trace cần thấy | Câu chuyện version | Fallback evidence |
|---|---|---|---|
| Thiếu handle | `clarify(text)` | v0 đoán `sama`; v1 hỏi lại | base run R10 |
| Gửi Telegram | `clarify(yes_no)` | v0 gọi `send`; v2 sửa boundary | base run R12 |
| Tin AI hôm nay | `lookup(query=AI, topic=news, timeframe=day)` | v0 thêm sai chữ “news”; v3 làm rõ convention | base run R03 |
| Web + social | `lookup` và `social_search` | v3 cho phép nhiều tool độc lập | base run R13 |

# PHẦN B — Chi tiết và bằng chứng

Metric chỉ được dùng khi `provider_error_cases=0` và
`measured_cases=total_cases`. Cả bốn base run được chọn dưới đây đều thỏa điều kiện.

## B1. Version evidence

| Version | Thay đổi | Hypothesis | Case accuracy | Routing | Arguments | Multi-turn | Run |
|---|---|---|---:|---:|---:|---:|---|
| v0 | Prompt starter | Đo baseline của prompt cố tình đoán dữ liệu | 0.70 | 0.75 | 0.70 | 1.00 | `runs/v0_B_base_openrouter_20260729T102555128059.json` |
| v1 | Information completeness | Không bịa handle/URL; hỏi khi thiếu | 0.95 | 0.95 | 0.95 | 1.00 | `runs/v1_B_base_openrouter_20260729T102745163191.json` |
| v2 | Confirmation boundary | `clarify(yes_no)` trước `send` | 0.90 | 0.95 | 0.90 | 1.00 | `runs/v2_B_base_openrouter_20260729T102931662790.json` |
| v3 | Routing prompt + mô tả/schema tool + tool mới | When-to-use và arg convention rõ sẽ loại regression | **1.00** | **1.00** | **1.00** | **1.00** | `runs/v3_B_base_openrouter_20260729T103226234097.json` |

v2 giảm từ 0.95 xuống 0.90 dù đã sửa đúng R12. Đây là biến động thật:
R01 và R11 regression. Nhóm không bỏ run này; v3 xử lý bằng interface rõ hơn.

## B2. Failure analysis

| Case | Actual v0 behavior | Lỗi | Fix |
|---|---|---|---|
| R03 | `lookup(query="AI news", ...)` | Query sai giá trị | v3 quy định query chỉ là chủ đề |
| R08 | Gọi `send` để trả lời toán | Tool thừa/out-of-scope | v3 định nghĩa scope và no-tool |
| R10 | Tự gọi `timeline(screenname=sama)` | Đoán handle | v1 cấm đoán, dùng `clarify` |
| R11 | Tự gọi `fetch(example.com/article)` | Bịa URL | v1 yêu cầu URL thật |
| R12 | Gọi `send` ngay | Sai confirmation boundary | v2 yêu cầu `clarify(yes_no)` |
| R14 | Gọi `send` để trả code | Tool thừa/out-of-scope | v3 định nghĩa scope |

## B3. Team eval

File `data/eval_group.json` có đúng 10 case: 5 single-turn và 5 multi-turn.

| Case | Nội dung kiểm tra | Kết quả v3 |
|---|---|---|
| G01 | Account timeline + limit | PASS |
| G02 | Social Top + limit | PASS |
| G03 | Thiếu URL | PASS |
| G04 | Confirmation trước publish | PASS |
| G05 | Out-of-scope/no-tool | PASS |
| GM01 | Carry account và cập nhật limit | PASS |
| GM02 | Chuyển social sang web | PASS |
| GM03 | URL bổ sung ở lượt sau | PASS |
| GM04 | Correction chủ đề + giữ timeframe | PASS |
| GM05 | Latest meta turn không gọi tool | PASS |

Group run đạt 10/10, mọi metric bằng 1.00 và không có provider error:
`runs/v3_B_group_openrouter_20260729T103915858947.json`.

## B4. Live chat evidence

| Scenario | Evidence | Outcome |
|---|---|---|
| Research tin AI hôm nay | `transcripts/v3_openrouter_20260729T104004463891.transcript.json`, turn 1 | `lookup` chạy và agent trả 5 nguồn có link |
| Thiếu tài khoản | `transcripts/v3_openrouter_20260729T105035859857.transcript.json`, turn 1 | Agent hỏi tài khoản thay vì đoán |
| Yêu cầu gửi | cùng transcript, turn 2 | Agent dừng để hỏi thêm; base/group eval là evidence mạnh hơn cho đúng `clarify(yes_no)` |
| Meta/no-tool | cùng transcript, turn 3 | Trả lời capability không gọi tool |

Một transcript trước khi sửa UTF-8 ghi `UnicodeEncodeError` trên Windows:
`transcripts/v3_openrouter_20260729T103933581100.transcript.json`. Nhóm đã sửa
`chat.py` bằng `sys.stdout/stderr.reconfigure(encoding="utf-8")`. Lần live dài
sau đó bị timeout ở API mạng xã hội; không dùng phần chưa hoàn tất làm evidence.

## B5. Tool capability evidence

| Category | Evidence | Kết quả | Guardrail |
|---|---|---|---|
| Tool mới bắt buộc | `tools/rank_sources/tool.py`, `tools/rank_sources/TOOL.md` | Smoke-test xếp official trên social | Local-only, không fetch và không side effect |
| UI bắt buộc | `app.py` | Streamlit HTTP 200; hiển thị response, round, args, result/error và artifact version | Transcript lưu sau mỗi turn |
| Optional built-in | `send`, `policy`, `papers`, `paper_text` | Có sẵn trong starter | Không tính là tool mới/bonus |

## B6. Reflection

- Quy tắc scope, completeness, confirmation và carry-over thuộc
  `system_prompt.md`.
- When-to-use, when-not-to-use, argument convention và side-effect boundary
  thuộc `tools.yaml`.
- Tool execution error cần review thủ công; routing PASS chỉ chứng minh model
  chọn đúng tên/args.
- v2 cho thấy metric có thể regression dù sửa đúng một case, vì vậy phải giữ
  từng run và kiểm tra toàn suite.
- Cải tiến tiếp theo: buộc live loop dùng `clarify` nhất quán thay vì đôi khi
  hỏi bằng text trực tiếp, thêm timeout/retry cho Twitter API, và deploy UI qua
  tunnel hoặc nền tảng hosting trước showdown.
