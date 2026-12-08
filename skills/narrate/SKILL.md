---
name: video-remake-narrate
description: Đọc kịch bản tiếng Việt (script.vi.md có mã ý [Ixx]) bằng VieNeu-TTS V3 Turbo, tăng tốc 1.10–1.15, chuẩn hoá −14 LUFS, xuất narration.wav và timing.json theo từng câu. Dùng sau cổng kiểm ý của video-remake-vi, hoặc khi cần lồng tiếng Việt cho một kịch bản. Vietnamese TTS narration with per-sentence timing.
---

# Lồng tiếng VieNeu-TTS V3 Turbo

`ROOT` = thư mục gói `video-remake-vi`; `PY` = python trong `~/.video-remake-vi/venv`.

Điều kiện: `JOB/fidelity.json` có `verdict: PASS` (đã qua cổng kiểm ý). Chưa có thì **không** đọc.

```
PY ROOT/scripts/narrate.py --job JOB [--voice "Hải Đăng"] [--tempo 1.12]
```

- `--tempo` chỉ nhận **1.10–1.15** (mặc định 1.12). Người dùng xin tốc độ ngoài khoảng này → giải thích
  giới hạn và chọn giá trị gần nhất trong khoảng; không sửa script để vượt giới hạn.
- Giọng mặc định **Hải Đăng** (nam, giọng Bắc). Danh sách giọng:
  `PY -c "from vieneu import Vieneu; print(Vieneu().list_preset_voices())"`.
- Mặc định **đọc nguyên văn** kịch bản: VieNeu tự xử lý số và ký hiệu, nghe tự nhiên hơn. Không tự viết lại số
  thành chữ trong `script.vi.md`.
- Chỉ khi nghe thấy một từ đọc sai (tên nước ngoài, tên phím…): thêm dòng `chữ<TAB>cách đọc` vào `JOB/pronunciation.tsv`
  (chỉ thay đúng các từ đó) rồi chạy lại. Phụ đề vẫn hiện chữ gốc.
- `--normalize` (tuỳ chọn, chỉ dùng khi người dùng yêu cầu hoặc kịch bản dày công thức mà VieNeu đọc sai): chuyển số,
  công thức (`x^2`, `√3`, `3,5`, `1/2`, `%`), tên phím Casio sang chữ theo `ROOT/dict/pronunciation.vi.tsv`.
- Câu dài được tự tách ở dấu phẩy (≤ 200 ký tự mỗi khúc). Nghỉ 250 ms giữa câu, 500 ms giữa hai ý.

Đầu ra: `JOB/narration.wav` (48 kHz mono, −14 LUFS, đỉnh ≤ −1 dBTP), `JOB/timing.json` (mỗi câu: `idx`, `idea_id`,
`text`, `start`, `end` tính bằng giây sau khi tăng tốc). Mã thoát 2 = kịch bản có dòng thiếu mã ý hoặc tempo sai.

**Outro kêu gọi theo dõi** (khi `job.json → branding.outro.voice` bật): `narrate.py` đọc luôn câu kêu gọi thành
`JOB/outro.wav` (cùng giọng, tốc độ, −14 LUFS; không nằm trong timing.json vì không thuộc kịch bản đã kiểm ý). Chỉ đọc
lại riêng câu này (khi `status` báo `BƯỚC TIẾP: outro-voice`, hoặc sau khi đổi câu bằng `vremake_cli.py brief`):

```
PY ROOT/scripts/narrate.py --job JOB --outro-only [--voice "Hải Đăng"] [--tempo 1.12]
```

Báo `CẢNH BÁO` khi câu đọc dài hơn outro − 0,4 s → rút gọn câu hoặc tăng `--outro` (hỏi người dùng).

Kiểm nhanh âm lượng:

```
~/.video-remake-vi/bin/ffmpeg -i JOB/narration.wav -af ebur128=peak=true -f null -
```
