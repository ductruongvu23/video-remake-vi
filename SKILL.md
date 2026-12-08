---
name: video-remake-vi
description: Dựng lại một video thành bản tiếng Việt — tách âm thanh, chép lời, viết lại giữ đủ ý (có phiên agent độc lập đối chiếu), đọc bằng VieNeu-TTS V3 Turbo tốc độ 1.10–1.15, rồi dựng lại bằng video-shotcraft với animation không lặp, có thể chèn quay màn hình Playwright. Dùng khi người dùng đưa một video (bất kỳ ngôn ngữ) và muốn làm lại thành video tiếng Việt / lồng tiếng Việt / "remake", "dựng lại", "làm lại video này bằng giọng Việt". Remake any video as a faithful Vietnamese-narrated motion-graphics video.
---

# video-remake-vi — dựng lại video bằng giọng Việt

Bộ skill này không gắn với agent nào: mọi bước là script + file trong thư mục job. Làm đúng thứ tự, không bỏ bước.

`ROOT` = thư mục chứa file này. `PY` = `~/.video-remake-vi/venv/Scripts/python.exe` (Windows) hoặc
`~/.video-remake-vi/venv/bin/python` (macOS/Linux).

## 0. Kiểm tra môi trường

```
PY ROOT/doctor.py --quick
```

Có mục `ERR` → làm theo dòng `→` (thường là chạy lại `ROOT/install.ps1` hoặc `ROOT/install.sh`). Không có `PY`
→ bộ skill chưa được cài: hướng dẫn người dùng chạy `install.ps1` / `install.sh` trong thư mục gói.

## 1. Tạo job

Hỏi người dùng (chỉ khi họ chưa nói) tỉ lệ khung: `9:16` (mặc định, TikTok/Reels/Shorts), `16:9` hoặc `1:1`.

```
PY ROOT/scripts/vremake_cli.py init "ĐƯỜNG/DẪN/VIDEO.mp4" --aspect 9:16 [--voice "Hải Đăng"] [--tempo 1.12] [--bgm NHẠC.mp3] [--jobs-dir THƯ_MỤC]
```

In ra `JOB=...`. Tempo chỉ nhận 1.10–1.15. Mặc định job nằm trong `./job/<tên-video>/` của thư mục làm việc hiện tại.

## 2. Vòng lặp

Lặp tới khi xong:

```
PY ROOT/scripts/vremake_cli.py status --job JOB
```

`status` in bước tiếp theo, skill con cần đọc và lệnh. Đọc **toàn văn** skill con đó rồi làm theo:

| Bước | Skill con |
|---|---|
| transcribe | `ROOT/skills/transcribe/SKILL.md` |
| ideas, rewrite, fidelity | `ROOT/skills/faithful-rewrite/SKILL.md` |
| narrate | `ROOT/skills/narrate/SKILL.md` |
| shotlist, render, review | `ROOT/skills/compose/SKILL.md` |

Job dừng giữa chừng → chạy lại `status`, nó tiếp từ bước dang dở. Ở bước `shotlist` và `render`, `status` in thêm
**TIẾN ĐỘ**: danh sách việc con với `[x]` đã xong / `[ ]` chưa (design.md, shotlist, check_shots, số cảnh đã import,
lint chữ sót, ảnh tĩnh…) — làm tiếp từ dòng `[ ]` đầu tiên, không làm lại việc đã `[x]`. Người dùng sửa
`script.vi.md` → các bước sau (kiểm ý, đọc, dựng) tự bị đánh dấu cần chạy lại.

`status` chỉ báo `XONG` khi đã có `final.mp4`, `report.md` **và** rà soát độc lập không còn lỗi nặng (`review.json`).
Render xong mà chưa rà → `status` báo `BƯỚC TIẾP: review`.

## 3. Điểm dừng bắt buộc (dừng và hỏi người dùng, không tự quyết)

1. Video không có lời nói (`transcribe.py` thoát 3).
2. Cổng kiểm ý vẫn FAIL sau 3 vòng — đưa bảng chênh lệch.
3. Không có cách mở phiên chấm độc lập (không subagent, không `codex`/`claude`, không `VREMAKE_VERIFIER_CMD`).
   **Không bao giờ tự chấm bài mình viết.**
4. Không còn đủ thẻ shotcraft chưa dùng cho số cảnh cần.

## 4. Giao

Khi `status` báo `XONG`: gửi người dùng `JOB/final.mp4` (và `final-nobgm.mp4` nếu có), tóm tắt `JOB/report.md`
(số ý, kết quả kiểm ý, tốc độ đọc, số thẻ animation, thông số video/âm thanh, nhận xét rà soát độc lập) và nói rõ
điều gì chưa kiểm được (ví dụ: chưa ai nghe trực tiếp).
