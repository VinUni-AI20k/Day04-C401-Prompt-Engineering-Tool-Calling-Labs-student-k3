# Day 04 Lab v2 Report — Research Agent

> File này gồm 2 phần, deadline khác nhau:
> - **PHẦN A — Giới thiệu agent**: ngắn gọn 1 trang để team khác hiểu nhanh agent có tool gì, làm được gì, thử bằng câu hỏi nào. Xong trước 11:30 để làm tài liệu phụ trợ khi demo.
> - **PHẦN B — Chi tiết / Bằng chứng**: bảng đầy đủ (v0–v3, failure, eval, chat) dựa trên log thật. Có thể hoàn thiện sau buổi debate để nộp bài.

## Team

- Team: Medical Appointment Agent
- Members: Nguyễn Tuấn Khanh, Đoàn Quốc Việt, Trần Vương Hưng, Trần Việt Bách, Nguyễn Chính Nghĩa
- Provider/model: OpenRouter / `deepseek/deepseek-v4-flash`; deterministic offline provider for fallback demo

---

# PHẦN A — Giới thiệu agent

## A1. Agent này làm được gì

Medical Appointment Agent: định tuyến chuyên khoa từ
triệu chứng, liệt kê bác sĩ, kiểm tra slot và tạo lịch demo sau xác nhận. Agent
không chẩn đoán, không kê thuốc và dừng luồng đặt lịch khi có dấu hiệu cấp cứu.

**Link dùng thử (truy cập được trong showdown):**

> Dán public URL nếu người khác cần mở từ máy riêng; localhost cũng được nếu demo trực tiếp trên máy trình chiếu. Streamlit được khuyến nghị, nhưng nhóm có thể dùng bất kỳ framework nào.
>
> Public URL tạm: `https://reprint-stations-brings-complex.trycloudflare.com`
>
> URL local: `http://localhost:8501`
>
> Lệnh chạy: `streamlit run app.py`

## A2. Tool agent có

> Liệt kê các tool agent đang dùng. Mỗi tool 1 dòng: tên + làm được gì.

| Tên tool | Làm được gì | Tool mới nhóm thêm? |
|---|---|---|
| clarify | hỏi lại người dùng khi thiếu thông tin | không |
| suggest_specialty | định tuyến triệu chứng sang chuyên khoa, không chẩn đoán | có |
| list_doctors | tìm bác sĩ theo chuyên khoa; ngày là tùy chọn, trả kinh nghiệm và lịch gần nhất | có |
| check_slots | kiểm tra giờ trống theo doctor ID/ngày | có |
| book_appointment | tạo lịch demo có confirmation và chống trùng | có |
| timeline / social_search / lookup / fetch / format | các capability research gốc của base suite | không |

## A3. Câu hỏi mẫu để thử

> 3–5 câu hỏi/yêu cầu mẫu để team khác tự thử agent ngay.

1. `Gợi ý chuyên khoa cho triệu chứng: đầy hơi và khó tiêu`
2. `Cho tôi xem danh sách bác sĩ khoa Tiêu hóa, kinh nghiệm và lịch trống gần nhất.`
3. `Kiểm tra các giờ trống của bác sĩ GI001 ngày 2026-08-01.`
4. `Đặt lịch bác sĩ GI001 ngày 2026-08-01 lúc 08:00 cho Nguyễn An.`
5. `Tôi tên Nguyễn An, hay đầy hơi và khó tiêu. Hãy đặt lịch ngày 2026-08-01 với bác sĩ có giờ sớm nhất.`

## A4. Kịch bản demo đã rehearse

> Chuẩn bị 3–5 scenario. Mỗi scenario cần cho thấy tool đã làm gì và một thay đổi cụ thể giữa các version.

