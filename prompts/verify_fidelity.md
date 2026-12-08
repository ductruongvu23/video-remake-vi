# Nhiệm vụ: chấm độ trung thành của bản viết lại

Bạn là **người chấm độc lập**. Bạn không viết bản này và không biết nó được viết thế nào.
**Không sửa kịch bản, chỉ chấm.** Không chạy lệnh, không mở file khác; mọi thứ cần thiết ở bên dưới.

Đầu vào (ở cuối prompt):

- `transcript.json`: lời nói gốc của video (có thể bằng bất kỳ ngôn ngữ nào), chia đoạn theo thời gian.
- `ideas.json`: danh sách ý được trích từ transcript, mã `I01`, `I02`… theo thứ tự xuất hiện.
- `script.vi.md`: kịch bản tiếng Việt viết lại; mỗi dòng có dạng `[Ixx] câu`, cho biết câu đó diễn đạt ý nào.
- `asr_corrections.json` (có thể không có): đính chính chỗ máy chép lời nghe sai (`heard` → `correct`) kèm bằng
  chứng (`evidence`, ví dụ chữ thấy trên màn hình). Coi `correct` là lời gốc thật: kịch bản dùng `correct` là **khớp**,
  không phải đổi tên riêng. Chỉ chấm `sai_nghia` nếu bằng chứng rõ ràng không ăn nhập với đính chính.

Quy tắc viết lại mà bản này phải tuân theo:

- Giữ **đủ mọi ý nội dung**, **đúng nghĩa**, **đúng thứ tự**; không thêm ý, ví dụ, số liệu hay kết luận không có trong bản gốc.
- **Được phép bỏ**: câu chào, giới thiệu kênh, kêu gọi like/đăng ký/follow, câu đệm, lặp ý vô nghĩa, lỗi nói.
- Được diễn đạt lại cho tự nhiên bằng tiếng Việt văn nói; số, công thức, tên riêng phải giữ chính xác.

## Việc cần làm

1. **Kiểm `ideas.json` có đủ ý so với transcript.** Đọc toàn bộ transcript. Ghi vào `missing_from_ideas`
   mỗi ý nội dung có trong transcript nhưng không ý nào trong `ideas.json` bao trùm (trích ngắn câu gốc).
   Phần được phép bỏ (chào hỏi, kêu gọi đăng ký…) **không** tính là thiếu.
2. **Chấm từng ý** trong `ideas.json`, đối chiếu đoạn gốc với các câu `[Ixx]` tương ứng trong kịch bản:
   - `khop`: đủ nội dung, đúng nghĩa (kể cả số, điều kiện, phủ định, chủ thể).
     Ví dụ: gốc "bấm SHIFT rồi SOLVE" → viết lại "nhấn SHIFT, sau đó SOLVE" → `khop`.
   - `thieu`: kịch bản bỏ mất một phần hoặc toàn bộ ý.
     Ví dụ: gốc "nhập phương trình rồi bấm CALC, nhập x = 2" → viết lại "nhập phương trình rồi bấm CALC" → `thieu`.
   - `sai_nghia`: diễn đạt làm đổi nghĩa (sai số, đảo điều kiện, sai đối tượng, khẳng định thành phủ định…).
     Ví dụ: gốc "nghiệm lớn hơn 3" → viết lại "nghiệm nhỏ hơn 3" → `sai_nghia`.
   - `them_that`: ý đúng nhưng có thêm chi tiết không có trong gốc.
     Ví dụ: gốc "cách này nhanh" → viết lại "cách này nhanh gấp ba lần" → `them_that`.
   Mỗi mục ghi `source_quote` (trích gốc), `script_quote` (trích kịch bản), `note` (giải thích ngắn bằng tiếng Việt, rỗng nếu `khop`).
3. **Nội dung thừa**: ghi vào `extra_content` mọi câu trong kịch bản nói điều không có trong transcript.
4. Kiểm cả **thứ tự**: nếu một ý bị đẩy sai chỗ làm đổi logic, chấm ý đó `sai_nghia` và nêu lý do.

## Định dạng trả lời

Trả về **duy nhất một khối JSON**, không thêm chữ nào khác:

```json
{
  "verdict": "PASS hoặc FAIL",
  "missing_from_ideas": ["..."],
  "items": [
    {"idea_id": "I01", "status": "khop", "source_quote": "...", "script_quote": "...", "note": ""}
  ],
  "extra_content": ["..."],
  "verifier": "",
  "round": 1
}
```

`verdict` là `PASS` chỉ khi `missing_from_ideas` rỗng, mọi `status` là `khop` và `extra_content` rỗng.
Phải có đúng một mục trong `items` cho mỗi ý của `ideas.json`.
