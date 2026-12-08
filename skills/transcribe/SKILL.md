---
name: video-remake-transcribe
description: Tách âm thanh từ một video và chép lời có mốc thời gian (faster-whisper, tự nhận ngôn ngữ). Bước đầu của video-remake-vi; cũng dùng riêng khi chỉ cần transcript của một video. Extract audio and transcribe a video with timestamps.
---

# Chép lời video

`ROOT` = thư mục gói `video-remake-vi`; `PY` = python trong `~/.video-remake-vi/venv`.

```
PY ROOT/scripts/transcribe.py "ĐƯỜNG/DẪN/VIDEO.mp4" --job JOB [--model large-v3-turbo]
```

- Đường dẫn có dấu, có khoảng trắng đều được; video được chép vào job dưới tên `source.<ext>`.
- Model mặc định lấy từ `~/.video-remake-vi/config.json` (`large-v3-turbo`, máy yếu cài với `-Light` thì là `small`).
- Ngôn ngữ tự nhận; kết quả trong trường `language` của `transcript.json`.

Đầu ra:

- `JOB/audio.wav` — 16 kHz mono.
- `JOB/transcript.json` — `language`, `duration`, `segments[]` (`id`, `start`, `end`, `text`, `avg_logprob`, `flags`).
  `flags` có `low_confidence` (chép lời kém chắc chắn), `no_speech` (có thể là nhạc/tiếng ồn) hoặc `beyond_duration` (mốc vượt độ dài video — thường là chữ whisper tự bịa, đối chiếu kỹ trước khi giữ) — bước viết lại
  phải xem kỹ các đoạn này và ghi vào `JOB/notes.md`.

Mã thoát: `0` xong · `2` không thấy video hoặc ffmpeg lỗi · `3` video không có lời nói → **dừng, báo người dùng**
(không có gì để viết lại).