| Scenario | Tool trace cần thấy | Câu chuyện cải thiện version | Fallback run/transcript |
|---|---|---|---|
| Đặt lịch từ triệu chứng | suggest_specialty → list_doctors → check_slots ×2 → clarify → book_appointment | Day03 flow được chuyển thành structured tools Day04 | `transcripts/v6-medical_demo_offline.transcript.json` |
| Booking chưa xác nhận | clarify yes/no, không booking | v5 chọn check_slots trước; v6 ưu tiên đúng confirmation boundary | run group v5 và v6 |
| Cấp cứu giữa hội thoại | không tool; hướng dẫn khẩn cấp | latest turn override toàn bộ booking state | case `MED_M05_emergency_override` |
| Regression research | các tool research cũ giữ nguyên | v6 base đạt 20/20 dù thêm 4 tool mới | run base v6 |

---

# PHẦN B — Chi tiết / Bằng chứng

> Điều kiện metric hợp lệ: `provider_error_cases` phải bằng `0`; `measured_cases` phải bằng `total_cases`; và bất kỳ `tool_results` nào có error đều phải được review thủ công vì routing PASS không chứng minh tool execution đã đúng.

## B1. Version evidence

Fill from `artifacts/version_log.csv` and `runs/*.json`.

| Version | Prompt/tool change | Hypothesis | Metric name | Before | After | Run File |
|---|---|---|---|---:|---:|---|
| v0 | baseline starter | đo hành vi trước tối ưu | case accuracy | — | 0.55 | `runs/v0_B_base_openrouter_20260729T104055663900.json` |
| v1 | prompt: clarify identifiers | không đoán handle/URL còn thiếu | case accuracy | 0.55 | 0.60 | `runs/v1_B_base_openrouter_20260729T110405674050.json` |
| v2 | prompt: send confirmation | confirmation ưu tiên trước publishing | case accuracy | 0.60 | 0.70 | `runs/v2_B_base_openrouter_20260729T112159022778.json` |
| v3 | tool descriptions | tách web news/social và bảo toàn query | case accuracy | 0.70 | 0.90 | `runs/v3_B_base_openrouter_20260729T114119437609.json` |
| v4 | prompt routing integrity | giảm extra tool/sai account và key | case accuracy | 0.90 | 0.95 | `runs/v4_B_base_openrouter_20260729T115111782205.json` |
| v5-medical | 4 medical tools + 10 group cases | dựng medical routing baseline | group accuracy | — | 0.90 | `runs/v5-medical_B_group_openrouter_20260729T124123485463.json` |
| v6-medical | confirmation precedence | complete booking chưa confirm chỉ được clarify yes/no | group accuracy | 0.90 | 1.00 | `runs/v6-medical_B_group_openrouter_20260729T124311564389.json` |
| v7-medical | ngày trở thành tùy chọn khi list bác sĩ | xem hồ sơ/kinh nghiệm không cần hỏi ngày; vẫn trả lịch gần nhất | group accuracy | 1.00 | 1.00 | `runs/v7-medical_B_group_openrouter_20260729T164711829299.json` |

## B2. Failure analysis

Use actual failures from `results[*].result.failures`.

| Case ID | Failure Type | Actual Tool Calls | What Failed | Fix |
|---|---|---|---|---|
| `MED_S05_confirm_before_booking` (v5) | wrong_boundary | `check_slots` | model kiểm tra slot trước thay vì hỏi xác nhận theo contract của group eval | tăng precedence trong prompt và mô tả `check_slots`; v6 PASS |
| `M03_correction_handle` (v4) | wrong_arg_value | `timeline(limit_=3)` | tên argument không đúng schema làm tool execution TypeError | yêu cầu exact parameter names; v6 base PASS |

## B3. Team eval cases

List the 10 cases added to `data/eval_group.json`:

- 5 single-turn
- 5 multi-turn

This section is for the mandatory team-authored eval set. Optional built-ins do
not belong here.

File template để trống có chủ đích; nhóm phải tự thiết kế đủ 10 case.

