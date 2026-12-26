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

Trước khi làm, agent hỏi một lần về **nhận diện kênh** (câu nào bạn đã nói trong yêu cầu thì bỏ qua):

| Câu hỏi | Mặc định / giới hạn |
|---|---|
| Tên kênh | hiện ở intro và outro |
| Chèn logo không? File ảnh, góc nào, cỡ bao nhiêu | góc trên-phải, 12% cạnh ngắn; hiện suốt phần nội dung |
| Intro đầu video mấy giây, tiêu đề gì | 1–6 giây (gợi ý 2–3); tiêu đề mặc định là tên kênh; có sẵn tiếng tự sinh khớp hiệu ứng (`--no-intro-sound` để tắt) |
| Outro kêu gọi theo dõi mấy giây, câu gì, có đọc thành tiếng không | 2–10 giây (gợi ý 4–5); đọc bằng cùng giọng |

Có thể nói sẵn luôn, ví dụ:

> … khung 9:16, kênh "Casio Toán Vui", logo `D:\logo.png` góc trên phải, intro 2,5 giây, outro 5 giây
> câu "Theo dõi kênh để xem thêm mẹo Casio nhé!".

Không muốn gì thì nói "không cần logo/intro/outro". Đổi ý sau khi làm xong:
`python scripts/vremake_cli.py brief --job <thư-mục-job> --outro 6 --outro-text "…"` rồi để agent dựng lại.

![Intro, logo góc và outro kêu gọi theo dõi](docs/images/vi-du-nhan-dien-kenh.jpg)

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
| `outro.wav` | Câu kêu gọi theo dõi ở outro (nếu chọn đọc thành tiếng) |
| `shotlist.json`, `remotion/` | Kịch bản cảnh và dự án Remotion (mở bằng `npx remotion studio`) |
| `segments/` | Các đoạn hình đã render (mỗi cảnh một đoạn) — để sửa cảnh nào chỉ render lại cảnh đó |
| `addons/`, `final-base.mp4` | Phần thêm sau khi xong (nếu có) và bản `final.mp4` trước khi chèn |
| `review/sheets/` | Bảng gộp ảnh các cảnh (6 cảnh một tấm) dùng khi rà soát |

Thời gian: video ~2–3 phút mất khoảng 15–50 phút tuỳ máy và agent.

**Thêm nội dung khi video đã xong** (vd. một đoạn hướng dẫn gần cuối): nói với agent `thêm đoạn … vào sau cảnh S15`.
Agent đọc và render **riêng phần thêm** rồi chèn vào `final.mp4` (`scripts/addon.py`) — không đọc lại, không render
lại cả video. Bản trước khi chèn giữ ở `final-base.mp4`.

## Kiểu người minh họa

![Dàn nhân vật vẽ phẳng, mỗi người một bộ đồ cố định](docs/images/nguoi-minh-hoa.jpg)

Chọn phong cách "tranh phẳng có người minh họa" khi muốn kể chuyện bằng nhân vật thay vì thẻ chữ (video học tập, giới thiệu
dự án). Skill có sẵn 12 kiểu trang phục, 15 dáng tay, 9 nét mặt, 6 phông nền và hơn 50 đồ vật; mỗi nhân vật giữ nguyên bộ đồ và
kiểu tóc suốt video, đổi nét mặt và cử chỉ đúng lúc lời nhắc tới. Quy tắc vẽ và cách dùng:
[skills/compose/nguoi-minh-hoa.md](skills/compose/nguoi-minh-hoa.md).

## Token và tối ưu

Đo trên cùng một video 3 phút (35 cảnh, Claude Opus làm phiên chính, Sonnet làm phiên con), mỗi bản chạy một lần:

| | v1.2.0 | v1.3.0 |
|---|---|---|
| Lượt gọi | 225 | **59** |
| Tổng token | 35,6 triệu | **4,35 triệu** |
| – đọc lại bộ nhớ đệm | 33,7 triệu | 3,8 triệu |
| – token mới + viết ra | 1,9 triệu | 0,56 triệu |
| Thời gian | 65 phút | 28 phút (bản cũ chạy cùng lúc việc khác, chỉ để tham khảo) |

