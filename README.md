# video-remake-vi

**Dựng lại bất kỳ video nào thành video tiếng Việt** — chép lời, viết lại giữ đủ ý, đọc bằng giọng Việt tự nhiên và dựng
lại toàn bộ hình ảnh bằng motion graphics. Đây là một bộ *skill* cho agent lập trình (Claude Code, Codex, …): bạn chỉ
cần đưa đường dẫn video và nói "dựng lại bằng giọng Việt".

![Một số cảnh trong video được skill dựng lại (khung 9:16)](docs/images/preview.jpg)

<sub>Ảnh chụp từ video do skill tự dựng: chữ trên hình là tiếng Việt, mỗi cảnh một kiểu animation, phụ đề khớp lời đọc.</sub>

## Skill làm gì

| Bước | Việc | Công cụ |
|---|---|---|
| 1. Chép lời | Tách âm thanh, chép lời, tự nhận ngôn ngữ | faster-whisper (`large-v3-turbo`) |
| 2. Tách ý | Liệt kê từng ý của video gốc, kèm bằng chứng thời điểm | agent |
| 3. Viết lại | Kịch bản tiếng Việt **giữ đủ ý, đúng nghĩa, đúng thứ tự** | agent |
| 4. Kiểm ý | Một phiên agent **độc lập** đối chiếu bản viết với bản gốc — sai/thiếu ý thì không đi tiếp | Codex / Claude / subagent |
| 5. Đọc | Giọng **VieNeu-TTS V3 Turbo**, tốc độ 1.10–1.15, chuẩn hoá −14 LUFS | VieNeu-TTS |
| 6. Dựng cảnh | Chọn thẻ animation cho từng câu, Việt hoá chữ, không thẻ nào lặp, hai cảnh liền nhau không trùng chuyển cảnh | video-shotcraft + Remotion |
| 7. Render | Ghép hình, giọng, phụ đề; 9:16 (mặc định), 16:9 hoặc 1:1 | Remotion |
| 8. Rà soát | Một phiên agent **độc lập** xem từng cảnh: chữ sai dấu, chữ thừa của mẫu, sai nội dung, chữ bị cắt — tối đa 3 vòng sửa | agent + `lint_cards.py` |

Có thể chèn quay màn hình web bằng Playwright khi video nói về thao tác trên trang web.

<table>
<tr>
<td><img src="docs/images/vi-du-bang-so-sanh.jpg" width="240" alt="Cảnh bảng so sánh"></td>
<td><img src="docs/images/vi-du-3-vong.jpg" width="240" alt="Cảnh 3 vòng sửa lỗi"></td>
<td><img src="docs/images/vi-du-so-do.jpg" width="240" alt="Cảnh sơ đồ"></td>
</tr>
</table>

## Yêu cầu

- Windows 10/11, macOS hoặc Linux; Internet cho lần cài đầu (tải ~3 GB: Python, model chép lời, model giọng đọc,
  Remotion, Chromium).
- **Node.js ≥ 18**.
- Một agent: **Claude Code** hoặc **Codex** (hoặc agent khác đọc được thư mục skill).
- Đã thử nghiệm trên Windows 11, chạy bằng CPU.

## Cài đặt

```bash
git clone https://github.com/ductruongvu23/video-remake-vi.git
cd video-remake-vi
```