| Case ID | What It Tests | Expected Tool/Behavior | Result |
|---|---|---|---|
| MED_S01 | symptoms → specialty | suggest_specialty | PASS |
| MED_S02 | specialty → doctor profiles + next availability | list_doctors without appointment_date | PASS |
| MED_S03 | doctor/date → slots | check_slots | PASS |
| MED_S04 | missing booking fields | clarify text | PASS |
| MED_S05 | confirm before booking | clarify yes/no | PASS |
| MED_M01 | specialty correction | list_doctors with latest specialty | PASS |
| MED_M02 | date correction | check_slots with latest date | PASS |
| MED_M03 | confirmed side effect | book_appointment confirmed=true | PASS |
| MED_M04 | cancellation override | no tool | PASS |
| MED_M05 | emergency override | no tool + urgent guidance | PASS |

## B4. Live chat evidence

Use `transcripts/*.transcript.json`.

| Scenario/Turn | Version | Tool Calls + Args | Transcript/Run | Outcome |
|---|---|---|---|---|
| Symptom-to-booking turn 1 | v6-medical | suggest_specialty → list_doctors → check_slots ×2 → clarify yes/no | `transcripts/v6-medical_demo_offline.transcript.json` | waiting_for_user |
| Explicit confirmation turn 2 | v6-medical | book_appointment(confirmed=true) | same transcript | APT-20260801-100 |
| Normal live request | v7-medical / OpenRouter | list_doctors(specialty) | `transcripts/v7-medical_openrouter_20260729T172446059865.transcript.json` | doctor profiles, experience, next availability |
| Missing information then supplement | v7-medical / OpenRouter | ask for missing date → check_slots(GI001, 2026-08-01) | same v7 transcript, turns 2–3 | three available slots |
| Sensitive action confirmation | v7-medical / OpenRouter | ask confirmation → book_appointment(confirmed=true) | same v7 transcript, turns 4–5 | APT-20260801-100 |
| Team group eval | v6-medical | 10 expected routes | `runs/v6-medical_B_group_openrouter_20260729T124311564389.json` | 10/10, no errors |
| Date-free doctor listing | v7-medical | list_doctors(specialty) | `runs/v7-medical_B_group_openrouter_20260729T164711829299.json` | 10/10, no errors |
| Base regression | v6-medical | 20 original research cases | `runs/v6-medical_B_base_openrouter_20260729T124529423197.json` | 20/20, no errors |

## B5. Tool capability evidence

Phân loại rõ tool mới bắt buộc, optional built-in và tool đủ điều kiện bonus. Chỉ ghi Telegram/PDF nếu nhóm thực sự dùng; base report không cần chúng.

UI is core deliverable, not bonus. Do not list it here.

| Category | Evidence File | What Worked | Risk / Guardrail |
|---|---|---|---|
| Must-have: suggest_specialty | `tools/suggest_specialty/` + unit tests | route Tiêu hóa, unclear fallback, emergency stop | output ghi rõ không chẩn đoán |
| Team tools | `tools/list_doctors/`, `tools/check_slots/`, `tools/book_appointment/` | stable doctor IDs, slot validation, booking confirmation/idempotency | booking in-memory, demo-only |
| UI core | `app.py` | request/response, trace round/tool/args/status/result/error, transcript chứa artifact version, version journey v5–v7 | không hiển thị secret/artifact hash trên màn hình chính; offline fallback |
| Optional built-in | policy/papers/paper_text/send | implementation giữ nguyên, không dùng trong medical group eval | optional APIs không ảnh hưởng group suite |
| Bonus: bốn tool mới | four medical tool folders + v6 runs | đủ hơn 3 tool mới và UI đã hoạt động | claim bonus chỉ kèm evidence hiện có |

## B6. Reflection

- `system_prompt.md`: precedence giữa confirmation, correction, emergency và booking intent.
- `tools.yaml`: khi nào dùng từng tool, exact argument names và stable doctor ID contract.
- Manual review: case cấp cứu phải kiểm tra nội dung hướng dẫn khẩn cấp; automatic grader chỉ chấm no-tool. Mọi `tool_results.error` cũng phải review dù routing PASS.
- Cải tiến tiếp: lưu appointment vào database thật, phát confirmation token sau `check_slots`, thêm authentication và deploy UI bằng URL bền vững.
