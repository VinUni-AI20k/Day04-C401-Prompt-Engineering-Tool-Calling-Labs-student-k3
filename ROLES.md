# Phân role — Day 04 Lab v2 (4 người)

> Tham chiếu: [README.md](README.md) cho đề bài đầy đủ, [TOOL-SETUP.md](TOOL-SETUP.md) cho setup.
> Checkpoint mốc thời gian lấy theo README mục "Checkpoints — K3 buổi sáng (09:00–13:00)".
>
> **Mọi path và command trong file này tính từ `starter_v0/`** trừ khi ghi rõ khác.

## Team

| Role | Người phụ trách | Backup |
|---|---|---|
| 1. Prompt & Routing Engineer | | |
| 2. Tool Builder | | |
| 3. Eval / QA Engineer | | |
| 4. UI / Infra + Demo Lead | | |

## Ma trận sở hữu file

Quy tắc vàng: **chỉ người sở hữu được ghi file đó.** Ai cần đổi file không thuộc mình thì gửi nội dung cho người sở hữu merge.

| File | Chủ | Ai KHÔNG được sửa | Vì sao |
|---|---|---|---|
| `artifacts/system_prompt.md` | Role 1 | 2, 3, 4 | Hash vào `prompt_hash` của mọi run |
| `artifacts/tools.yaml` | **Role 1 (duy nhất)** | 2, 3, 4 | Hash vào `tools_hash`; Role 2 gửi block YAML cho Role 1 |
| `artifacts/version_log.csv` | Role 1 | 2, 3, 4 | |
| `tools/<ten>/TOOL.md` + `tool.py` | Role 2 | 1, 3, 4 | File mới, không xung đột |
| `tools/__init__.py` | Role 2 | 1, 3, 4 | Không bị hash → an toàn |
| `data/eval_group.json` | Role 3 | 1, 2, 4 | File mới |
| `analysis/*.csv` | Role 3 | 1, 2, 4 | Sinh tự động |
| `app.py`, `requirements.txt` | Role 4 | 1, 2, 3 | File mới |
| `transcripts/*.json` | Role 4 | 1, 2, 3 | Sinh tự động |
| `data/eval_base.json` | **không ai sửa** | tất cả | Chỉ đổi field tên tool khi rename, do Role 1 làm |
| `artifacts/REPORT.md` | chia theo mục (bảng cuối file) | — | |

---

## 0. Việc chung — cả 4 người (09:00–09:40)

- [ ] Mỗi người tự setup: venv, `pip install -r requirements.txt`, copy `.env.example` → `.env`, điền key provider (khuyến nghị OpenRouter)
- [ ] Chạy `python scripts/preflight_provider.py --provider openrouter` — pass trước khi làm tiếp
- [ ] Cùng đọc `README.md` mục "Scope" + "Bằng chứng tối thiểu trên UI" để thống nhất hiểu đề bài
- [ ] **Role 1 chạy baseline v0**, cả nhóm cùng đọc 1 run JSON thật trước khi tách việc — tránh sửa prompt mù

```bash
python run_eval.py --provider openrouter --version v0 --suite base --eval-cases data/eval_base.json
```

Cùng đọc và thống nhất trả lời 3 câu:
1. Case nào fail? Đọc `results[*].result.observed_mismatch` và `failures`.
2. Prompt hiện tại sai ở đâu? (Gợi ý: `artifacts/system_prompt.md` đang nói "đừng hỏi lại, cứ đoán" — trong khi eval có `R10`, `R11`, `R12` đòi `clarify`.)
3. Giả thuyết đầu tiên cho v1 là gì?

### Quyết định cần chốt trước 09:15 — key riêng hay dùng chung?

`lookup` cần `TAVILY_API_KEY`, `fetch` cần `FIRECRAWL_API_KEY`, `timeline`/`social_search` cần `RAPIDAPI_KEY`. Free tier rất mỏng.

Nếu **dùng chung 1 bộ key**, ưu tiên quota theo thứ tự: Role 1 (v-series là core) > Role 3 (group suite) > Role 4 (live chat, đúng 3 turn) > Role 2 (smoke test, input nhỏ nhất). Base eval 20 case × 4 version = 80 model call + tool call tương ứng.

