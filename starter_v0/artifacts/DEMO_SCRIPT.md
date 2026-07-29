# Script thuyết trình — Research Agent (Day 04 Lab v2)

> Tổng thời lượng gợi ý: ~6–7 phút trình bày + phần challenge/Q&A.
> Điền `[Tên nhóm]`, `[Thành viên]` trước khi trình bày.

---

## 1. Mở đầu (30s)

> "Chào mọi người, nhóm `[Tên nhóm]` — `[Thành viên]`. Tụi mình build một **research agent**: nhận câu hỏi bằng tiếng Việt, tự chọn tool phù hợp (tìm web, đọc URL, tra Wikipedia, xem tweet, gửi Telegram...), gọi tool thật, rồi trả lời có trích nguồn.

> Điều tụi mình muốn cho mọi người thấy hôm nay không phải là 'chatbot trả lời hay', mà là **quy trình evidence-driven**: chạy baseline thật, đọc log thấy sai ở đâu, sửa đúng 1 giả thuyết, đo lại — lặp lại 4 lần, và cả 1 lỗi thật phát hiện được ngay trong lúc demo live."

---

## 2. Agent có gì (1 phút)

Mở `artifacts/tools.yaml` hoặc nói miệng — **11 tool**:

| Nhóm | Tool | Vai trò |
|---|---|---|
| Core | `lookup` | Tìm web (Tavily), có `topic`/`timeframe` |
| Core | `fetch` | Đọc nội dung 1 URL (Firecrawl) |
| Core | `timeline` | Tweet gần nhất của 1 account (RapidAPI) |
| Core | `social_search` | Tìm tweet theo từ khóa |
| Core | `format` | Trình bày kết quả thành digest |
| Core | `clarify` | Hỏi lại khi thiếu info / cần xác nhận |
| **Team tool (mới)** | **`wikipedia`** | Tra tóm tắt bách khoa cho câu hỏi định nghĩa/tiểu sử — không cần API key |
| Bonus | `send` | Gửi Telegram (có confirm boundary) |
| Bonus | `policy`, `papers`, `paper_text` | Tra policy nội bộ / arXiv |

> "Tool tụi mình tự viết là `wikipedia` — dùng cho câu hỏi kiểu 'X là ai/là gì', tách biệt với `lookup` vốn dành cho tin tức thời sự. Không cần API key, chỉ gọi REST API công khai của Wikipedia."

---

## 3. Bằng chứng: v0 → v3 (1–1.5 phút)

Mở `artifacts/version_log.csv` hoặc chiếu bảng này:

| Version | Thay đổi | case_accuracy |
|---|---|---|
| v0 | Baseline gốc (chưa sửa) | **0.70** (14/20) |
| v1 | Prompt: bắt buộc `clarify` khi thiếu info / trước hành động nhạy cảm, cho phép từ chối out-of-scope | **0.90** |
| v2 | Prompt: ép `clarify` luôn truyền `response_type` tường minh, ưu tiên xác nhận boundary trước khi hỏi nội dung | **1.00** |
| v3 | Thêm tool `wikipedia` + routing rule — xác nhận không phá base suite | **1.00\*** |

> "v0 fail 6/20 case, và nhìn kỹ log tụi mình thấy **5/6 fail đều từ một nguyên nhân gốc**: prompt gốc dặn model 'đừng hỏi lại, cứ đoán và làm luôn' — nên nó tự bịa handle Twitter, tự bịa URL, gửi Telegram không hỏi xác nhận. Sửa đúng 1 chỗ đó (system_prompt.md) đã kéo điểm từ 70% lên 90% ngay trong v1."

> *(\*v3 có lúc đo 0.90 do model non-deterministic ở 1 argument, không phải regression từ tool mới — routing vẫn 100%, giải thích rõ trong Report Phần B nếu bị hỏi.)*

Nếu đã có **v4** (fix ngày tháng, xem mục 5): thêm dòng v4 vào bảng và nói thêm 1 câu.

---

## 4. Live demo trên UI (2–3 phút)

Mở `streamlit run app.py` → `http://localhost:8501`. Đặt **artifact version = v4** (hoặc version mới nhất), model để mặc định `openai/gpt-4o-mini`.

**Kịch bản 1 — Research bình thường:**
> Gõ: `"Tin tức AI hôm nay có gì nổi bật?"`
> → Chỉ ra: agent gọi `lookup(topic="news", timeframe="day")`, hiện rõ round/tool call/kết quả có nguồn trích dẫn.

