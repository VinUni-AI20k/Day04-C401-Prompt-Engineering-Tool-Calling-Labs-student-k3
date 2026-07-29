# Snapshot artifact theo version

`artifacts/system_prompt.md` và `artifacts/tools.yaml` là **file bị ghi đè** mỗi
vòng tối ưu. `versioning.py` chỉ hash nội dung file tại thời điểm chạy và lưu
`prompt_hash` / `tools_hash` vào run JSON — **không lưu nội dung**.

Nghĩa là nếu không commit trước mỗi run thì nội dung artifact của vòng đó mất
vĩnh viễn, chỉ còn hash chứng minh "file đã từng khác".

Folder này lưu snapshot đã đối chiếu hash với `version_log.csv`.

## Trạng thái

| Version | `system_prompt.md` | `tools.yaml` |
|---|---|---|
| v0 | ✅ `f0c107a9d7a1` | ✅ `011c271ef0bb` |
| v1 | ✅ `894e2209cbb3` | ✅ `011c271ef0bb` |
| v2 | ✅ `9ccb2c6215e7` | ✅ `011c271ef0bb` |
| v3 | ✅ `4fcd6ed14d93` | ✅ `011c271ef0bb` |
| v4 | ✅ `4fcd6ed14d93` | ✅ `ba2fb8d9b1c1` |
| v5 | ✅ `4fcd6ed14d93` | ✅ `432e6f169e82` |

Mọi file trong folder này đã được verify: `sha256(file)[:12]` khớp đúng hash
tương ứng trong `version_log.csv`.

## v1 và v2 đã khôi phục được

Ban đầu hai bản này mất: Role 1 sửa `system_prompt.md` tại chỗ ba lần nhưng chỉ
commit một lần sau cả chuỗi, nên git chỉ giữ bản đầu và bản cuối.

Sau đó Role 1 khôi phục toàn văn v1/v2 vào `artifacts/PROMPT_HISTORY.md`, và
text đó đã được **verify bằng hash**: `sha256(v1)[:12] = 894e2209cbb3` và
`sha256(v2)[:12] = 9ccb2c6215e7`, khớp đúng `prompt_hash` trong
`version_log.csv`. Đây là khôi phục có bằng chứng, không phải tái tạo mơ hồ.

## Lưu ý: có hai dòng v3

`version_log.csv` có hai run nhãn v3 với `tools_hash` khác nhau:

- `011c271ef0bb` — trước khi merge `cite`, `case_accuracy = 0.95`
- `432e6f169e82` — sau khi merge `cite`, `case_accuracy = 0.90`

`tools.v3.yaml` giữ bản **gốc** (`011c271ef0bb`) để reproduce đúng run 0.95.
Cấu hình của run thứ hai giống hệt v5 nên đã được lưu ở `tools.v5.yaml`.

## Quy trình từ v6 trở đi

Chạy **trước** mỗi lần `run_eval.py`:

```bash
python scripts/snapshot_artifacts.py v6
```

Rồi mới chạy eval. Script copy cả hai artifact vào folder này và in hash để
đối chiếu với `artifact_version` mà eval in ra.
