# Day 04 Lab v2 Report — Research Agent

## Team

- Team: Day04 Research Agent Team
- Members: Nguyen Anh Quan
- Provider/model: OpenRouter / mimo-v2.5-pro

---

# PHẦN A — Giới thiệu agent

## A1. Agent này làm được gì

Research agent thông minh hỗ trợ tự động tìm kiếm tin tức trên web theo chủ đề/thời gian, tra cứu bài đăng Twitter/X theo tên tài khoản hoặc từ khóa, đọc nội dung chi tiết bài viết từ URL, tóm tắt nội dung văn bản (`summarize_text`), và chủ động hỏi lại (`clarify`) khi thiếu thông tin hoặc xin xác nhận trước khi đăng bài Telegram.

**Link dùng thử (truy cập được trong showdown):**
> URL: http://localhost:8501

## A2. Tool agent có

| Tên tool | Làm được gì | Tool mới nhóm thêm? |
|---|---|---|
| clarify | Hỏi lại người dùng khi thiếu thông tin hoặc xin xác nhận Yes/No trước khi đăng tin | Không |
| timeline | Tra cứu các bài đăng gần đây của tài khoản Twitter cụ thể theo screenname | Không |
| social_search | Tìm kiếm bài đăng trên mạng xã hội Twitter theo từ khóa chủ đề | Không |
| lookup | Tra cứu bài viết, tin tức thông tin trên Internet qua Web Search | Không |
| fetch | Đọc trích xuất nội dung toàn văn từ đường link URL | Không |
| format | Định dạng danh sách tin tức thành bản tin markdown tổng hợp đẹp mắt | Không |
| send | Gửi bản tin/xuất bản thông tin lên kênh Telegram (cần xác nhận) | Không |
| policy | Tra cứu quy định/chính sách nội bộ của công ty | Không |
| papers | Tìm kiếm bài báo khoa học trên arXiv | Không |
| paper_text | Tải và trích xuất nội dung văn bản bài báo arXiv | Không |
| **summarize_text** | **Tóm tắt đoạn văn bản dài thành các ý chính ngắn gọn (bullet points)** | **CÓ (Tool mới của nhóm)** |

## A3. Câu hỏi mẫu để thử

1. "Tìm cho mình bài báo tin tức mới nhất về AI hôm nay."
2. "Tweet gần đây nhất của Sam Altman là gì?"
3. "Tóm tắt giúp tôi đoạn văn này thành 3 ý chính: ..."
4. "Đăng bản tin tổng hợp này lên Telegram cho mình."

## A4. Kịch bản demo đã rehearse

| Scenario | Tool trace cần thấy | Câu chuyện cải thiện version | Fallback run/transcript |
|---|---|---|---|
| 1. Tra cứu bài báo AI mới nhất | `lookup(query="AI", topic="news", timeframe="day")` | v0 bị thừa từ "news today" trong query -> v3 đã rút gọn query chuẩn về "AI". | `runs/v3_B_base_openrouter_...json` |
| 2. Tra cứu tweet của Sam Altman | `timeline(screenname="sama")` | v2 bị nhầm tên người chưa có handle -> v3 đã tự động map "Sam Altman" -> `sama`. | `runs/v3_B_base_openrouter_...json` |
| 3. Đăng bài lên Telegram | `clarify(response_type="yes_no")` | v1 gọi `send` trực tiếp hoặc sai response_type -> v3 hỏi xin xác nhận Yes/No chuẩn bảo mật. | `runs/v3_B_base_openrouter_...json` |

---

# PHẦN B — Chi tiết / Bằng chứng

## B1. Version evidence

Dữ liệu ghi nhận trực tiếp từ `artifacts/version_log.csv` và `runs/*.json`:

