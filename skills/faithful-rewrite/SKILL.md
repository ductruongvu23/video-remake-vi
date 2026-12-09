---
name: video-remake-faithful-rewrite
description: Viết lại lời nói của một video (bất kỳ ngôn ngữ) thành kịch bản tiếng Việt giữ đủ ý, đúng nghĩa, đúng thứ tự, rồi cho một phiên agent mới đối chiếu trước khi đi tiếp. Dùng sau bước chép lời của video-remake-vi, hoặc khi cần dịch/viết lại một transcript mà không được đổi ý. Rewrite a transcript into faithful Vietnamese narration with an independent fidelity gate.
---

# Viết lại giữ ý + cổng kiểm ý

`ROOT` = thư mục chứa gói `video-remake-vi` (thư mục cha của `skills/`).
`PY` = `~/.video-remake-vi/venv/Scripts/python.exe` (Windows) hoặc `~/.video-remake-vi/venv/bin/python`.
`JOB` = thư mục job đã có `transcript.json`.

## Bước 1 — Trích ý → `JOB/ideas.json`

Đọc **toàn bộ** `transcript.json` (để ý các đoạn có `flags`: `low_confidence` là chỗ chép lời có thể sai —
suy luận theo ngữ cảnh, và ghi chú vào `JOB/notes.md`).

Tên riêng nghi chép sai (whisper hay nghe nhầm tên sản phẩm, engine, người): xác minh bằng **bằng chứng**, không đoán.
Trích khung hình quanh mốc đó và xem chữ trên màn hình:
`~/.video-remake-vi/bin/ffmpeg -ss <giây> -i JOB/source.<đuôi> -frames:v 1 JOB/evidence-<giây>.png`.
Nhiều tên nghi sai (video công nghệ thường 10–30 tên) → trích mọi mốc rồi ghép **một bảng** để xem một lần
(rẻ hơn mở từng ảnh): mỗi mốc `-vf "crop=…,scale=540:-2"` ra `ev_00.png`, `ev_01.png`… rồi
`ffmpeg -i JOB/ev_%02d.png -vf tile=4x2 -frames:v 1 JOB/evidence-sheet.jpg`; trường `evidence` ghi
`evidence-sheet.jpg khung <giây> s: '<chữ thấy>'`. (Không dùng `drawtext` — ffmpeg gói kèm thiếu fontconfig.)
Có bằng chứng → ghi `JOB/asr_corrections.json` (cổng kiểm ý đọc file này; **không sửa `transcript.json`** — sửa thì
`run_verifier.py` từ chối với mã 4):
`{"corrections": [{"segment_id": 4, "heard": "Kadot", "correct": "Godot", "evidence": "khung 13 s: chữ 'godot@…' trên màn hình (evidence-13.png)"}]}`.
Kịch bản dùng tên đúng và thêm tên đó vào `keep_names.txt`. Không có bằng chứng → giữ như nghe được, ghi chú ở `notes.md`.

- Mỗi ý là **một** khẳng định, một bước thao tác, một số liệu/công thức, một ví dụ hoặc một kết luận.
  Không gộp hai ý khác nhau; một bước bấm máy là một ý.
- Bỏ: chào hỏi, giới thiệu kênh, kêu gọi like/đăng ký/follow, câu đệm, lặp ý vô nghĩa.
- Đánh mã `I01`, `I02`… theo đúng thứ tự xuất hiện. Mỗi ý có:
  `summary` (tóm tắt tiếng Việt), `source_quote` (trích nguyên văn gốc), `start`, `end` (giây, lấy từ đoạn transcript).
- Tên riêng phải giữ (tên máy, sản phẩm, người, phần mềm): ghi mỗi tên một dòng vào `JOB/keep_names.txt`.

Kiểm schema và đánh dấu xong:

```
PY ROOT/scripts/vremake_cli.py done --job JOB --step ideas
```

## Bước 2 — Viết lại → `JOB/script.vi.md`

- Mỗi dòng: `[Ixx] câu tiếng Việt`. Một ý có thể nhiều câu (nhiều dòng cùng mã). Không có dòng nào thiếu mã.
- Tiếng Việt **văn nói** tự nhiên, câu ngắn vừa đọc (≤ 30 từ), giữ đúng thứ tự ý.
- **Không thêm** ví dụ, số liệu, lời khuyên, kết luận không có trong bản gốc. **Không bỏ** chi tiết nội dung.
- Số, công thức, tên phím, tên riêng: giữ **dạng ký hiệu** (`3,5`, `x^2`, `√3`, `SHIFT`, `CALC`). Bước đọc mặc định
  đọc **nguyên văn** (VieNeu tự xử lý số/ký hiệu); không tự viết số thành chữ trong kịch bản. Dấu thập phân dùng dấu phẩy như bản gốc.
