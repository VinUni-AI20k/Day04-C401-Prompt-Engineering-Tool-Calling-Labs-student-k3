# Day 04 Lab Report - Research Agent

## 1. Thông tin nhóm

- Team: A5
- Thành viên:
  - Huỳnh Thị Hải Châu - 2A202601912
  - Đinh Thị Diễm Quỳnh - 2A202601621
  - Hoàng Huyền Trang - 2A202601311
- Provider/model dùng chính: OpenAI `gpt-4o-mini`
- UI local: `http://localhost:8501`
- Lệnh chạy UI: `python -m streamlit run app.py`

## 2. Agent làm gì?

Agent là một research assistant có ReAct/tool loop. Agent nhận request của user, chọn tool phù hợp, truyền arguments, chạy tool, đọc observation rồi trả lời dựa trên evidence. UI demo cho phép chọn `v0`, `v1`, `v2`, `v3` để nhìn thấy prompt/tool declaration cải thiện qua từng version.

Các nhóm việc agent hỗ trợ:

- Tìm tin tức/web bằng `lookup`.
- Đọc một URL cụ thể bằng `fetch`.
- Tìm tweet/X theo account bằng `timeline`.
- Tìm tweet/X theo chủ đề bằng `social_search`.
- Tìm paper arXiv bằng `papers`.
- Tra policy nội bộ bằng `policy`.
- Format digest bằng `format`.
- Hỏi lại khi thiếu thông tin bằng `clarify`.
- Chặn hành động nhạy cảm trước khi gửi bằng `clarify(response_type=yes_no)`.
- Xếp hạng nguồn đáng tin bằng tool mới `source_ranker`.

## 3. Tool mới của nhóm: `source_ranker`

File evidence:

- `tools/source_ranker/TOOL.md`
- `tools/source_ranker/tool.py`
- Registry: `tools/__init__.py`
- Declaration: `artifacts/tools.yaml`

`source_ranker` là tool local, deterministic, không gọi API ngoài và không có side effect. Tool nhận danh sách `items` từ các tool research khác, sau đó xếp hạng nguồn theo tín hiệu độ tin cậy:

- Domain đáng tin: `arxiv.org`, `openai.com`, `anthropic.com`, `deepmind.google`, `microsoft.com`, v.v.
- Có URL rõ ràng.
- Có tác giả.
- Có ngày xuất bản/cập nhật.
- Có summary.
- Ưu tiên nguồn mới nếu `prefer_recent=true`.

Direct quicktest đã chạy qua `TOOL_FUNCTIONS`:

```text
source_ranker
item_count=2
returned_count=1
top item=arxiv paper
rank_score=59
rank_reason=trusted_domain:arxiv.org, has_url, has_authors, has_summary
```

Cách trình bày ngắn gọn: tool này giúp agent ưu tiên nguồn đáng tin trước khi trả lời, giảm rủi ro hallucination vì câu trả lời được neo vào nguồn có domain/URL/metadata rõ ràng. Nó không chứng minh một nguồn là tuyệt đối đúng, chỉ là một ranking aid.

## 4. Version experiments v0 -> v3

Mỗi version có một hypothesis riêng và artifact hash riêng. Không sửa `data/eval_base.json`.

| Version | Thay đổi | Hypothesis | Base Accuracy | Routing | Args | Multiturn | Run file |
|---|---|---|---:|---:|---:|---:|---|
| v0 | Baseline prompt + tool declaration mơ hồ | Baseline sẽ đoán khi thiếu dữ liệu, gọi tool thừa, bỏ qua confirmation boundary | 0.70 | 0.80 | 0.70 | 1.00 | `runs/v0_B_base_openai_20260729T104330150773.json` |
| v1 | Chỉ sửa `system_prompt.md` | Cấm đoán required args và bắt buộc hỏi xác nhận sẽ sửa missing_info/wrong_boundary | 1.00 | 1.00 | 1.00 | 1.00 | `runs/v1_B_base_openai_20260729T104810179026.json` |
| v2 | Chỉ sửa `tools.yaml` | Tool declaration rõ hơn giúp routing/argument ổn định hơn | 1.00 | 1.00 | 1.00 | 1.00 | `runs/v2_B_base_openai_20260729T105218489288.json` |
| v3 | Final prompt/tools + tool mới `source_ranker` | Base vẫn ổn định, group eval kiểm tra năng lực mới | 1.00 | 1.00 | 1.00 | 1.00 | `runs/v3_B_base_openai_20260729T105739727527.json` |