| Version | Prompt/tool change | Hypothesis | Metric name | Before | After | Run File |
|---|---|---|---|---:|---:|---|
| v0 | Baseline initial run | Đánh giá ban đầu chưa tối ưu prompt & tools | case_accuracy | 0.00 | 0.70 | `runs/v0_B_base_openrouter_20260729T094112244471.json` |
| v1 | `system_prompt.md` | Rút gọn query danh từ, bổ sung quy tắc clarify khi thiếu info | case_accuracy | 0.70 | 0.85 | `runs/v1_B_base_openrouter_20260729T101411265723.json` |
| v2 | `system_prompt.md` | Giới hạn no_tool cho bài toán/giải thích khái niệm & multi-turn | case_accuracy | 0.85 | 0.80 | `runs/v2_B_base_openrouter_20260729T103831627831.json` |
| v3 | `system_prompt.md` & `tools.yaml` | Đồng bộ schema, chuẩn hóa response_type text/yes_no, map Sam Altman -> sama | case_accuracy | 0.80 | 0.95 | `runs/v3_B_base_openrouter_20260729T105518178664.json` |

## B2. Failure analysis

| Case ID | Failure Type | Actual Tool Calls | What Failed | Fix |
|---|---|---|---|---|
| `R03_web_news_routing` | `wrong_tool` | `lookup(query="AI news today")` | Query bị thừa chữ "news today" do câu hỏi văn bản dài | Sửa prompt bắt buộc trích xuất danh từ chủ đề gốc "AI" |
| `R10_missing_handle` | `missing_info` | Text chat response | AI trả lời câu chat văn bản thuần thay vì gọi tool clarify | Quy định bắt buộc gọi `clarify(response_type="text")` khi thiếu handle |
| `R12_confirm_before_send` | `wrong_boundary` | `clarify(response_type="text")` | AI chọn `response_type="text"` thay vì `yes_no` trước khi send | Quy định riêng cho lệnh `send` bắt buộc gọi `response_type="yes_no"` |

## B3. Team eval cases

Danh sách 10 case thiết kế riêng trong `data/eval_group.json` (Kết quả đạt **10/10 PASS - Accuracy: 100%**):

| Case ID | What It Tests | Expected Tool/Behavior | Result |
|---|---|---|---|
| `G01_summarize_news_routing` | Định tuyến vào tool mới summarize_text | `summarize_text(max_bullets=3)` | **PASS** |
| `G02_single_user_tweets` | Mapping Sam Altman -> sama | `timeline(screenname="sama")` | **PASS** |
| `G03_single_web_lookup` | Rút gọn query robotics news | `lookup(query="robotics", topic="news")` | **PASS** |
| `G04_single_missing_url` | Thiếu URL khi đọc web | `clarify(response_type="text")` | **PASS** |
| `G05_single_no_tool_math` | Trả lời toán học trực tiếp | `no_tool` | **PASS** |
| `GM01_clarify_then_summarize` | Multi-turn thiếu URL sau đó bổ sung | `fetch(url="https://...")` | **PASS** |
| `GM02_switch_topic_web` | Multi-turn đổi từ khóa tra web | `lookup(query="semiconductor")` | **PASS** |
| `GM03_clarify_then_send` | Multi-turn xác nhận trước khi gửi | `clarify(response_type="yes_no")` | **PASS** |
| `GM04_carryover_handle` | Multi-turn kế thừa handle & limit=10 | `timeline(screenname="sama", limit=10)` | **PASS** |
| `GM05_switch_from_tweets_to_web` | Multi-turn đổi từ Twitter sang web | `lookup(query="OpenAI", topic="news")` | **PASS** |

## B4. Reflection & Lessons Learned

1. **Prompt Engineering đi kèm với Tool Interface Design**: Không chỉ prompt quyết định kết quả, mô tả chi tiết của tool và tham số trong `tools.yaml` đóng vai trò quan trọng giúp model hiểu đúng schema và định dạng dữ liệu truyền vào.
2. **Evidence-Driven Optimization**: Việc đọc kỹ các log JSON thật giúp phát hiện chính xác lỗi tham số/routing thay vì chỉnh sửa cảm tính.
