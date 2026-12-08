# Báo cáo nghiệm thu — video-remake-vi

Ngày: 2026-12-07 → 2026-12-08. Chi tiết từng lượt: `acceptance\results\<lượt>\grade.json`, `claude_grade.md`.

## Cách nghiệm thu

- 8 tiêu chí: (1) đủ ý, đúng thứ tự so với bản gốc; (2) tiếng Việt đủ dấu, chỉ giữ tên riêng; (3) tempo 1.10–1.15;
  (4) không lặp thẻ animation / chuyển cảnh, style_key khớp component (`check_shots.py`); (5) final.mp4 đúng khung,
  60 fps, AAC 48 kHz; (6) cổng kiểm ý bắt được bản phá hoại (xoá 1 ý → phải FAIL); (7) `doctor.py` sạch;
  (8) tài liệu SKILL.md đủ để làm theo mà không phải tự chế.
- Phiên **làm** chạy skill từ đầu tới `XONG`; phiên **chấm** độc lập (Sonnet, hoặc Codex) không sửa job.
- 3 video: 7714712938417769736 (9:16, 2:47), 7710148819828231431 (16:9, 1:22), 7700864272271756565 (9:16, 0:28).

## Kết quả

| Lượt | Video | Khung | Kết quả chấm | Ghi chú |
|---|---|---|---|---|
| A1 | …769736 | 9:16 | **8/8 ĐẠT** | Lần chấm 1: 7/8 (tiêu chí 4: style_key lệch). Sửa shotlist, lint 23 chỗ, rà 5 vòng → XONG, chấm lại 8/8. |
| A2 | …231431 | 16:9 | **8/8 ĐẠT** | Lần chấm 1: 7/8 (tiêu chí 8, tài liệu thiếu 6–7 chỗ). Sửa tài liệu/công cụ, dọn chữ sót, rà 3 vòng → chấm lại 2026-12-08 (Sonnet medium): 8/8 (grade-r1.json là bản cũ). |
| A3 | …756565 | 9:16 | **8/8 ĐẠT** | Lần chấm 1: 7/8 (tiêu chí 8, lối đính chính Kadot→Godot). Sửa bằng asr_corrections → chấm lại 2026-12-08 (Sonnet medium): 8/8. Lưu ý: job A3 có transcript.json sửa tay từ tài liệu cũ nên cổng kiểm ý hiện hành từ chối job gốc (exit 4); phá hoại thử trên bản chép đã khôi phục transcript gốc + asr_corrections → exit 1. |
| C1 | …769736 | 9:16 | **8/8 ĐẠT** (job chưa XONG) | Agent chạy: Codex gpt-6.2-sol medium. Rà 3 vòng còn 7 lỗi nặng → dừng hợp lệ (STOPPED.md). Điều phối cho 1 vòng sửa ngoài giới hạn + 1 lượt rà kiểm chứng: còn 2 lỗi nặng mới (S04 đồng hồ Caveman/GitHub dễ hiểu nhầm, S49 nhãn «Điều phối» gắn thẻ «Bắt lỗi») — người chấm đánh giá thực chất nhẹ/trung bình, không sai nội dung. Chấm Sonnet medium: 8/8; tiêu chí 6 dùng lối dự phòng subagent (Codex hết hạn mức), bắt đúng I28, exit 1. |
| C2 | …231431 | 16:9 | **8/8 ĐẠT** | Codex chạy 19 phút → XONG (rà 0 nặng/7 nhẹ). Chấm Sonnet medium; cổng kiểm ý bắt I22, exit 1. |
| C3 | …756565 | 9:16 | **8/8 ĐẠT** | Codex chạy 15 phút → XONG (rà 0 nặng/4 nhẹ). Chấm Sonnet medium; cổng kiểm ý bắt I06, exit 1. |

A1–A3 và C1–C3 đều 8/8 (cổng kiểm ý bắt được bản phá hoại ở cả sáu). Riêng C1 chưa đạt trạng thái XONG của skill
(dừng ở bước rà soát theo giới hạn vòng — đúng quy trình).

## Sửa đổi skill sau nghiệm thu

- `status` in **TIẾN ĐỘ** chi tiết ở bước shotlist/render, thêm bước `review` bắt buộc trước `XONG`.
- `import_card.py --style`; `check_shots.py` báo `STYLE_COMPONENT_MISMATCH`.
- `scripts\lint_cards.py`: bắt chữ Anh/số bịa/thương hiệu mẫu sót trong thẻ đã import (bỏ báo nhầm màu BRAND, từ láy,
  mã màu hex).
- Đính chính tên riêng ASR có bằng chứng (`asr_corrections`) được đưa vào prompt cổng kiểm ý; giữ nguyên transcript.json.
- Font mono trong DemoStage dùng JetBrains Mono đủ dấu tiếng Việt (trước đó mất dấu móc Ư/Ơ: "PHUONG ÁN").
- 104 test đạt (`pytest -q`, 2026-12-08).

## Hạn chế / chưa kiểm được

- Chưa ai nghe trực tiếp giọng đọc; thông số âm thanh chỉ đo bằng ffmpeg.
- Video dài (C1, 2:47) khó hội tụ trong 3 vòng rà: mỗi vòng sửa có thể sinh lỗi hình mới. compose/SKILL.md §7 chưa
  nói gì về vòng ngoài giới hạn (ở đây do điều phối quyết định).
- Chỗ tài liệu còn mơ hồ (người chấm C1–C3 ghi nhận, không chặn): venv trỏ tới Python nền đã mất; Windows chặn phiên
  Codex lồng nhau đọc file; mâu thuẫn giữa cổng kiểm ý (giữ tuyên bố của video gốc) và rà bản dựng (đòi nguồn độc
  lập) — C1 xử lý bằng ghi «Theo tác giả video gốc».
- C1 cho thấy agent khác (Codex) vẫn có thể để sót biểu tượng thương hiệu mẫu tới bước rà; bước rà đã bắt được.
- Cổng kiểm ý không xem chữ trên hình: lỗi hình sai nghĩa (A3 S03, A1 S19) chỉ rà soát độc lập mới bắt được.