- Gốc không phải tiếng Việt: dịch nghĩa, không dịch từng chữ; thuật ngữ thông dụng có thể giữ tiếng Anh.
- Gốc tiếng Việt: mặc định giữ sát lời gốc (~90% giống). Người dùng muốn "giữ ý nhưng nói khác đi, còn ~X%" →
  đổi cấu trúc câu, từ nối, cách dẫn; giữ nguyên tên riêng, số, thứ tự ý. Đo bằng
  `PY ROOT/scripts/similarity.py --job JOB [--script BẢN_NHÁP.md] [--against BẢN_CŨ.md]` (giống gốc theo chuỗi từ)
  trước khi thay `script.vi.md`; báo người dùng cả % lời nói lẫn kết quả kiểm ý (số ý khớp / tổng). Kịch bản đổi →
  chạy lại kiểm ý, đọc, rồi chạy lại script phân cảnh để cập nhật mốc (thẻ giữ nguyên) và render lại.

```
PY ROOT/scripts/vremake_cli.py done --job JOB --step rewrite
```

## Bước 3 — Kiểm tra máy móc

```
PY ROOT/scripts/check_fidelity_static.py --job JOB
```

Thoát 1 → sửa đúng các lỗi in ra (thiếu ý, sai thứ tự, thiếu số/tên), chạy lại tới khi `ĐẠT`.

## Bước 4 — Phiên mới chấm ý (bắt buộc, KHÔNG tự chấm)

Vòng `N` bắt đầu từ 1.

- **Agent của bạn tạo được subagent sạch ngữ cảnh** (Claude Code, Codex…):
  1. `PY ROOT/scripts/run_verifier.py --job JOB --print-prompt > JOB/verify_prompt.md`
  2. Tạo subagent mới (model rẻ, vd. Sonnet, là đủ) với yêu cầu **chỉ trỏ tới file**, không dán nội dung
     (đề bài ~40 KB; dán vào là phiên chính phải trả thêm chừng ấy token ở mọi lượt sau):
     "Đọc toàn văn `JOB/verify_prompt.md`. Nội dung file là toàn bộ đề bài: làm đúng như vậy, chỉ dựa vào nội
     dung file đó (không mở file khác trong thư mục). Ghi câu trả lời đúng định dạng file yêu cầu vào
     `JOB/verify_raw_N.txt`, rồi trả lời một dòng: kết luận." Không kèm ngữ cảnh nào khác.
     Máy không có lệnh `claude`/`codex` trên PATH thì `VREMAKE_VERIFIER_CMD` không dùng được → đi lối subagent này.
  3. `PY ROOT/scripts/run_verifier.py --job JOB --round N --from-file JOB/verify_raw_N.txt`
- **Không có subagent**: `PY ROOT/scripts/run_verifier.py --job JOB --round N`
  (tự mở `codex exec` hoặc `claude -p`, hoặc lệnh trong `VREMAKE_VERIFIER_CMD`).
  Thoát 2 = không có cách mở phiên mới → **dừng, báo người dùng**.
  Thoát 3 = **lỗi hạ tầng** (phiên chấm không chạy được: mạng, chứng chỉ, đăng nhập, quá giờ — script in phần cuối
  stderr). Đây không phải kết quả chấm, không tính là một vòng: chạy lại **một lần**; vẫn 3 → thử lối khác nếu có
  (subagent qua `--has-subagent`, hoặc `VREMAKE_VERIFIER_CMD`), nếu không thì **dừng, báo người dùng** kèm thông báo lỗi.
  Không tự viết script chẩn đoán, không tự chấm thay. Thời gian chờ mỗi lần chấm: biến `VREMAKE_VERIFIER_TIMEOUT` (giây, mặc định 900).

Kết quả ở `JOB/fidelity.json`. Thoát 0 = PASS → sang bước đọc. Thoát 1 = FAIL:

- Chỉ sửa các ý bị đánh dấu (`thieu`, `sai_nghia`, `them_that`) và `extra_content`.
- Có `missing_from_ideas` → bổ sung ý vào `ideas.json` (đánh lại mã nếu cần, giữ thứ tự), rồi viết thêm câu.
- Quay lại Bước 3 với `N+1`. **Tối đa 3 vòng.** Vòng 3 vẫn FAIL → dừng, in bảng các ý chưa đạt
  (mã ý, trạng thái, trích gốc, trích kịch bản, ghi chú) và hỏi người dùng muốn sửa thế nào.