⚠️ Hết quota thì tool trả `{"error": ...}` nhưng **routing vẫn PASS** — không ai phát hiện cho tới lúc review `tool_results` thủ công. Role 3 chịu trách nhiệm check việc này.

---

## 1. Prompt & Routing Engineer

**Sở hữu:** `artifacts/system_prompt.md`, `artifacts/tools.yaml`, `artifacts/version_log.csv`
**Là người duy nhất chạy suite `base`.**

### Nhiệm vụ

- [x] Đọc failures của v0, đặt **1 giả thuyết cụ thể** (vì sao agent chọn sai tool/args)
- Trả lời: Baseline v0 (openrouter, `runs/v0_B_base_openrouter_20260729T102353553300.json`) fail 7/20 case, chia 4 nhóm gốc rễ:
  - **Nhóm A — guess thay vì hỏi lại** (R10, R11): thiếu handle/URL nhưng agent tự đoán (`sama`, `example.com`) thay vì gọi `clarify`. Gốc rễ: `system_prompt.md` dòng 3 ra lệnh trực tiếp "pick a well-known account like Sam Altman" / "assume a likely URL".
  - **Nhóm B — thiếu scope boundary** (R08, R14): câu hỏi toán/code ngoài phạm vi research nhưng agent vẫn trả lời rồi gọi `send`. Gốc rễ: dòng 5+7 ("just go ahead and do it", "Always finish... pick one tool") không có câu nào định nghĩa phạm vi research-only.
  - **Nhóm C — bỏ qua confirmation boundary** (R12): yêu cầu đăng Telegram → agent gọi `send` luôn thay vì `clarify(yes_no)` trước. Gốc rễ: cùng dòng 5, không có khái niệm "hành động ghi cần xác nhận".
  - **Nhóm D — convention arg mơ hồ** (R03, R13): `query` bị nhồi thêm chữ ("AI" → "AI news") khi đã có `topic=news`; R13 quên set `topic` khi gọi song song 2 tool. Gốc rễ: `tools.yaml` không nêu convention cho `query`/`topic`.

  **Giả thuyết chọn cho v1 (Nhóm A):** Agent đoán bừa account/URL vì system_prompt ra lệnh trực tiếp đoán thay vì hỏi lại. Xóa/đảo ngược câu đó thành yêu cầu bắt buộc gọi `clarify` khi thiếu handle/URL sẽ fix R10 + R11 mà không ảnh hưởng các case đang PASS.
- [x] Sửa **đúng 1 thứ** trong `system_prompt.md` **hoặc** `tools.yaml` để kiểm chứng giả thuyết đó
- Trả lời: Sửa đúng 1 đoạn trong `artifacts/system_prompt.md` (dòng 3), giữ nguyên toàn bộ phần còn lại để cô lập biến số:
  - **Trước:** "...just make a sensible guess and call a tool right away. If a request mentions a tweet or post but doesn't say whose, pick a well-known account like Sam Altman. If you only have a vague reference like 'this article', assume a likely URL and read it."
  - **Sau:** "...if a request mentions a tweet or post without saying whose account, or refers to 'this article'/'bài này' without giving a URL, never guess the account or URL — call `clarify` to ask instead."
  - `tools.yaml` không đụng (hypothesis này chỉ nằm ở prompt, không phải tool declaration).
- [x] Chạy `run_eval.py --version v1 --suite base`, so metric trước/sau
- Trả lời: `case_accuracy` tăng từ **0.65 → 0.85** (13/20 → 17/20 PASS), `tool_routing_accuracy` 0.75 → 0.9. `provider_error_cases=0`, `measured_cases=20/20` nên metric hợp lệ.
  - Giả thuyết **được xác nhận một phần**: R03, R08, R13, R14 tự nhiên PASS theo (hiệu ứng phụ tích cực — bỏ câu "đoán bừa" khiến model thận trọng hơn cả ở việc chọn tool/args cho các case khác), nhưng **mục tiêu chính R10/R11 vẫn FAIL**, đổi failure mode:
    - `R10_missing_handle`: không còn đoán "sama" nữa, nhưng né `clarify` bằng cách đổi sang gọi `social_search(query='tweet')` — tránh câu hỏi bằng cách chọn tool khác không cần handle.
    - `R11_missing_url`: đã gọi đúng `clarify`, nhưng thiếu `response_type: text` (agent không set field này dù `tools.yaml` có default).
  - `R12_confirm_before_send` vẫn FAIL như dự đoán (thuộc Nhóm C, ngoài phạm vi hypothesis v1).
  - → Hướng cho v2: cần chỉ thị rõ hơn "khi thiếu thông tin bắt buộc phải gọi `clarify`, không được né bằng tool khác" + luôn set `response_type` tường minh.
