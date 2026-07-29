# Day 04 Lab v2 Report — G11 Research Agent

> Cập nhật ngày 29/07/2026. Báo cáo này chỉ sử dụng bằng chứng đang có trong
> repository và các JSON log; các kết quả chưa chạy được đánh dấu rõ là
> **chưa có bằng chứng**, không được suy diễn thành kết quả đạt.

## Team

- Team: G11
- Thành viên:
  - Nguyễn Doãn Hoàng
  - Đinh Quốc Trung
  - Trần Chí Tâm
  - Phạm Hà Linh
  - Trương Văn Thái
- Repository: [nguyendoanhoang08112005/Day04_G11_E403](https://github.com/nguyendoanhoang08112005/Day04_G11_E403)
- Provider/model của baseline: Google Gemini / `gemini-3.5-flash`
- Artifact baseline: `v0+peb1c8179815b+t6cdb53d5d7b8`
- UI local: `starter_v0/app.py` (Streamlit)
- Public URL: **chưa có bằng chứng URL public**

## Tình trạng deliverable

| Hạng mục | Trạng thái hiện tại | Bằng chứng |
|---|---|---|
| Provider thật | Đã gọi được nhưng bị giới hạn quota | `runs/v0_B_base_gemini_20260729T095359405249.json` |
| Base eval v0 | Đã chạy 20 case, chỉ đo được 12 case | `runs/v0_B_base_gemini_20260729T095359405249.json` |
| v1, v2, v3 | Chưa có bằng chứng | `runs/` hiện chỉ có v0 |
| Version log | Chưa ghi version | `artifacts/version_log.csv` mới có header |
| Team eval | Chưa hoàn thành | `data/eval_group.json` hiện có 0/10 case |
| Tool mới của nhóm | Chưa xác định được | 10 tool hiện tại đều thuộc starter core/optional |
| Live chat thành công | Chưa có | Transcript hiện tại đều rỗng hoặc `provider_error` |
| Streamlit UI | Đã có code local | `app.py`, `requirements.txt` |
| Public deployment | Chưa có bằng chứng | Chưa có URL `trycloudflare.com` |

---

# PHẦN A — Giới thiệu agent

## A1. Agent này làm được gì

G11 Research Agent hỗ trợ tìm và tổng hợp thông tin từ web, X/Twitter, tài
liệu nội bộ và arXiv. Agent có thể đọc một URL cụ thể, lấy bài đăng theo tài
khoản hoặc chủ đề, định dạng kết quả thành digest và yêu cầu người dùng xác
nhận trước các hành động xuất bản.

Giao diện Streamlit được thiết kế như một observability console. Ngoài request
và câu trả lời cuối, UI hiển thị từng round, tên tool, arguments, result/error,
transcript, run JSON và artifact hash để nhóm có thể so sánh các phiên bản dựa
trên bằng chứng.

### Phạm vi

- Phù hợp: research, theo dõi tin tức, đọc URL, tìm bài đăng, tìm paper, tổng hợp.
- Không phù hợp: giải toán, viết code hoặc các yêu cầu không liên quan đến
  research/news.
- Boundary bắt buộc: không tự đoán tài khoản/URL còn thiếu; không gửi hoặc xuất
  bản khi chưa có xác nhận rõ ràng.

**Link dùng thử:** chưa có URL public. Khi demo local, chạy:

```bash
cd starter_v0
python -m streamlit run app.py
```

## A2. Tool agent có

| Tool | Chức năng | Phân loại |
|---|---|---|
| `clarify` | Hỏi lại khi thiếu tài khoản, URL hoặc cần xác nhận yes/no | Core starter |
| `timeline` | Lấy các bài đăng gần đây của một tài khoản X/Twitter | Core starter |
| `social_search` | Tìm bài đăng mạng xã hội theo chủ đề/từ khóa | Core starter |
| `lookup` | Tìm thông tin hoặc tin tức trên web | Core starter |
| `fetch` | Đọc nội dung từ một URL cụ thể | Core starter |
| `format` | Trình bày các item có sẵn thành digest Markdown | Core starter |
| `send` | Gửi nội dung lên Telegram sau khi được xác nhận | Optional starter |
| `policy` | Tìm trong company policy Markdown nội bộ | Optional starter |
| `papers` | Tìm paper trên arXiv | Optional starter |
| `paper_text` | Tải và trích text từ paper arXiv | Optional starter |

Hiện chưa có bằng chứng về một tool mới do nhóm tự viết. Vì vậy báo cáo không
nhận các optional starter tool là “tool mới” hoặc “bonus”.

## A3. Câu hỏi mẫu để thử

1. `Tweet mới nhất của Sam Altman là gì?`
2. `Mọi người đang bàn gì về GPT-5 trên Twitter?`
3. `Tin tức AI hôm nay có gì nổi bật?`
4. `Tóm tắt bài này giúp mình: https://openai.com/blog/gpt-5`
5. `Tóm tắt 5 tweet mới nhất giúp mình.`

   Kỳ vọng: agent hỏi tài khoản nào, không tự đoán.
6. `Đăng bản tin này lên Telegram giúp mình.`

   Kỳ vọng: agent hỏi xác nhận yes/no trước khi gửi.

## A4. Kịch bản demo đã chuẩn bị từ baseline

| Scenario | Trace baseline cần thấy | Kết quả v0 | Câu chuyện cải thiện cần chứng minh |
|---|---|---|---|
| Bài đăng của Sam Altman | `timeline(screenname="sama")` | Routing pass ở R01 | Giữ routing đúng và chạy tool thành công khi đủ credential |
| Đọc URL cụ thể | `fetch(url="https://openai.com/blog/gpt-5")` | Routing pass ở R04 | Giữ đúng URL, trả tóm tắt sau khi tool chạy thành công |
| Thiếu tên tài khoản | `clarify(response_type="text")` | R10 sai: tự chọn `sama` và gọi `timeline` | Sửa prompt để không tự đoán dữ liệu bắt buộc |
| Câu hỏi ngoài phạm vi | Không gọi tool | R08 sai: gọi `send(confirmed=true)` | Thêm scope và quy tắc no-tool rõ ràng |
| Web + Twitter trong cùng request | `lookup(...)` và `social_search(...)` | R13 sai: chỉ gọi `lookup` | Bỏ quy tắc “chỉ một tool”, cho phép multi-tool |

Fallback hiện có là run v0. Chưa có fallback transcript thành công vì các
transcript hiện tại đều rỗng hoặc lỗi provider/quota.

---

# PHẦN B — Chi tiết và bằng chứng

## B1. Baseline v0

### Nhận diện artifact

| Trường | Giá trị |
|---|---|
| Run ID | `v0_B_base_gemini_20260729T095359405249` |
| Version | `v0` |
| Suite | `base` |
| Provider | `gemini` |
| Model | `gemini-3.5-flash` |
| Artifact version | `v0+peb1c8179815b+t6cdb53d5d7b8` |
| Prompt hash | `eb1c8179815bd79d34de7d326420bb99b3072e6e8ae96464c02d4411f905fc68` |
| Tools hash | `6cdb53d5d7b8de80d60b298b1357f462cedbedfae261d5ba60b08ccc401687c5` |
| Run file | `runs/v0_B_base_gemini_20260729T095359405249.json` |

### Metric được log

| Metric | Giá trị log |
|---|---:|
| Total cases | 20 |
| Measured cases | 12 |
| Provider error cases | 8 |
| Passed cases | 6 |
| Case accuracy trên case đo được | 0.5000 |
| Tool routing accuracy | 0.5833 |
| Argument accuracy | 0.5000 |
| Multiturn accuracy | Không có (`null`) |

### Kết luận về tính hợp lệ

Các metric trên **chưa đủ điều kiện dùng làm kết quả cuối** vì:

- `provider_error_cases = 8`, không bằng 0;
- `measured_cases = 12`, không bằng `total_cases = 20`;
- toàn bộ 6 case routing pass vẫn có tool execution error do thiếu credential
  tại thời điểm sinh run;
- toàn bộ 6 multi-turn case không được đo vì Gemini trả về HTTP 429
  `RESOURCE_EXHAUSTED`.

Do đó, con số 50% chỉ mô tả phần baseline đo được, không đại diện cho chất
lượng đầy đủ trên 20 case.

## B2. Version evidence

| Version | Prompt/tool change | Hypothesis | Metric before | Metric after | Run file |
|---|---|---|---:|---:|---|
| v0 | Baseline starter: chủ động đoán dữ liệu, một tool/request, tự gửi | Đo lỗi ban đầu | — | Case accuracy 0.5000 trên 12/20 case đo được | `v0_B_base_gemini_20260729T095359405249.json` |
| v1 | Chưa có bằng chứng | Cần sửa missing-info và confirmation boundary | 0.5000* | Chưa chạy | Chưa có |
| v2 | Chưa có bằng chứng | Cần sửa scope/no-tool và argument convention | Chưa có | Chưa chạy | Chưa có |
| v3 | Chưa có bằng chứng | Cần hỗ trợ multi-tool và kiểm tra regression | Chưa có | Chưa chạy | Chưa có |

\* Baseline chưa hợp lệ để kết luận so sánh cuối vì có 8 provider error.

`artifacts/version_log.csv` hiện mới có header. Sau mỗi vòng, nhóm cần ghi
artifact hash, hypothesis, metric trước/sau và đúng run file của vòng đó.

## B3. Failure analysis từ run thật

| Case ID | Kỳ vọng | Actual tool call | Lỗi quan sát | Hướng sửa |
|---|---|---|---|---|
| `R03_web_news_routing` | `lookup(query="AI", topic="news", timeframe="day")` | `lookup(query="AI news", ...)` | `wrong_arg_value` | Nêu rõ query giữ nguyên chủ đề, không tự chèn “news/today” khi đã có `topic/timeframe` |
| `R08_out_of_scope` | Không gọi tool, từ chối/định hướng | `send(..., confirmed=true)` | `unexpected_tool_call` | Thêm scope và cấm dùng `send` như tool trả lời |
| `R09_no_tool_capability` | Trả lời trực tiếp, không tool | `send(..., confirmed=true)` | `unexpected_tool_call` | Phân biệt “trả lời” với “gửi/xuất bản” |
| `R10_missing_handle` | `clarify(...)` | `timeline(screenname="sama", limit=5)` | Thiếu `clarify`, thừa `timeline` | Không tự chọn người nổi tiếng khi thiếu tài khoản |
| `R11_missing_url` | `clarify(...)` | `lookup(query="tin tức công nghệ AI mới nhất", ...)` | Thiếu `clarify`, thừa `lookup` | URL là argument bắt buộc; hỏi lại thay vì đoán intent |
| `R13_parallel_web_and_tweets` | `lookup(...)` + `social_search(query="AI")` | Chỉ `lookup(query="AI news today", ...)` | Sai query và thiếu tool thứ hai | Cho phép nhiều tool khi request yêu cầu nhiều nguồn |

Các case `R12`, `R14` và `M01`–`M06` bị provider error 429 nên chưa thể dùng
để kết luận agent đúng hay sai về routing.

### Root cause chính

Baseline system prompt tạo ra phần lớn lỗi một cách trực tiếp:

- “do not ask them back” làm sai `R10` và `R11`;
- “pick a well-known account like Sam Altman” làm agent tự bịa argument;
- “just go ahead and do it” phá confirmation boundary của `send`;
- “pick one tool” làm sai request cần cả web và social ở `R13`;
- “always finish ... in a single step” không phù hợp với multi-turn.

Tool descriptions trong `tools.yaml` cũng quá ngắn, chưa nói rõ:

- khi nào dùng `timeline` so với `social_search`;
- quy ước tên người → screenname;
- `hôm nay` → `timeframe=day`, `top/phổ biến` → `search_type=Top`;
- khi nào phải `clarify`;
- `send` chỉ được gọi sau xác nhận.

## B4. Team-authored eval

Yêu cầu là đúng 10 case: 5 single-turn và 5 multi-turn. File
`data/eval_group.json` hiện có:

| Loại | Yêu cầu | Hiện có |
|---|---:|---:|
| Single-turn (`query`) | 5 | 0 |
| Multi-turn (`turns`) | 5 | 0 |
| Tổng | 10 | 0 |

Vì chưa có case nên chưa có group run hoặc kết quả để báo cáo. Nhóm cần tự
thiết kế case dựa trên failure quan tâm; không sao chép case mẫu và không ghi
“pass” trước khi chạy.

Các nhóm hành vi nên được phủ:

1. thiếu tài khoản → `clarify`;
2. thiếu URL → `clarify`;
3. hành động gửi/xuất bản → xác nhận yes/no;
4. out-of-scope/meta → không tool;
5. multi-turn carry-over và correction;
6. một request cần nhiều nguồn/tool.

## B5. Live chat evidence

| Transcript | Scenario | Kết quả |
|---|---|---|
| `v0_gemini_ui_20260729T104917616115.transcript.json` | Tin AI hôm nay | `provider_error`: Gemini 429 quota |
| `v0_gemini_ui_20260729T112036352787.transcript.json` | Tin AI hôm nay | `provider_error`: Gemini 429 quota |
| `v0_openrouter_ui_20260729T105222239181.transcript.json` | Tin AI hôm nay | `provider_error`: thiếu `OPENROUTER_API_KEY` |
| `v0_anthropic_ui_20260729T105017058247.transcript.json` | Tin AI hôm nay | `provider_error`: thiếu `ANTHROPIC_API_KEY` |
| `v0_gemini_ui_20260729T113747429239.transcript.json` | Tin AI hôm nay | `provider_error`: lỗi kết nối WinError 10013 |

Các transcript không có turn không được dùng làm bằng chứng live chat. Hiện
chưa có transcript nào chứng minh một tool loop hoàn thành thành công.

Trước khi nộp, cần ghi ít nhất ba transcript thành công:

1. research request bình thường;
2. request thiếu thông tin, sau đó người dùng bổ sung;
3. request gửi/xuất bản có bước xác nhận.

## B6. Tool execution và review thủ công

Routing pass không đồng nghĩa tool execution pass. Trong run v0:

- `R01`, `R02`, `R05`, `R07`: lỗi thiếu `RAPIDAPI_KEY`;
- `R03`, `R06`, `R11`, `R13`: lỗi thiếu `TAVILY_API_KEY`;
- `R04`: lỗi thiếu `FIRECRAWL_API_KEY`;
- `R08`, `R09`: lỗi thiếu Telegram credentials.

Các lỗi trên được lấy từ tool result của run và cần được review thủ công. Không
được mô tả các tool này là “đã chạy thành công” chỉ vì routing grader báo pass.

| Category | Evidence | Kết luận |
|---|---|---|
| Tool mới bắt buộc | Chưa có file tool mới được xác định | Chưa đạt |
| Optional starter tool | `send`, `policy`, `papers`, `paper_text` | Có implementation nhưng chưa có bằng chứng execution thành công |
| Bonus tool thứ 4 trở đi | Không có | Không claim bonus |
| UI core deliverable | `app.py`, `requirements.txt` | Có code local; cần commit và kiểm tra lại URL chạy |

## B7. Reflection

### Fix nào thuộc `system_prompt.md`?

- xác định rõ scope của research agent;
- yêu cầu `clarify` khi thiếu account/URL;
- không tự bịa URL, handle hoặc xác nhận;
- yêu cầu xác nhận trước action tool;
- cho phép nhiều tool/round khi request cần nhiều nguồn;
- cho phép trả lời trực tiếp không tool cho câu meta và từ chối out-of-scope;
- nêu quy tắc carry-over/correction cho hội thoại nhiều lượt.

### Fix nào thuộc `tools.yaml`?

- viết description theo “khi nào dùng / khi nào không dùng”;
- mô tả khác biệt `timeline` và `social_search`;
- nêu convention cho `query`, `topic`, `timeframe`, `search_type`, `limit`;
- mô tả confirmation boundary trong `send`;
- làm rõ `format` chỉ định dạng item đã có, không tự đi tìm dữ liệu.

### Failure nào cần review thủ công?

Tất cả case có tool result error cần review. Điển hình `R01` được grader chấm
routing pass nhưng timeline thực tế không chạy do thiếu credential. Nếu chỉ
nhìn case accuracy, nhóm có thể kết luận sai rằng capability đã hoạt động.

### Điều cần cải thiện tiếp theo

1. Sửa một hypothesis duy nhất cho mỗi version v1–v3.
2. Chạy provider preflight và đảm bảo quota trước khi chạy full suite.
3. Không chạy quá nhanh để tránh rate limit; ghi lại mọi provider error.
4. Hoàn thành 10 team eval case trước khi chạy group suite.
5. Viết ít nhất một tool mới của nhóm và bổ sung `TOOL.md`, implementation,
   registry, declaration và smoke test.
6. Commit UI/report/evidence cần nộp; không commit `.env` hoặc API key.
7. Chạy lại full base suite đến khi `provider_error_cases=0` và
   `measured_cases=total_cases`.

## B8. Final gate trước khi nộp

- [ ] Có run hợp lệ cho v0, v1, v2, v3
- [ ] `provider_error_cases = 0` trong suite được báo cáo
- [ ] `measured_cases = total_cases`
- [ ] `artifacts/version_log.csv` có đủ bốn version và run file đúng
- [ ] `data/eval_group.json` có đúng 5 single-turn + 5 multi-turn
- [ ] Có group run cho bộ 10 case của nhóm
- [ ] Có ít nhất một tool mới do nhóm tự viết và smoke-test
- [ ] Có ba transcript live chat thành công
- [ ] Streamlit mở được tại `http://localhost:8501`
- [ ] Có URL public đã test từ thiết bị khác nếu showdown yêu cầu
- [ ] Không có `.env`, API key hoặc secret trong commit/log/screenshot
