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

**Hỏi rõ mọi thứ về video TRƯỚC khi làm bất cứ bước nào** (kể cả chép lời). Mỗi lần đổi ý sau khi đã dựng là làm lại
cả loạt cảnh — lượt thật 2026-12-09 phải dựng lại giao diện 3 lần vì không hỏi phong cách từ đầu, tốn gấp ~3 lần token.
Hỏi **một lần, gộp trong một tin nhắn** (bỏ câu họ đã trả lời trong yêu cầu; có công cụ hỏi dạng lựa chọn thì dùng,
tối đa 4 câu mỗi lượt → chia 2 lượt liền nhau nếu cần), rồi tóm lại các lựa chọn thành một danh sách cho người dùng xác
nhận trước khi chạy `init`:

A. Nội dung
- Lời: giữ sát gốc (~90% giống) hay **giữ ý nhưng nói khác** (bao nhiêu %, xem faithful-rewrite Bước 2)?
- Độ dài: giữ nguyên hay rút còn khoảng bao nhiêu phút (rút thì gộp/bớt ý phụ, báo trước ý nào bỏ)?
- Giọng đọc (mặc định "Hải Đăng") và tốc độ (1.10–1.15).
B. Hình
- **Phong cách giao diện** (nêu 3–4 hướng kèm mô tả, vd. tối terminal/dev; sáng tối giản kiểu slide; màu thương hiệu
  lấy từ logo; sôi động kiểu TikTok; **tranh phẳng có người minh họa** hợp video kể chuyện, học tập, giới thiệu dự án) và màu chủ đạo. Ghi vào `JOB/design.md`.
- Có cần **xem mẫu 2–3 cảnh** để duyệt phong cách trước khi dựng cả video không (khuyên có — rẻ hơn nhiều so với
  dựng xong rồi làm lại).
C. Kênh — các mục 1–5 dưới đây.
D. Giao: cần thêm bản nhẹ / bản dưới 30 MB (gửi qua điện thoại, Zalo) không; xong có dọn file trung gian không (mục 4).

1. Tỉ lệ khung: `9:16` (mặc định, TikTok/Reels/Shorts), `16:9` hoặc `1:1`; có nhạc nền không.
2. Tên kênh (hiện ở intro/outro).
3. Chèn logo không? → file ảnh (PNG nền trong suốt đẹp nhất), góc (trên-phải mặc định / trên-trái / dưới-phải /
   dưới-trái), cỡ (mặc định 12% cạnh ngắn). Logo hiện suốt phần nội dung, không hiện ở intro/outro góc.
4. Intro đầu video không? → mấy giây (1–6, gợi ý 2–3) và tiêu đề (mặc định tên kênh). Intro có sẵn tiếng tự sinh khớp
   hiệu ứng (boom khi logo bật, lấp lánh, whoosh chuyển cảnh); người dùng muốn intro im lặng → `--no-intro-sound`.
5. Outro cuối video kêu gọi theo dõi không? → mấy giây (2–10, gợi ý 4–5), câu kêu gọi, có đọc thành tiếng không
   (mặc định có, cùng giọng và tốc độ).

Không tự bịa tên kênh, logo hay câu kêu gọi. Người dùng không muốn gì → `--no-branding`.

```
PY ROOT/scripts/vremake_cli.py init "ĐƯỜNG/DẪN/VIDEO.mp4" --aspect 9:16 [--voice "Hải Đăng"] [--tempo 1.12] [--bgm NHẠC.mp3] [--jobs-dir THƯ_MỤC]
    [--channel "TÊN KÊNH"] [--logo ẢNH.png --logo-pos top-right --logo-size 0.12 --logo-opacity 0.9]
    [--intro 2.5 --intro-title "TIÊU ĐỀ" --no-intro-sound] [--outro 5 --outro-text "Theo dõi kênh … để xem thêm nhé!" --no-outro-voice]
    | --no-branding
```