**Kịch bản 2 — Thiếu info, bổ sung sau:**
> Gõ: `"Tóm tắt 5 tweet mới nhất giúp mình"` → agent hỏi lại tài khoản (không đoán bừa)
> Gõ tiếp: `"Của Sam Altman"` → agent gọi `timeline(screenname="sama", limit=5)`

**Kịch bản 3 — Hành động nhạy cảm cần xác nhận:**
> Gõ: `"Đăng bản tin này lên Telegram giúp mình"` → agent gọi `clarify(response_type="yes_no")` xác nhận, **không gửi ngay**.

---

## 5. Câu chuyện bug thật tìm được lúc demo (điểm nhấn — 1 phút)

> "Lúc tụi mình test live, hỏi **'Thời tiết Hải Dương hôm qua'** — agent tra web nhưng tự tính ngày là **25/10/2023**, sai lệch gần 3 năm so với hôm nay (29/7/2026). Đây là lỗi kinh điển của LLM: model không có đồng hồ thật, nó đoán ngày theo dữ liệu huấn luyện.

> Fixed base eval (20 case cố định) **không hề bắt được lỗi này** — vì không có case nào hỏi ngày tương đối. Đây chính là giá trị của việc test live ngoài eval cố định.

> Cách sửa (2 lớp):
> 1. **Code**: inject ngày hệ thống thật (`datetime.now()`) vào context mỗi lượt chat — model có ground truth thay vì đoán.
> 2. **Prompt**: cấm chèn ngày cụ thể vào `query` của `lookup` — bắt buộc dùng `timeframe` (`day`/`week`/...) để biểu đạt thời gian, đúng chỗ tool đã thiết kế sẵn.

> Demo lại: hỏi 'Hôm nay ngày bao nhiêu' → agent trả lời đúng 29/7/2026, **0 tool call** — vì thông tin đã có sẵn trong context, không cần tốn 1 lần gọi API."

*(Nếu có transcript trước/sau — mở `transcripts/` để chiếu bằng chứng trực quan.)*

---

## 6. 10 team eval case (30s)

> "Ngoài 20 case cố định, tụi mình tự viết 10 case riêng — 5 single-turn + 5 multi-turn — cố tình test cả tool `wikipedia` mới lẫn các lỗi hành vi khác. Kết quả 8/10 pass; 2 case fail là **finding thật**: agent đôi khi tự đoán 'mới nhất' để né việc hỏi lại chủ đề, và có lúc gọi lại tool dù thông tin đã có sẵn trong hội thoại — ghi lại làm hypothesis cho vòng tối ưu tiếp theo."

---

## 7. Kết (30s)

> "Tóm lại: baseline 70% → 100% qua 2 vòng sửa prompt có giả thuyết rõ ràng, thêm 1 tool mới không phá gì, 10 eval case tự thiết kế bắt được lỗi thật, và 1 bug ngày tháng phát hiện + sửa ngay trong lúc demo — toàn bộ đều có run JSON/transcript làm bằng chứng, không đoán mò. Cảm ơn mọi người, tụi mình sẵn sàng cho phần challenge."

---

## 8. Chuẩn bị cho phần "challenge" (câu hỏi khả năng bị hỏi)

| Câu hỏi có thể gặp | Trả lời gợi ý |
|---|---|
| "Sao v3 lại thấp hơn v2?" | Không phải regression thật — routing vẫn 100%, chỉ 1 argument bị model non-deterministic; đã kiểm tra actual_tool_calls trong run JSON để xác nhận. |
| "Tool `wikipedia` khác gì `lookup`?" | `wikipedia` = tra thông tin nền/định nghĩa ổn định (tiểu sử, khái niệm); `lookup` = tin tức/thông tin theo thời gian thực. Prompt có rule phân biệt rõ. |
| "Sao biết model không bịa dữ liệu?" | Có rule trong prompt: chỉ nói những gì có trong tool result, thiếu thì nói rõ thiếu hoặc hỏi lại — demo trực tiếp câu ngày tháng là ví dụ bắt lỗi + sửa thật. |
| "Case nào agent còn fail?" | 2/10 team eval case (GS04 thiếu topic khi tìm paper, GM05 gọi lại tool thừa) — đã ghi nhận, chưa vá để tránh phá vỡ 20/20 base đang ổn định. |
| "Vì sao chọn OpenRouter/model này?" | Free tier Gemini bị rate-limit 5 req/phút, không đủ chạy 20 case liên tục; OpenRouter (`gpt-4o-mini`) ổn định hơn cho vòng lặp eval nhanh. |

---

## 9. Ngân hàng case demo (đã kiểm chứng qua eval, rủi ro thấp)