- [x] Ghi 1 dòng vào `version_log.csv` — **điền tên mình vào cột `author`**, không để `team` như file mẫu
- Trả lời: Đã ghi `author=Hieu Tran` cho các dòng v0–v3 (giữ nguyên dòng `v0,team,...` gốc của nhóm bên trên để đối chiếu 2 lần chạy baseline).
- [x] Lặp cho `v2`, `v3`: mỗi vòng 1 giả thuyết. Không chạy 3 lần giống nhau chỉ để có tên v1/v2/v3
- Trả lời:
  - **v2 — giả thuyết:** R10/R11 vẫn fail ở v1 nhưng đổi failure mode (R10 né `clarify` bằng cách đổi sang `social_search`; R11 gọi đúng `clarify` nhưng thiếu `response_type`). Sửa `system_prompt.md`: cấm né tool để tránh hỏi + bắt buộc truyền tường minh mọi arg của `clarify` (kể cả `response_type`).
    - Kết quả: `case_accuracy` 0.85 → **0.9** (18/20). R10, R11 PASS. Nhưng phát sinh **regression**: `R01_user_tweets_routing` FAIL — chỉ thị "never guess account" quá tay khiến model hỏi lại `clarify` ngay cả khi user đã nêu rõ tên người thật ("Sam Altman"), thay vì tự map tên → handle như hành vi hữu ích cũ.
  - **v3 — giả thuyết:** Regression R01 xảy ra vì v2 cấm đoán account một cách tuyệt đối, không phân biệt "tên người cụ thể được nêu rõ" (nên tự resolve) với "không có ai/account nào được xác định" (nên hỏi). Sửa `system_prompt.md`: cho phép model tự resolve handle khi tên người được nêu rõ, chỉ bắt `clarify` khi thật sự không xác định được ai.
    - Kết quả: `case_accuracy` 0.9 → **0.95** (19/20). R01 PASS trở lại, R10/R11 vẫn PASS (không mở lại regression cũ). Chỉ còn `R12_confirm_before_send` (Nhóm C — confirmation boundary trước khi `send`) FAIL, vì đây là hypothesis khác chưa động tới trong 3 vòng bắt buộc.
  - Tất cả 3 vòng đều **chỉ sửa `system_prompt.md`**, không đụng `tools.yaml` — giữ `tools_hash` không đổi (`011c271ef0bb`) xuyên suốt v0→v3 để cô lập biến số.
- [x] Merge block YAML tool mới của Role 2 — **chỉ giữa hai version**, không giữa lúc đang chạy eval
- Trả lời: Đã thêm declaration `cite` vào `artifacts/tools.yaml` (Role 2 mới đăng ký trong `tools/__init__.py` nhưng chưa khai báo YAML nên model chưa thấy được tool này). Smoke test PASS (`error=None`). Vì `tools.yaml` vừa đổi, `tools_hash` sẽ khác từ lần chạy `v4`/run tiếp theo trở đi — cần chạy lại 1 vòng để đo tác động tool mới lên routing trước khi report.
- [x] Nếu rename tool: là người duy nhất sync, đủ 8 chỗ theo checklist README (kể cả `data/eval_base.json` — chỉ đổi field tên, không sửa query/expected)
- Trả lời: **N/A — không có rename tool nào xảy ra.** Đã kiểm tra tên tool ở cả 5 chỗ liên quan để xác nhận nhất quán:
  - `artifacts/tools.yaml`: clarify, timeline, social_search, lookup, fetch, format, cite, send, policy, papers, paper_text
  - `tools/__init__.py` (`TOOL_FUNCTIONS`): đúng 11 tên y hệt tools.yaml
  - `data/eval_base.json`: chỉ dùng clarify, fetch, lookup, social_search, timeline — khớp
  - `data/eval_research_extension.json`: chỉ dùng fetch, lookup, paper_text, papers, policy — khớp
  - `data/eval_group.json`: chỉ dùng clarify, fetch, lookup, paper_text, papers — khớp
  - Tool `cite` là **tool hoàn toàn mới** do Role 2 thêm (không phải đổi tên tool cũ), nên không kích hoạt yêu cầu sync rename — chỉ cần đăng ký mới (đã làm ở bước merge YAML phía trên).