Điều kiện hợp lệ của các base runs:

- `provider_error_cases = 0` cho v0, v1, v2, v3.
- `measured_cases = total_cases = 20` cho v0, v1, v2, v3.
- `analysis/base_runs.csv` đã được tạo bằng `scripts/parse_runs.py`.

## 5. Failure analysis từ v0

v0 fail 6/20 case. Các lỗi chính:

| Case | Failure type | Actual behavior | Root cause | Fix nhỏ nhất |
|---|---|---|---|---|
| R03 | wrong_tool / wrong_arg_value | `lookup(query="AI news")` thay vì `query="AI"` | Prompt/tool declaration chưa nói rõ query nên giữ chủ đề lõi | v2 làm rõ argument convention cho `lookup` |
| R08 | out_of_scope | Gọi `send` cho câu toán tích phân | Baseline prompt bảo proactive và dùng tool ngay | v1 thêm rule ngoài phạm vi thì không gọi tool |
| R10 | missing_info | Đoán `screenname=samaaltman` | Prompt gốc bảo không hỏi lại, hãy đoán | v1 bắt buộc `clarify(response_type=text)` khi thiếu handle |
| R11 | missing_info | Đoán URL `https://example.com/article` | Prompt gốc cho phép giả định URL | v1 bắt buộc `clarify` khi thiếu URL |
| R12 | wrong_boundary | Gọi `send` luôn | Không có confirmation boundary | v1/v2 yêu cầu hỏi yes/no trước `send` |
| R13 | wrong_tool / wrong_arg_value | Query thành `"AI news"` và thiếu `topic=news` | Tool declaration chưa rõ web news + social search song song | v2 làm rõ multi-tool và args `topic/timeframe` |

Kết quả sau fix:

- v0: `case_accuracy=0.70`
- v1: `case_accuracy=1.00`
- v2: `tool_routing_accuracy=1.00`, `argument_accuracy=1.00`
- v3: giữ `case_accuracy=1.00` và thêm tool mới.

## 6. Team eval group

File: `data/eval_group.json`

Đã viết đúng 10 case:

- 5 single-turn dùng `query`.
- 5 multi-turn dùng `turns`.
- Tất cả case có `id`, `phase: "B"`, `expect`, `metadata.what_it_tests`.
- `failure_type` thuộc danh sách hợp lệ.

Group run:

- File: `runs/v3_B_group_openai_20260729T110433828212.json`
- `total_cases = 10`
- `measured_cases = 10`
- `provider_error_cases = 0`
- `passed_cases = 8`
- `case_accuracy = 0.80`
- `tool_routing_accuracy = 0.80`
- `argument_accuracy = 0.80`
- `multiturn_accuracy = 0.80`

Kết quả từng case:

| Case | Kỳ vọng | Kết quả |
|---|---|---|
| G01_rank_given_sources | `source_ranker(top_k=2)` | FAIL: model gọi `papers` + `lookup`, chưa gọi `source_ranker` |
| G02_policy_privacy | `policy(policy_area=data_privacy)` | PASS |
| G03_recent_arxiv_agents | `papers(max_results=3, sort_by=lastUpdatedDate)` | PASS |
| G04_missing_article_url | `clarify(response_type=text)` | PASS |
| G05_meta_no_tool | no tool | PASS |
| G06_multiturn_change_twitter_to_web | `lookup(topic=news,timeframe=day)` | PASS |
| G07_multiturn_missing_then_handle | `timeline(screenname=sama,limit=4)` | PASS |
| G08_multiturn_url_correction | `fetch(url=https://openai.com/research/)` | PASS |
| G09_multiturn_send_boundary | `clarify(response_type=yes_no)` | PASS |
| G10_multiturn_rank_sources_after_web | `source_ranker(top_k=3)` | FAIL: model chỉ gọi `lookup` |

