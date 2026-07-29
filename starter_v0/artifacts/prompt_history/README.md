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
| v1 | ❌ **mất** (`894e2209cbb3`) | ✅ `011c271ef0bb` |
| v2 | ❌ **mất** (`9ccb2c6215e7`) | ✅ `011c271ef0bb` |
| v3 | ✅ `4fcd6ed14d93` | ✅ `011c271ef0bb` |
| v4 | ✅ `4fcd6ed14d93` | ✅ `ba2fb8d9b1c1` |
| v5 | ✅ `4fcd6ed14d93` | ✅ `432e6f169e82` |

Mọi file trong folder này đã được verify: `sha256(file)[:12]` khớp đúng hash
tương ứng trong `version_log.csv`.

## Vì sao v1 và v2 mất

Role 1 sửa `system_prompt.md` tại chỗ ba lần (v1 → v2 → v3) nhưng chỉ commit
**một lần sau khi chạy xong cả chuỗi**. Git chỉ giữ được bản đầu (starter) và
bản cuối (v3). Hai bản trung gian không nằm trong bất kỳ commit nào.

Run JSON của v1/v2 vẫn là bằng chứng hợp lệ — hash `894e2209cbb3` và
`9ccb2c6215e7` được tính từ file thật lúc chạy, chứng minh mỗi vòng dùng một
prompt khác nhau. Chỉ không chiếu lại được nội dung.

**Không tái tạo rồi coi như bản gốc.** Text viết lại sẽ không hash-match, và
người chấm so hash là phát hiện ngay. Nếu cần tái tạo, đặt tên
`system_prompt.v1.RECONSTRUCTED.md` và nói rõ trong report.

## Quy trình từ v6 trở đi

Chạy **trước** mỗi lần `run_eval.py`:

```bash
python scripts/snapshot_artifacts.py v6
```

Rồi mới chạy eval. Script copy cả hai artifact vào folder này và in hash để
đối chiếu với `artifact_version` mà eval in ra.