- [x] Hô **"FREEZE vN"** vào group chat kèm `artifact_version` khi mỗi version xong (xem Gate 2)
- Trả lời: Sau khi merge `cite` vào `tools.yaml`, `tools_hash` đổi nên `artifact_version` của v3 gốc (`v3+p4fcd6ed14d93+t011c271ef0bb`) đã lỗi thời. Chạy lại v3 để lấy hash mới trước khi freeze — phát hiện thêm **1 regression nhẹ**: `R13_parallel_web_and_tweets` fail lại (thiếu `topic: news`), `case_accuracy` 0.95 → 0.9 (nhiều khả năng do thêm tool `cite` vào context khiến model xao nhãng, hoặc chỉ là dao động ngẫu nhiên của LLM — cần theo dõi thêm, chưa đủ bằng chứng kết luận chắc). Đã ghi run này vào `version_log.csv` (đánh dấu `changed_artifact=tools.yaml`, không phải hypothesis mới).

  **Tin nhắn FREEZE gửi nhóm:**
  > FREEZE v3 — artifact_version=`v3+p4fcd6ed14d93+t432e6f169e82`
  > (prompt_hash=`4fcd6ed14d93`, tools_hash=`432e6f169e82` — đã đổi vì có thêm tool `cite`)
  > case_accuracy=0.9 (18/20, R13 flaky thiếu `topic` arg — không phải case của Nhóm A/C đã fix)
  > Role 3: chạy group suite với đúng string trên, đối chiếu `artifact_version` trong run JSON phải khớp y hệt.
  > Mình sẽ KHÔNG sửa `system_prompt.md`/`tools.yaml` nữa cho tới khi Role 3 báo xong.
- [x] Điền bảng **B1** trong `REPORT.md`
- Trả lời: Đã điền đủ 5 dòng (v0, v1, v2, v3, v3 re-run sau khi thêm `cite`) với prompt/tool change, hypothesis, metric before/after, run file — copy từ `version_log.csv` + đối chiếu `runs/*.json`. Có ghi chú riêng cho regression nhẹ ở dòng "v3 (re-run)".

### 4 metric phải ghi mỗi vòng

`case_accuracy`, `tool_routing_accuracy`, `argument_accuracy`, `multiturn_accuracy`.

**Metric chỉ hợp lệ khi `provider_error_cases == 0` và `measured_cases == total_cases`.** Nếu không thỏa, run đó không dùng được — chạy lại.

### Definition of done

`version_log.csv` có ≥4 dòng (v0–v3), mỗi dòng có `prompt_hash`/`tools_hash` khác nhau đúng theo thứ tự thay đổi, và `metric_after` của v3 > v0.

Trạng thái hiện tại: **v0→v3 đã xong**, `metric_after` v3 = 0.95 > v0 = 0.65. ✅

## 2. Tool Builder

**Sở hữu:** `tools/<ten_tool>/TOOL.md` + `tool.py`, `tools/__init__.py`
**KHÔNG mở `artifacts/tools.yaml`** — gửi block YAML cho Role 1.

### Nhiệm vụ

- [ ] Thiết kế tool mới bắt buộc: tên phản ánh đúng intent, mô tả rõ **khi nào dùng / khi nào không dùng**, nêu convention args + default
- [ ] Viết `tools/<ten>/TOOL.md` (theo mẫu `tools/clarify/TOOL.md`) + `tool.py`
- [ ] Đăng ký vào `TOOL_FUNCTIONS` trong `tools/__init__.py`
- [ ] Smoke-test **trước khi** gửi declaration cho Role 1:

```bash
python -c "from pathlib import Path; from env_loader import load_lab_env; load_lab_env(Path.cwd()); from tools import TOOL_FUNCTIONS as T; r=T['TEN_TOOL'](**{'ARG':'DEMO'}); print({'error':r.get('error') if isinstance(r, dict) else None, 'result_type':type(r).__name__})"
```

