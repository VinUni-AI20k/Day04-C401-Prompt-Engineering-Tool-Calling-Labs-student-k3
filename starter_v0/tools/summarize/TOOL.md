# Tool: summarize

## Mục đích
Gom các đoạn text/snippets từ nhiều nguồn khác nhau lại thành một bản tóm tắt ngắn gọn, có cấu trúc dạng markdown.

## Khi nào dùng `summarize`
- User yêu cầu "tóm tắt", "tổng hợp", "tóm gọn" nhiều nguồn hoặc nhiều item thành một bản tin.
- Sau khi đã có kết quả từ `lookup`, `fetch`, `timeline`, hoặc `social_search` và user muốn tổng hợp lại.
- Khi cần rút gọn nội dung dài thành bullet points hoặc paragraph ngắn.

## Khi nào KHÔNG dùng `summarize`
- Khi user chỉ hỏi về thông tin mới — hãy dùng `lookup` hoặc `fetch` trước.
- Khi user muốn format/trình bày đẹp → dùng `format` thay vì `summarize`.
- Khi chỉ có 1 URL cụ thể → dùng `fetch` rồi mới `summarize` nếu cần.

## Arguments
- `snippets` (list[str], required): Danh sách các đoạn text cần tóm tắt. Mỗi phần tử là một đoạn nội dung riêng biệt.
- `style` (str, optional): Kiểu tóm tắt — `"brief"` (1-3 câu mỗi nguồn) hoặc `"detailed"` (đoạn văn đầy đủ). Default: `"brief"`.
- `topic` (str, optional): Chủ đề để giúp tóm tắt chính xác hơn. Default: `""`.

## Convention
- Output là markdown string với bullet points.
- Số lượng bullet = số lượng snippet đầu vào (hoặc ít hơn nếu snippet trùng lặp).
- Không bịa thêm thông tin không có trong snippet.