**Windows** (PowerShell):

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1
```

**macOS / Linux**:

```bash
bash install.sh
```

Tuỳ chọn:

| Tuỳ chọn | Tác dụng |
|---|---|
| `-Light` / `--light` | Dùng model chép lời nhỏ (`small`) cho máy yếu |
| `-SkipModels` / `--skip-models` | Không tải sẵn model (tải khi chạy lần đầu) |

Bộ cài tự làm hết và chạy lại bao nhiêu lần cũng được:

- Python 3.12 (qua `uv`) và thư viện trong môi trường riêng;
- ffmpeg;
- model chép lời và model giọng đọc;
- [video-shotcraft](https://github.com/Vincentwei1021/video-shotcraft) (dùng bản có sẵn trên máy hoặc tải về);
- Remotion + Playwright Chromium;
- liên kết skill vào `~/.claude/skills`, `~/.codex/skills`, `~/.agents/skills` (agent nào có trên máy).

Mọi thứ nằm trong `~/.video-remake-vi/`. Gỡ cài đặt: xoá thư mục đó và các liên kết `video-remake-vi` trong thư mục
skills của agent.

### Kiểm tra sau khi cài

```powershell
~/.video-remake-vi/venv/Scripts/python.exe ~/.video-remake-vi/skill/video-remake-vi/doctor.py
```

(macOS/Linux: `~/.video-remake-vi/venv/bin/python`.)

| Mục báo lỗi | Cách sửa |
|---|---|
| `python`, `venv_packages`, `ffmpeg`, model | Chạy lại bộ cài |
| `node` | Cài Node.js ≥ 18 rồi chạy lại bộ cài |
| `shotcraft` | Chạy lại bộ cài (tự tải video-shotcraft) |
| `remotion_deps`, `playwright` | Chạy lại bộ cài |
| `verifier` (cảnh báo) | Cài Codex hoặc Claude Code CLI, hoặc đặt `VREMAKE_VERIFIER_CMD`. Agent có subagent vẫn chạy được |

## Cách dùng

Mở Claude Code hoặc Codex và nói:

> Dùng skill video-remake-vi dựng lại video `D:\video.mp4` bằng giọng Việt, khung 9:16.

Agent tự đi qua 8 bước. Mỗi lúc có thể xem tiến độ:

```powershell
python scripts/vremake_cli.py status --job <thư-mục-job>
```

Lệnh này in **BƯỚC TIẾP** (việc cần làm và lệnh chạy) hoặc **XONG** khi video đã render và qua rà soát.

Kết quả trong `job/<tên-video>/`:

| File | Nội dung |
|---|---|
| `final.mp4` | Video tiếng Việt hoàn chỉnh |
| `report.md` | Bảng cảnh (thời gian, ý, thẻ animation, chuyển cảnh) và kết quả rà soát |
| `transcript.json`, `ideas.json`, `script.vi.md` | Lời gốc, danh sách ý, kịch bản tiếng Việt |
| `fidelity.json` | Kết quả kiểm ý độc lập |
| `narration.wav`, `timing.json` | Giọng đọc và mốc thời gian từng câu |
| `shotlist.json`, `remotion/` | Kịch bản cảnh và dự án Remotion (mở bằng `npx remotion studio`) |

Thời gian: video ~2–3 phút mất khoảng 15–50 phút tuỳ máy và agent.

## Chất lượng đã kiểm

Skill đã qua 6 lượt nghiệm thu trên 3 video thật (2 khung 9:16, 1 khung 16:9), 3 lượt do Claude chạy và 3 lượt do
Codex chạy; cả 6 lượt đạt **8/8 tiêu chí** khi chấm độc lập (giữ ý, ngôn ngữ, giọng đọc, hình ảnh, không lặp thẻ,
cổng kiểm ý, rà soát, tài liệu). Chi tiết: [test-report.md](test-report.md).

Giới hạn đã biết:

- Rà soát xem ảnh tĩnh giữa mỗi cảnh, không nghe lại giọng đọc.
- Thẻ animation lấy từ demo mẫu; đôi khi còn sót chi tiết trang trí của mẫu (biểu tượng, sóng âm) — `lint_cards.py`
  và vòng rà soát bắt phần lớn, không phải tất cả.

## Phát triển

```powershell
# chạy test (dùng Python của bản cài)
~/.video-remake-vi/venv/Scripts/python.exe -m pytest -q
```

Cấu trúc:

| Thư mục | Nội dung |
|---|---|
| `SKILL.md` | Điểm vào của skill: vòng lặp `status` → làm BƯỚC TIẾP |
| `skills/` | Skill con: transcribe, faithful-rewrite, narrate, compose |
| `scripts/` | CLI (`vremake_cli.py`), chép lời, đọc, nhập thẻ (`import_card.py`), kiểm cảnh, lint chữ, rà soát |
| `remotion/` | Mẫu dự án Remotion (DemoStage, phụ đề, font tiếng Việt) |
| `prompts/`, `schemas/` | Prompt cho phiên kiểm ý/rà soát và JSON schema |
| `dict/` | Từ điển phát âm |
| `tests/` | Kiểm thử pytest |

## Giấy phép

- Mã nguồn của dự án này: **MIT** — xem [LICENSE](LICENSE).
- Các thành phần bên thứ ba (video-shotcraft, VieNeu-TTS, faster-whisper, Remotion, ffmpeg, font…) giữ giấy phép
  riêng — xem [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Lưu ý **Remotion** miễn phí cho cá nhân và tổ chức
  nhỏ; công ty lớn hơn cần mua giấy phép công ty của Remotion.
- Video bạn tạo ra thuộc về bạn, nhưng **nội dung gốc thuộc tác giả video gốc**: hãy chỉ dựng lại video bạn có quyền
  sử dụng, và ghi nguồn khi đăng lại.