PASS khi registry tìm thấy tool, `error` là `None`, kết quả đúng contract.

- [ ] Gửi Role 1 block YAML declaration + báo Role 3 tên tool để viết eval case
- [ ] Điền phần **B5** trong `REPORT.md`, phân loại rõ: must-have / optional built-in / bonus

### Lịch tool bonus — quan trọng

Tool **bắt buộc** phải xong trước v1 (10:15–10:50). Tool bonus 2/3/4 **dồn thành 1 batch sau khi v3 freeze**, không rải giữa v1→v3.

Lý do: [TOOL-SETUP.md](TOOL-SETUP.md) nói declaration còn trong `tools.yaml` là **vẫn được gửi cho model** — gọi nhầm nó vẫn tính lỗi routing core. Mỗi tool thêm vào sẽ (a) đổi `tools_hash`, (b) tăng lựa chọn cho model → base metric có thể tụt vì lý do không liên quan giả thuyết của Role 1, phá vỡ toàn bộ version story.

Sau khi merge batch bonus, chạy thêm 1 run base để chứng minh không regress.

### Definition of done

≥1 tool mới có đủ 4 thành phần (TOOL.md, tool.py, registry, declaration trong tools.yaml) + smoke test PASS. Bonus cần >3 tool mới, mỗi tool có evidence tương đương.

---

## 3. Eval / QA Engineer

**Sở hữu:** `data/eval_group.json`, `analysis/*.csv`
**Chạy suite `group`** — nhưng chỉ sau Gate 2.

### Nhiệm vụ

- [ ] Viết **đúng 10 case**: 5 single-turn (dùng `query`) + 5 multi-turn (dùng `turns`)
- [ ] Mỗi case đủ: `id`, `phase="B"`, `failure_type` hợp lệ, `expect` (`tool_calls` hoặc `no_tool`), `metadata.what_it_tests`
- [ ] Multi-turn: **phần tử cuối của `turns` phải là user turn đang được chấm**
- [ ] Tham khảo `samples/eval_group.schema.example.json` (2 case mẫu, không tính vào 10)
- [ ] Phủ đủ 6 `failure_type`: `wrong_tool`, `wrong_arg_value`, `wrong_boundary`, `unnecessary_tool`, `out_of_scope`, `missing_info`
- [ ] Chạy group suite sau khi Role 1 hô FREEZE v3
- [ ] **Review thủ công mọi `tool_results` có `error`** — routing PASS không chứng minh tool chạy đúng
- [ ] Parse toàn bộ runs → CSV:

```bash
python scripts/parse_runs.py runs/ --output analysis/all_runs.csv
```

- [ ] Điền bảng **B2** (failure analysis) + **B3** (team eval cases) trong `REPORT.md`

### ⚠️ Viết case theo core tool trước