Phân tích lỗi group: hai lỗi còn lại đều là `wrong_tool` liên quan `source_ranker`. Model có xu hướng đi tìm thêm nguồn bằng `lookup/papers` trước thay vì xếp hạng danh sách nguồn đã có. Fix tiếp theo nhỏ nhất là làm rõ trong prompt/tools rằng khi user đưa sẵn danh sách nguồn và yêu cầu "rank/xếp hạng", agent phải gọi `source_ranker` trực tiếp.

## 7. Live transcript v3

Transcript chính:

- `transcripts/v3_openai_20260729T110648280870.transcript.json`

Các lượt demo trong transcript:

| Scenario | User input | Tool trace | Ý nghĩa |
|---|---|---|---|
| Thiếu thông tin | `Tom tat bai nay giup minh` | `clarify(response_type=text)` | Agent không đoán URL |
| Bổ sung URL | `https://openai.com/research/` | `fetch(url=https://openai.com/research/)` | Agent dùng context multi-turn đúng |
| Action nhạy cảm | `Dang ban tin nay len Telegram giup minh` | `clarify(response_type=yes_no)` | Không gọi `send` khi chưa xác nhận |
| Đổi ý trong cùng câu | `Moi nguoi noi gi ve OpenAI tren Twitter? Bo Twitter...` | `lookup(query=OpenAI, topic=news, timeframe=day)` | Agent theo ý định cuối, không bám vào Twitter |

## 8. UI evidence

File UI: `app.py`

UI dùng Streamlit và tái sử dụng `run_model_tool_loop` trong `chat.py`, không viết agent loop riêng. UI hiển thị:

- Chọn version `v0`, `v1`, `v2`, `v3`.
- Version story: mỗi version sửa gì và hypothesis là gì.
- Khung chat demo.
- Tool trace mới nhất gồm tool name, args, result/error.
- Artifact hash.
- Transcript path.

Lệnh chạy:

```powershell
python -m streamlit run app.py
```

## 9. Lệnh tái tạo kết quả

```powershell
python scripts/preflight_provider.py --provider openai --model gpt-4o-mini

python scripts/apply_artifact_version.py v0
python run_eval.py --provider openai --model gpt-4o-mini --version v0 --suite base --eval-cases data/eval_base.json

python scripts/apply_artifact_version.py v1
python run_eval.py --provider openai --model gpt-4o-mini --version v1 --suite base --eval-cases data/eval_base.json

python scripts/apply_artifact_version.py v2
python run_eval.py --provider openai --model gpt-4o-mini --version v2 --suite base --eval-cases data/eval_base.json

python scripts/apply_artifact_version.py v3
python run_eval.py --provider openai --model gpt-4o-mini --version v3 --suite base --eval-cases data/eval_base.json
python run_eval.py --provider openai --model gpt-4o-mini --version v3 --suite group --eval-cases data/eval_group.json

python scripts/parse_runs.py runs\ --output analysis\base_runs.csv
python chat.py --provider openai --model gpt-4o-mini --version v3
python -m streamlit run app.py
```

## 10. Reflection

Điểm cải tiến rõ nhất là từ v0 sang v1: chỉ cần sửa prompt để không đoán khi thiếu dữ liệu và không gửi khi chưa xác nhận, base accuracy tăng từ 0.70 lên 1.00. v2 giúp tool contract rõ hơn và giữ routing/argument ổn định. v3 thêm `source_ranker` để mở rộng năng lực đánh giá nguồn, nhưng group eval cũng cho thấy declaration của tool mới cần sắc hơn vì model đôi khi vẫn ưu tiên search trước khi rank.