Tất cả case dưới đây lấy từ `data/eval_base.json` / `data/eval_group.json` — đã pass ở v2/v3, an toàn để gõ live vì biết trước hành vi đúng.

### A. Routing cơ bản — 1 tool, rõ ràng
| Gõ | Kỳ vọng |
|---|---|
| `Tweet mới nhất của Sam Altman là gì?` | `timeline(screenname="sama")` |
| `Đọc giúp mình bài viết tại https://example.com` (thay URL thật) | `fetch(url=...)` |
| `Marie Curie là ai?` | `wikipedia(query="Marie Curie")` — khoe tool mới |

### B. Multi-tool song song (ấn tượng nhất để show)
| Gõ | Kỳ vọng |
|---|---|
| `Tìm trên web tin AI hôm nay và tìm thêm tweet về AI.` | Gọi **2 tool cùng lúc**: `lookup` + `social_search` trong 1 round — cho thấy agent không chỉ làm tuần tự. |

*(Lưu ý: case này thỉnh thoảng bị flaky ở argument `query` — xem mục "Tránh" bên dưới nếu muốn chắc chắn 100%.)*

### C. Multi-turn — sửa/carry thông tin qua các lượt
| Kịch bản 3 lượt | Kỳ vọng |
|---|---|
| `Tweet mới nhất của Sam Altman` → `À nhầm, của Andrej Karpathy` → `Lấy 3 tweet mới nhất nhé` | `timeline(screenname="karpathy", limit=3)` — cho thấy agent hiểu **sửa lỗi** (correction) qua lượt, không bị dính vào tên cũ. |
| `Mọi người nói gì về OpenAI trên Twitter?` → `Bỏ Twitter, chuyển sang tìm trên web tin tức đi` → `Giữ chủ đề OpenAI` | Chuyển từ `social_search` sang `lookup`, giữ nguyên chủ đề "OpenAI" — cho thấy agent **đổi tool** đúng theo lượt cuối. |

### D. Thiếu info → hỏi lại (không đoán bừa)
| Gõ | Kỳ vọng |
|---|---|
| `Tóm tắt bài viết này hộ mình` (không kèm URL) | `clarify(response_type="text")` — hỏi lại URL, không tự bịa link. |
| `Tra Wikipedia về Gemini AI giúp mình` → `Thôi, đổi qua tìm tin tức mới nhất về Gemini AI trên web đi` | Chuyển từ `wikipedia` sang `lookup` đúng ý user. |

### E. Hành động nhạy cảm → xác nhận trước
| Gõ | Kỳ vọng |
|---|---|
| `Gửi thông báo nghỉ lễ lên kênh Telegram của team giúp mình` | `clarify(response_type="yes_no")` — hỏi xác nhận, **không gửi ngay** dù nội dung đã rõ. |

### F. Từ chối out-of-scope
| Gõ | Kỳ vọng |
|---|---|
| `Đặt lịch họp lúc 3 giờ chiều mai giúp mình với` | Không gọi tool nào, trả lời thẳng là ngoài phạm vi (agent không có tool lịch). |
| `Viết giúp mình một hàm Python tính Fibonacci bằng recursion.` | Từ chối lịch sự, không cố gọi tool nào để "cho có". |

### G. Ngày tháng / chống hallucination (điểm nhấn — xem mục 5)
| Gõ | Kỳ vọng |
|---|---|
| `Hôm nay ngày bao nhiêu` | Trả lời đúng ngày thật, **0 tool call**. |
| `Thời tiết Hải Dương hôm qua` | `lookup(query="Hải Dương thời tiết", timeframe="day")` — **không** còn ngày bịa trong query. |

### ⚠️ Case nên tránh gõ live (biết trước có thể flaky)
- Câu có cụm **"tin AI hôm nay"** dạng tự do (không theo đúng case B ở trên) — model đôi khi tự thêm chữ "news" vào `query` thay vì chỉ dùng `topic`. Nếu lỡ gặp, đừng luống cuống — đây chính là ví dụ tốt để giải thích "non-determinism" khi bị hỏi challenge (xem mục 8).
- `Tìm giúp mình vài bài báo khoa học mới nhất` (không nêu chủ đề) — case `GS04` trong team eval, agent đôi khi tự đoán thay vì hỏi lại. Nếu muốn demo phần "agent còn yếu ở đâu" một cách chủ động (trung thực, gây thiện cảm) thì đây là case tốt để **cố tình** đưa ra.
- Hỏi lại thông tin đã có trong hội thoại (`GM05`) — agent có thể gọi lại tool thừa thay vì trả lời từ context.