Tiền hay hạn mức giảm ít hơn tổng token, vì phần giảm nhiều nhất là đọc lại bộ nhớ đệm (loại rẻ). Chi phí lớn là do mỗi
lượt gọi đều đọc lại toàn bộ ngữ cảnh, nên v1.3.0 cắt số lượt gọi và giữ ngữ cảnh mỗi phiên con dưới ~60k.

Skill đã được tối ưu cho đúng các chỗ đó:

| Tối ưu | Tác dụng |
|---|---|
| **Gói đề bài tự đủ** (`plan_shots.py`, `packs/`) | Mỗi lô ~9 cảnh đọc một file là đủ: lời, mốc giờ, ý hình, mẫu mã |
| **Bộ khối dựng sẵn** (`shots/kit.tsx`) | Thẻ, ô chat, cửa sổ mã, biểu tượng… nên mỗi cảnh chỉ khoảng 2 KB mã |
| **Bộ người minh họa** (`shots/art.tsx`, `things.tsx`) | Người, nhà cửa, đồ vật vẽ phẳng dùng lại được, không phải vẽ lại từng cảnh |
| **Lệnh gộp** (`--check`, `--finish`) | Một lệnh kiểm cả lô; một lệnh render + báo cáo + đề bài rà |
| **Phiên con gọn** (`agents/vremake-canh.md`) | Chỉ 4 công cụ: ngữ cảnh nền ~5k thay vì ~47k token |
| **Render theo đoạn** (`segments/`) | Sửa cảnh nào chỉ render lại cảnh đó rồi ghép (không nén lại); bản không nhạc dùng lại hình |
| **Khoá đoạn theo phụ thuộc thật** | Lần theo `import` của từng cảnh; file chứa nhiều cảnh chỉ tính khối của đúng cảnh → sửa 5 cảnh trong file chung chỉ render lại 5 đoạn (trước đây: cả 16) |
| **Phần thêm** (`addon.py`) | Thêm đoạn mới vào video đã xong: đọc + render ~25 s nội dung mới và ghép ~1 phút, thay vì đọc lại + render lại cả video ~25 phút |
| **Rà soát phần đổi** | Từ vòng 2 người rà chỉ xem cảnh đã sửa, kèm lỗi cũ; cảnh khác giữ kết quả |
| **Bảng gộp ảnh** | 6 cảnh một tấm thay vì mở từng ảnh (cả lúc tự kiểm lẫn lúc rà) |
| **Sửa cảnh theo lô bằng phiên con** | Mỗi lô ~8 cảnh một phiên mới; phiên chính không đọc mã thẻ, ngữ cảnh luôn gọn |
| **Lệnh gộp, ít output** | Nhập cả lô thẻ một lệnh, dò chữ theo cảnh, render chạy tới khi xong rồi in một dòng |

## Chất lượng đã kiểm

Skill đã qua 6 lượt nghiệm thu trên 3 video thật (2 khung 9:16, 1 khung 16:9), 3 lượt do Claude chạy và 3 lượt do
Codex chạy; cả 6 lượt đạt **8/8 tiêu chí** khi chấm độc lập (giữ ý, ngôn ngữ, giọng đọc, hình ảnh, không lặp thẻ,
cổng kiểm ý, rà soát, tài liệu). Chi tiết: [test-report.md](test-report.md).

## Mức độ giống bản gốc

Đo trên 7 lượt chạy thật (6 lượt nghiệm thu + 1 lượt chạy thử), 3 video nguồn: hai video tiếng Việt (2:46 và 1:30)
và một video tiếng Anh (0:30).

### Lời thoại: giữ ý, không chép chữ