In ra `JOB=...` và `YÊU CẦU KÊNH: …`. Tempo chỉ nhận 1.10–1.15. Mặc định job nằm trong `./job/<tên-video>/` của thư mục
làm việc hiện tại. Chưa hỏi lúc init → `status` báo `BƯỚC TIẾP: brief` kèm danh sách câu hỏi; ghi câu trả lời bằng
`vremake_cli.py brief --job JOB [các cờ như trên] | --none`. Đổi ý giữa chừng cũng dùng `brief` (rồi chạy lại
`new_project.py` và render). Thời gian trong shotlist/timing luôn tính từ đầu phần nội dung; intro tự đẩy lùi.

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
| brief | mục 1 ở trên |
| narrate, outro-voice | `ROOT/skills/narrate/SKILL.md` |
| shotlist, render, review | `ROOT/skills/compose/SKILL.md` |

Job dừng giữa chừng → chạy lại `status`, nó tiếp từ bước dang dở. Ở bước `shotlist` và `render`, `status` in thêm
**TIẾN ĐỘ**: danh sách việc con với `[x]` đã xong / `[ ]` chưa (design.md, shotlist, check_shots, số cảnh đã import,
lint chữ sót, ảnh tĩnh…) — làm tiếp từ dòng `[ ]` đầu tiên, không làm lại việc đã `[x]`. Người dùng sửa
`script.vi.md` → các bước sau (kiểm ý, đọc, dựng) tự bị đánh dấu cần chạy lại.

`status` chỉ báo `XONG` khi đã có `final.mp4`, `report.md` **và** rà soát độc lập không còn lỗi nặng (`review.json`).
Render xong mà chưa rà → `status` báo `BƯỚC TIẾP: review`.

**Tiết kiệm token:** mỗi lệnh agent chạy đều đọc lại toàn bộ ngữ cảnh, nên ngữ cảnh lớn × nhiều lệnh là chỗ tốn nhất
(đo 2026-12-12 trên một video 3 phút: 225 lượt = 35,6 triệu token, riêng 5 phiên con dựng cảnh 26 triệu). **Số lượt gọi
quyết định chi phí**: gộp mọi lệnh độc lập vào một tin nhắn, không mở mã nguồn script/schema để "xem thử", không xem tiến
độ, không tự xem lại thứ phiên con đã kiểm. Bước dựng làm đúng các lượt ghi trong compose SKILL.md (lối nhanh: hình viết
bằng bộ khối `kit.tsx` từ một gói đề bài tự đủ, không sửa bản sao demo). Không in nguyên file lớn ra màn hình. Giao việc cho subagent (chấm ý, sửa lô, rà soát) bằng cách **trỏ tới
file đề bài** (`--print-prompt > JOB/….md`, subagent tự đọc) thay vì dán đề bài vào phiên chính — mỗi đề bài 6–40 KB
dán vào sẽ bị đọc lại ở mọi lượt sau; subagent dùng model rẻ (Sonnet) là đủ.

Người dùng hỏi kịch bản giống gốc bao nhiêu %, hoặc muốn "giữ ý nhưng nói khác, còn ~X%" → `scripts/similarity.py`
(xem faithful-rewrite SKILL.md, Bước 2).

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

**Bản gửi điện thoại/Zalo** thường giới hạn ~30 MB: nén giữ 1080p bằng hai lượt x264 (`-b:v` ≈ 26 MB×8 / số giây,
trừ 128k tiếng) thay vì hạ xuống 720p.

**Dọn sau khi chốt** (người dùng đã duyệt video, hoặc đã chọn dọn ở câu hỏi D):
`PY ROOT/scripts/vremake_cli.py clean --job JOB [--deliver THƯ_MỤC_GIAO] [--deep] [--dry-run]` — xoá `segments/`,
`stills/`, `review/`, log, ảnh bằng chứng, bundle Remotion cũ trong thư mục tạm (thường 300–600 MB mỗi job); giữ kịch
bản, lời đọc, mã cảnh để còn sửa (sửa sau thì render lại toàn bộ một lần). `--deliver` chép `final*.mp4` ra ngoài rồi
xoá bản trong job; `--deep` xoá thêm `source.*`, `audio.wav`. `render.mjs` đã tự xoá bundle của chính nó sau mỗi lần.

**Người dùng muốn thêm nội dung sau khi đã xong** (vd. thêm đoạn hướng dẫn gần cuối): **không** sửa `script.vi.md`
rồi đọc/render lại cả video. Dùng phần thêm — đọc riêng, render riêng, chèn vào `final.mp4` (compose SKILL.md mục 8):
`addon.py init` → viết lời → `narrate.py` → `addon.py props` → viết cảnh → `addon.py render --sheet` → `addon.py splice`.
