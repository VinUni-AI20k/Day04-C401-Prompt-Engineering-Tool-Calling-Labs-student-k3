# Phân role — Day 04 Lab v2 (4 người)

> Tham chiếu: [README.md](README.md) cho đề bài đầy đủ, [TOOL-SETUP.md](TOOL-SETUP.md) cho setup.
> Checkpoint mốc thời gian lấy theo README mục "Checkpoints — K3 buổi sáng (09:00–13:00)".

## Team

| Role | Người phụ trách | Backup |
|---|---|---|
| 1. Prompt & Routing Engineer | | |
| 2. Tool Builder | | |
| 3. Eval / QA Engineer | | |
| 4. UI / Infra + Demo Lead | | |

---

## 0. Việc chung — cả 4 người (09:00–09:40)

- [ ] Mỗi người tự setup: venv, `pip install -r requirements.txt`, copy `.env.example` → `.env`, điền key provider (khuyến nghị OpenRouter)
- [ ] Chạy `python scripts/preflight_provider.py --provider openrouter` — pass trước khi làm tiếp
- [ ] Cùng đọc `README.md` mục "Scope" + "Bằng chứng tối thiểu trên UI" để thống nhất hiểu đề bài
- [ ] Chạy chung baseline `v0`, cùng đọc 1 run JSON thật (`results[*].result.failures`, `observed_mismatch`) trước khi tách việc — tránh sửa prompt mù

```bash
python run_eval.py --provider openrouter --version v0 --suite base --eval-cases data/eval_base.json
```

---

## 1. Prompt & Routing Engineer

**Sở hữu:** `artifacts/system_prompt.md`, `artifacts/tools.yaml`, `artifacts/version_log.csv`

- [ ] Đọc failures của v0, đặt 1 giả thuyết cụ thể (vì sao agent chọn sai tool/args)
- [ ] Sửa đúng 1 thứ trong `system_prompt.md` hoặc `tools.yaml` để kiểm chứng giả thuyết
- [ ] Chạy lại `run_eval.py --version v1`, so metric trước/sau, ghi vào `version_log.csv`
- [ ] Lặp lại cho `v2`, `v3` (mỗi vòng 1 giả thuyết, không copy-paste 3 lần giống nhau)
- [ ] Nếu Tool Builder rename tool: là người duy nhất merge thay đổi tên để tránh xung đột, sync đủ 8 chỗ theo checklist trong README mục "Thiết kế tool cũng là một phần của prompt engineering"
- [ ] Điền bảng B1 (Version evidence) trong `artifacts/REPORT.md`

## 2. Tool Builder

**Sở hữu:** `tools/<ten_tool>/`, `tools/__init__.py`, phần tool mới trong `artifacts/tools.yaml`

- [ ] Thiết kế tool mới bắt buộc: tên phản ánh đúng intent, mô tả rõ khi nào dùng/không dùng
- [ ] Viết `tools/<ten_tool>/TOOL.md` (theo mẫu `tools/clarify/TOOL.md`) + `tool.py`
- [ ] Đăng ký vào `TOOL_FUNCTIONS` trong `tools/__init__.py` + thêm declaration vào `artifacts/tools.yaml`
- [ ] Smoke-test bằng lệnh trong `TOOL-SETUP.md` mục "Core smoke test cho tool mới bắt buộc" — PASS khi `error` là `None`
- [ ] Nếu nhắm bonus: lặp lại cho tool 2, 3, 4 (>3 tool mới mới tính bonus)
- [ ] Điền phần B5 (Tool capability evidence) trong `artifacts/REPORT.md`

## 3. Eval / QA Engineer

**Sở hữu:** `data/eval_group.json`, `analysis/*.csv`

- [ ] Viết đúng 10 case vào `data/eval_group.json`: 5 single-turn (`query`) + 5 multi-turn (`turns`)
- [ ] Mỗi case có đủ: `id`, `phase="B"`, `failure_type` hợp lệ, `expect` (`tool_calls` hoặc `no_tool`), `metadata.what_it_tests`
- [ ] Tham khảo schema mẫu: `samples/eval_group.schema.example.json` (không tính vào 10 case)
- [ ] Chạy suite `group` sau khi có v3:
  ```bash
  python run_eval.py --provider openrouter --version v3 --suite group --eval-cases data/eval_group.json
  ```
- [ ] Parse toàn bộ `runs/` → `analysis/*.csv` bằng `scripts/parse_runs.py`
- [ ] Điền bảng B2 (Failure analysis) + B3 (Team eval cases) trong `artifacts/REPORT.md`

## 4. UI / Infra + Demo Lead

**Sở hữu:** `app.py`, deploy/tunnel, `transcripts/*.transcript.json`, điều phối `artifacts/REPORT.md`

- [ ] Dựng `app.py` (khuyến nghị Streamlit), tái dùng `run_model_tool_loop` từ `chat.py` — không viết agent loop riêng
- [ ] Hiển thị: request/response cuối, trace từng tool (tên, args, round/status, result/error), version/artifact đang xem, lưu transcript
- [ ] Chạy `streamlit run app.py`, verify mở được `http://localhost:8501`
- [ ] Setup Cloudflare Tunnel (`cloudflared tunnel --url http://localhost:8501`), test link từ máy/thiết bị khác
- [ ] Chạy live chat qua `chat.py` với ít nhất 3 turn: 1 request bình thường, 1 request thiếu info rồi bổ sung, 1 request hành động nhạy cảm (test boundary hỏi lại/xác nhận)
- [ ] Điều phối cả nhóm hoàn thành Phần A của `REPORT.md` **trước 11:30** (agent làm gì, link demo, tool list, câu hỏi mẫu, kịch bản demo)
- [ ] Điền bảng B4 (Live chat evidence) trong `artifacts/REPORT.md`

---

## Timeline tổng hợp (K3 buổi sáng)

| Giờ | Việc | Ai chủ trì |
|---|---|---|
| 09:00–09:15 | Kickoff, chia role, mở `starter_v0/` | Cả nhóm |
| 09:15–09:40 | Setup env, keys, preflight | Cả nhóm |
| 09:40–10:15 | Baseline v0, đọc failed trace, dựng UI local, ghi 4 metric | Cả nhóm (Role 4 dẫn dắt phần UI) |
| 10:15–10:50 | Sửa giả thuyết v1, hoàn thiện tool mới | Role 1 + Role 2 |
| 10:50–11:05 | Nghỉ | — |
| 11:05–11:30 | 10 eval case, evidence v2, 3 kịch bản demo, Report A, rehearsal | Role 3 dẫn dắt eval; Role 4 dẫn dắt Report A |
| 11:30–12:15 | Showdown: giới thiệu, live test, challenge | Cả nhóm |
| 12:15–12:35 | Áp dụng feedback, chạy v3, hoàn thiện Report B | Cả nhóm |
| 12:35–12:40 | Final gate, chuẩn bị nộp `starter_v0/` | Cả nhóm |
| 12:40–13:00 | Kahoot Recap | Cả nhóm |

## Nguyên tắc phối hợp

- Mỗi vòng tối ưu (v1/v2/v3) chỉ 1 người (Role 1) sửa `system_prompt.md`/`tools.yaml` tại 1 thời điểm để tránh conflict.
- Rename tool phải sync đủ 8 chỗ liệt kê trong README — không tự ý đổi tên khi chưa báo Role 1 và Role 3 (ảnh hưởng `data/eval_base.json`, `data/eval_research_extension.json`).
- Không để `.env`, API key, hoặc Telegram token lọt vào commit, report, hay screenshot.
- Trong mọi `run_eval`, để Telegram credentials unset.