| Lượt | Nguồn | Ý giữ được | Trùng chữ với lời gốc | Từ vựng gốc còn lại | Số từ (mới / gốc) | Thời lượng (mới / gốc) |
|---|---|---|---|---|---|---|
| A1 | Việt, 2:46 | **48/48** | 77% | 83% | 0,92 | 1,01 |
| C1 | Việt, 2:46 | **59/59** | 61% | 75% | 0,99 | 1,11 |
| Thử | Việt, 2:46 | **54/54** | 68% | 79% | 1,01 | 1,10 |
| A2 | Việt, 1:30 | **31/31** | 55% | 58% | 0,87 | 0,92 |
| C2 | Việt, 1:30 | **35/35** | 48% | 59% | 1,01 | 1,02 |
| A3 | Anh, 0:30 | **9/9** | — (dịch) | — | 1,22 | 0,94 |
| C3 | Anh, 0:30 | **10/10** | — (dịch) | — | 1,38 | 1,05 |

- **Ý giữ được**: số ý của video gốc có mặt trong kịch bản mới, **đúng nghĩa và đúng thứ tự**. Một phiên agent độc lập
  đối chiếu từng ý (trích lời gốc ↔ trích lời mới); cả 7 lượt đều **100%**, không ý nào thiếu, sai hay thêm. Cổng này
  cũng được thử phá: xoá một ý khỏi kịch bản thì cả 6 lượt nghiệm thu đều bị chặn lại.
- **Trùng chữ**: tỉ lệ chuỗi từ giống nhau giữa lời gốc và lời mới (so khớp theo thứ tự từ). Với nguồn tiếng Việt,
  48–77%: câu được **viết lại** cho gọn và rõ, giữ thuật ngữ và tên riêng, không chép nguyên văn. Nguồn tiếng Anh thì là
  bản dịch nên không so được.
- **Độ dài**: lời mới dài 0,87–1,38 lần lời gốc (tiếng Việt thường cần nhiều từ hơn tiếng Anh); thời lượng video mới
  bằng 0,92–1,11 lần bản gốc.

### Giọng đọc

- Giọng có sẵn của VieNeu-TTS (không nhái giọng người trong video gốc), tốc độ **1,12** ở cả 7 lượt.
- Âm lượng **−14,1 đến −14,7 LUFS** (mục tiêu −14 LUFS, mức chuẩn hoá phổ biến của các nền tảng video trực tuyến).

### Hình ảnh: dựng mới hoàn toàn

| Lượt | Khung | Độ phân giải | Số cảnh | Thẻ animation khác nhau | Cảnh liền nhau trùng chuyển cảnh | Rà soát cuối (nặng / nhẹ) |
|---|---|---|---|---|---|---|
| A1 | 9:16 | 1080×1920, 60 fps | 48 | 48/48 | 0 | 0 / 14 |
| C1 | 9:16 | 1080×1920, 60 fps | 53 | 53/53 | 0 | 2 / 9 |
| Thử | 9:16 | 1080×1920, 60 fps | 48 | 48/48 | 0 | 0* / 13 |
| A2 | 16:9 | 1920×1080, 60 fps | 28 | 28/28 | 0 | 0 / 17 |
| C2 | 16:9 | 1920×1080, 60 fps | 28 | 28/28 | 0 | 0 / 7 |
| A3 | 9:16 | 1080×1920, 60 fps | 8 | 8/8 | 0 | 0 / 4 |
| C3 | 9:16 | 1080×1920, 60 fps | 9 | 9/9 | 0 | 0 / 4 |

- **Không dùng lại khung hình nào của video gốc**: mọi cảnh là motion graphics dựng mới từ thư viện video-shotcraft, chữ
  trên hình là tiếng Việt lấy từ kịch bản. Video gốc chỉ dùng để lấy lời và bằng chứng thời điểm.
- Mỗi cảnh một thẻ animation riêng, không lặp trong cùng video; hai cảnh liền nhau không dùng cùng kiểu chuyển cảnh.
- "Nặng" là lỗi phải sửa trước khi giao (sai nội dung, chữ sai dấu, lộ chữ/biểu tượng của mẫu, chữ bị cắt); "nhẹ" là
  góp ý thẩm mỹ. C1 dừng ở giới hạn 3 vòng rà với 2 lỗi nặng còn lại. *Lượt thử: 4 lỗi nặng của các vòng rà đã được
  sửa và kiểm bằng ảnh tĩnh, chưa rà lại lần cuối.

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