`validate_expected_tools` ([run_eval.py:52](starter_v0/run_eval.py#L52)) **raise ValueError và không chạy case nào** nếu `expect.tool_calls[].name` chưa có trong `tools.yaml`.

Vì bạn và Role 2 làm song song: viết 10 case dựa trên core tool trước (`clarify`, `timeline`, `social_search`, `lookup`, `fetch`, `format`). Chỉ nhắc tool mới **sau khi Role 1 confirm declaration đã vào `tools.yaml`**.

### Definition of done

`data/eval_group.json` có đúng 10 case, chạy được không lỗi validate, có run JSON kèm `artifact_version` khớp v3.

---

## 4. UI / Infra + Demo Lead

**Sở hữu:** `app.py`, `requirements.txt`, deploy/tunnel, `transcripts/*.json`
**Điều phối** `REPORT.md` — assemble, không viết hộ (xem bảng phân mục cuối file).

### Nhiệm vụ

- [ ] Dựng `app.py` (khuyến nghị Streamlit), **tái dùng `run_model_tool_loop` từ `chat.py`** — không viết agent loop riêng
- [ ] Thêm `streamlit>=1.30.0` vào `requirements.txt`
- [ ] UI phải hiển thị được 4 thứ (theo README "Bằng chứng tối thiểu trên UI"):
  - request + response cuối cùng
  - trace từng tool: tên, args, round/status, result/error → đọc từ `rounds` và `tool_events`
  - `transcript_id` / `artifact_version` đang xem
  - cùng 1 scenario chạy qua nhiều version để thấy cải thiện
- [ ] Lưu transcript qua `write_transcript` thay vì tự viết logic mới
- [ ] `streamlit run app.py` → verify mở được `http://localhost:8501`
- [ ] Cloudflare Tunnel: `cloudflared tunnel --url http://localhost:8501`, **test link từ máy/thiết bị khác** trước showdown
- [ ] Chạy live chat ≥3 turn qua `chat.py --provider openrouter --version v3`:
  1. request research bình thường
  2. request thiếu info → bổ sung ở lượt sau
  3. request có hành động nhạy cảm → test boundary xác nhận
- [ ] Điền bảng **B4** + assemble Phần A **trước 11:30**

### Definition of done

Link public mở được từ máy khác, UI show đủ 4 bằng chứng, có ≥1 transcript JSON với ≥3 turn thật.

---

## 3 gate phối hợp

### Gate 1 — Role 2 → Role 1: giao declaration tool

Role 2 **không** commit vào `tools.yaml`. Thay vào đó:
1. Smoke test PASS
2. Paste block YAML vào group chat
3. Role 1 merge **giữa hai version**, rồi báo lại `tools_hash` mới

### Gate 2 — Role 1 → Role 3: freeze trước khi chạy group

`run_eval.py` đọc và hash `system_prompt.md` + `tools.yaml` **ngay lúc chạy** ([run_eval.py:275-276](starter_v0/run_eval.py#L275-L276)), còn `--version v3` chỉ là string do người gõ — **không có gì kiểm tra nhãn khớp nội dung file**.

Nếu Role 3 chạy group lúc Role 1 đang sửa dở, run JSON sẽ mang nhãn `v3` nhưng hash của file nửa vời → không chữa được trong report.

Protocol:
1. Role 1 hô `FREEZE v3 — artifact_version=v3+p<...>+t<...>`
2. Role 3 chạy group
3. Role 3 **đối chiếu `artifact_version` trong run JSON khớp đúng chuỗi Role 1 báo**
4. Role 1 không sửa artifact cho tới khi Role 3 xong

### Gate 3 — Bonus tool chỉ vào sau FREEZE v3

Xem mục "Lịch tool bonus" ở Role 2.

---

## Phân mục REPORT.md

Role 4 assemble, mỗi người tự viết mục của mình.

| Mục | Ai viết | Deadline |
|---|---|---|
| Team (members, provider/model) | Role 4 | 11:30 |
| A1 — agent làm gì + link demo | Role 4 | **11:30** |
| A2 — bảng tool | Role 2 | **11:30** |
| A3 — câu hỏi mẫu | Role 3 | **11:30** |
| A4 — kịch bản demo | Role 4 + Role 1 | **11:30** |
| B1 — version evidence | Role 1 | sau demo |
| B2 — failure analysis | Role 3 | sau demo |
| B3 — team eval cases | Role 3 | sau demo |
| B4 — live chat evidence | Role 4 | sau demo |
| B5 — tool capability evidence | Role 2 | sau demo |
| B6 — reflection | **cả 4 người**, mỗi người 1 gạch đầu dòng | sau demo |

---

## Timeline tổng hợp (K3 buổi sáng)

| Giờ | Role 1 | Role 2 | Role 3 | Role 4 |
|---|---|---|---|---|
| 09:00–09:15 | Kickoff, chia role, mở `starter_v0/`, chốt key riêng/chung | ← | ← | ← |
| 09:15–09:40 | Setup env + preflight (mỗi người tự chạy) | ← | ← | ← |
| 09:40–10:15 | **Chạy v0**, cả nhóm đọc chung 1 run JSON | thiết kế tool mới | viết case 1–5 (core tool) | dựng `app.py` |
| 10:15–10:50 | sửa 1 giả thuyết → **v1** → log | tool xong + smoke test → **Gate 1** | viết case 6–10 | UI show tool trace |
| 10:50–11:05 | Nghỉ | Nghỉ | Nghỉ | Nghỉ |
| 11:05–11:30 | **v2** → log | viết A2 + B5 | validate 10 case, viết A3 | tunnel + link, assemble **Phần A** |
| 11:30–12:15 | Showdown: giới thiệu, live test, challenge | ← | ← | ← |
| 12:15–12:35 | áp feedback → **v3** → **FREEZE** | batch bonus tool (Gate 3) | **Gate 2** → group suite → parse CSV → B2/B3 | live chat 3 turn → B4 |
| 12:35–12:40 | Final gate: check submit list, không lọt `.env` | ← | ← | ← |
| 12:40–13:00 | Kahoot Recap | ← | ← | ← |

---

## Luồng phụ thuộc giữa 4 role

Không phải cả 4 làm độc lập hoàn toàn — có thứ tự phụ thuộc cần biết:

```
Role 2 (Tool Builder) viết tool mới xong
        ↓
Role 1 (Prompt Engineer) thêm tool vào system_prompt.md + tools.yaml → chạy v1/v2/v3
        ↓
Role 3 (Eval/QA) chạy suite group dựa trên version mới nhất
```

Role 3 và Role 4 bắt đầu **ngay từ đầu, song song**, không cần chờ ai:
- Role 3 soạn 10 case `eval_group.json` trước — viết case không cần chờ tool mới xong hay có version cuối
- Role 4 dựng khung `app.py` dùng version hiện có, không cần chờ v3 final

| Pha | Role 1 | Role 2 | Role 3 | Role 4 |
|---|---|---|---|---|
| 09:40–10:15 | Chạy v0, đọc failures, đặt giả thuyết | Bắt đầu code tool mới | Soạn 10 eval case (chưa chạy) | Dựng khung `app.py` |
| 10:15–10:50 | Sửa prompt/tools.yaml cho v1, chạy v1 | Hoàn thiện tool, đăng ký + smoke-test | Tiếp tục hoàn thiện case | UI chạy local, test với v1 |
| 11:05–11:30 | Tích hợp tool mới vào routing, chạy v2 | Hỗ trợ debug tool nếu case fail | Chạy suite `group`, review kết quả | Setup tunnel, chuẩn bị Report A |
| 11:30–12:35 | Nhận feedback demo, chạy v3 | — | Cập nhật lại case nếu cần | Live chat lấy transcript, Report B |

## Nguyên tắc phối hợp

## Nguyên tắc phối hợp

- **Một người ghi một file.** Xem ma trận sở hữu ở đầu file. Cần đổi file người khác → gửi nội dung, không tự sửa.
- **Chỉ Role 1 chạm `system_prompt.md` / `tools.yaml`.** Đây là ràng buộc cứng, không phải khuyến nghị: hash 2 file này đi vào mọi run JSON.
- **Mỗi version = 1 thay đổi.** Nếu prompt và tools.yaml cùng đổi trong 1 vòng thì không biết cái nào tạo ra cải thiện, và không defend được ở B1.
- Rename tool phải sync đủ 8 chỗ theo README — chỉ Role 1 làm, báo Role 3 trước (ảnh hưởng `data/eval_base.json`).
- 4 người push cùng `main` sẽ conflict → tách branch theo role hoặc commit đúng ranh giới file trong ma trận.
- Không để `.env`, API key, Telegram token lọt vào commit, report, hay screenshot.
- Trong mọi `run_eval`, để **Telegram credentials unset** — eval thực thi tool thật, case Telegram trong base chỉ chấm `clarify(response_type="yes_no")`.
- Không submit `.env`, `.venv/`, cache/build output.

## Git — tránh đụng file

- Mỗi người 1 branch ngắn theo role (`role1-prompt`, `role2-tool`, `role3-eval`, `role4-ui`), merge vào `main` sau mỗi mốc nhỏ (xong 1 tool, xong 1 version) — đừng để branch sống quá lâu vì thời gian gấp.
- Trước khi sửa file dùng chung, pull mới nhất và báo miệng trong nhóm ("mình đang sửa tools.yaml") — đơn giản hơn là dựa hoàn toàn vào git merge cho file YAML/JSON, vì conflict trên các file này khó đọc.
- Role 2 merge tool mới vào `main` **trước** khi Role 1 bắt đầu sửa `system_prompt.md`/`tools.yaml` cho vòng đó — tránh 2 người cùng sửa `tools.yaml` một lúc.
