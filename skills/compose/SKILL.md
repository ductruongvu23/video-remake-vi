---
name: video-remake-compose
description: Dựng lại video từ kịch bản tiếng Việt đã lồng tiếng (timing.json) bằng thẻ cảnh quay của video-shotcraft và Remotion, có thể chèn quay màn hình Playwright; mỗi thẻ animation chỉ làm chủ đạo một lần, hai cảnh liền nhau không trùng chuyển cảnh. Bước cuối của video-remake-vi. Compose a narrated Vietnamese explainer with non-repeating shotcraft motion cards.
---

# Dựng cảnh bằng video-shotcraft

`ROOT` = thư mục gói `video-remake-vi`; `PY` = python trong `~/.video-remake-vi/venv`;
`SC` = thư mục video-shotcraft (trường `shotcraft_dir` trong `~/.video-remake-vi/config.json`).
Điều kiện: `JOB/narration.wav` và `JOB/timing.json` đã có (bước đọc xong).

Chạy ở chế độ **tự do sáng tác tự động** của video-shotcraft (không dừng hỏi từng giai đoạn). Chỉ dừng hỏi
người dùng ở các điểm dừng bắt buộc bên dưới. Tỉ lệ khung lấy từ `JOB/job.json` (`aspect`, mặc định `9:16`).

## 1. Đọc quy tắc của video-shotcraft (một lần mỗi job)

Đọc `SC/SKILL.md` (mục 核心理念), `SC/references/aesthetic-rules.md`, và lướt `SC/references/sequences/`.
Những điều bắt buộc giữ:

- Mỗi cảnh chỉ một động tác chính; thông tin quan trọng hiện xong phải **đứng yên ≥ 0,5 s** cho người xem đọc.
- Không rải hiệu ứng phát sáng/glint hàng loạt; không lắc toàn khung quá 3 lần cả video.
- Dựng bằng thẻ: phải dùng **đúng mã demo TSX** của thẻ (mục `参考实现`), chỉ thay chữ, màu, kích thước;
  không hạ thông số được đánh dấu "已知坑 / 命门".
- Hiệu ứng tất định: cấm `Math.random()` / `Date.now()`; dùng hàm ngẫu nhiên có seed của demo.

Ghi `JOB/design.md` **trước khi chia lô** (phiên con đọc file này để thống nhất màu; thiếu thì mỗi lô tự chọn màu một
kiểu): bảng màu (nền, chữ, nhấn), font **hỗ trợ tiếng Việt** (mặc định Be Vietnam Pro qua
`@remotion/google-fonts/BeVietnamPro`, không dùng font của demo nếu thiếu dấu tiếng Việt), lý do chọn theo chủ đề video.

## 2. Phân cảnh → `JOB/shotlist.json`

Mỗi ý (`idea_id` trong `timing.json`) → **1–2 cảnh**. Ý quá ngắn (< 1,5 s, không đủ cho một động tác + 0,5 s đứng yên)
→ gộp vào cảnh của ý liền trước hoặc liền sau (`idea_ids` của cảnh chứa cả hai), không tạo cảnh riêng. Cảnh kéo dài từ lúc câu đầu của ý bắt đầu tới lúc ý kế tiếp
bắt đầu (cảnh cuối kéo hết lời đọc + 0,8 s). Các cảnh liền mạch: `shots[i].end == shots[i+1].start`, cảnh đầu từ 0.

Với mỗi cảnh, xác định loại nội dung (danh sách, so sánh, con số/thống kê, các bước thao tác, công thức, trích dẫn,
khái niệm, kết luận) rồi chọn thẻ:

```
PY ROOT/scripts/card_index.py --job JOB [--category data|typography|camera|effects|interaction|ui-entrance|...]
```

Bảng chỉ liệt kê thẻ **chưa dùng**. Bảng dài (~120 thẻ, ~30 KB) → ghi ra file (`> JOB/cards.md`) rồi chỉ in cột tên, loại
và vài chữ đầu cột công dụng để chọn; đừng cắt dòng khi ghi file (cột `styles` cần cho `style_key`). Chọn thẻ hợp với nội dung và năng lượng (mở đầu và kết mạnh, giữa có nhịp nghỉ).
Mở file thẻ (cột `card file`, đường dẫn tương đối với `SC`) đọc **toàn văn**, rồi mở thư mục demo ở mục `参考实现`.

Cấp gốc (schema `ROOT/schemas/shotlist.schema.json`): `{"aspect": <lấy từ job.json>, "fps": 60, "shots": [...]}`.
Mọi trường dưới đây đều **bắt buộc**; trường không dùng ghi `null` (cảnh card: `"clip": null`).

Trường mỗi cảnh: `id` (`S01`, `S02`…), `idea_ids`, `start`, `end`, `kind` (`card`|`playwright`), `card` (tên thẻ),
`style_key` (một key trong `styles` của thẻ), `transition_in`, `clip` (chỉ với playwright, đường dẫn tương đối với JOB).

`transition_in` chọn trong: `cut`, `fade`, `slide-left`, `slide-up`, `zoom-in`, `zoom-out`, `blur-in`, `wipe-right`,
`iris`, `tilt-in`. Hai cảnh liền nhau không được trùng.

## 3. Quay màn hình (khi cần)

Chỉ dùng `kind: "playwright"` khi ý nói về một trang web/công cụ minh hoạ được bằng thao tác thật, hoặc người dùng yêu cầu.

1. Trang có dữ liệu thật/nhạy cảm (tài khoản, dữ liệu cá nhân, khoá API) → dựng **trang giả lập** HTML tĩnh trong
   `JOB/mock/` với dữ liệu hư cấu. Không đăng nhập tài khoản thật nào.
2. Viết `JOB/clips/<tên>.steps.json` (các thao tác `goto`, `click`, `type`, `press`, `hover`, `scroll`, `wait`, mỗi bước
   có `label`), rồi:
   ```
   node ROOT/scripts/record_playwright.mjs --script JOB/clips/<tên>.steps.json --out JOB/clips/<tên>.mp4 --size 1280x800
   ```
   Mẹo: `goto` chờ trang `load` rồi chờ yên mạng tối đa 5 s (trang như GitHub không bao giờ yên mạng); phần tử bị ẩn
   (bản desktop/mobile cùng có trong trang) → thêm ` >> visible=true` vào selector, hoặc chọn theo `href`. Muốn
   giới thiệu chính dự án/repo → quay thẳng trang thật (README, file chính) thay vì vẽ lại bằng đồ hoạ.
3. `JOB/clips/<tên>.actions.json` cho mốc từng thao tác. Khớp với lời đọc: trong component cảnh, dùng
   `<ClipShot startFrom={...}>` (hoặc tự viết cảnh từ thẻ ClipCard/PageCam của shotcraft) sao cho thao tác hiện ra đúng
   lúc câu tương ứng trong `timing.json` nhắc tới.

## 4. Kiểm tra không lặp — bắt buộc trước khi render

```
PY ROOT/scripts/check_shots.py --job JOB
```

Sửa tới khi `ĐẠT`. Lỗi `DUP_CARD` → đổi sang thẻ khác chưa dùng. **Điểm dừng bắt buộc:** nếu không còn thẻ phù hợp
(`remaining_cards` không đủ cho số cảnh cần) → **dừng và hỏi người dùng** (gộp ý vào ít cảnh hơn, hay cho phép dùng
lại thẻ với style khác). Không tự nới quy tắc.

## 5. Cài cảnh vào Remotion

Ghi `JOB/headlines.json` (tiêu đề ngắn 2–6 từ cho mỗi cảnh card, lấy từ câu của ý): `{"S01": "…", "S02": "…"}`, rồi
nhập **cả lô trong một lệnh** (mỗi cảnh in một dòng; cảnh báo chi tiết vào `JOB/import-cards.log`):

```
PY ROOT/scripts/new_project.py --job JOB
PY ROOT/scripts/import_card.py --job JOB --all
```

Nhập lẻ một cảnh (đổi thẻ/kiểu): `import_card.py --job JOB --card <tên thẻ> --shot S01 --headline "…" [--style <style_key>]`.
Script tự làm:

- chép đúng demo TSX của thẻ vào `JOB/remotion/src/shots/cards/<thẻ>/`, cùng `_fixtures/`, `_textures/` một lần;
- **thẻ nhiều kiểu** (vd. `type-assembly-moves` có `SplitTextStagger` / `LetterformDriftAssembly` / `TextOnPath`):
  chọn file component khớp `style_key` của cảnh trong `shotlist.json` (hoặc `--style`). Không khớp được → script dừng
  và liệt kê tên file. Đổi kiểu sau khi đã import → xoá `shots/<id>.tsx` rồi chạy lại; `check_shots.py` báo
  `STYLE_COMPONENT_MISMATCH` nếu cảnh bọc import kiểu khác `style_key`;
- đổi `import ... from 'remotion'` sang `_shim` (chạy demo 30 fps trong khung 60 fps, tự tăng tốc vừa thời lượng cảnh);
- đặt font "Be Vietnam Pro" lên đầu các chuỗi font;
- chép ảnh trang mẫu vào `public/textures/live/` nếu demo cần;
- tạo `shots/<id>.tsx` bọc demo trong `<DemoStage>` (đặt demo 16:9 vào khung đã chọn, dải tiêu đề phía trên, chừa 20% dưới cho phụ đề);
- đăng ký `shots/index.ts`;
- in cảnh báo `!` cho chữ cứng/thương hiệu còn sót.

Sau đó **sửa bản sao demo** trong `cards/<thẻ>/` — **sửa tay từng cảnh**, mở file ra đọc. **Không** viết script tự
động thay chữ hàng loạt (regex/AST trên nhiều thẻ): lần nghiệm thu trước, cách đó xoá mất chữ JSX, rải từ lặp
("Phân Phân tích"), làm `tsc` lỗi và để sót chữ Anh trong mảng.

### Sửa cảnh theo lô bằng phiên con (tiết kiệm token — mặc định)

Đây là phần tốn nhất: mỗi lệnh đều đọc lại toàn bộ ngữ cảnh, sửa 40–50 cảnh trong phiên chính làm ngữ cảnh phình
~400k và bị đọc lại hàng trăm lần. Giao cho **phiên con mới**, mỗi phiên một lô ~8 cảnh:

```
PY ROOT/scripts/compose_batch.py --job JOB --split                     # → S01-S08, S09-S16, …
PY ROOT/scripts/compose_batch.py --job JOB --shots S01-S08 --print-prompt
```

- Có subagent (Claude Code…): ghi đề bài từng lô ra file (`--print-prompt > JOB/batch-S01-S08.prompt.md`) rồi giao
  cho một subagent mới yêu cầu **trỏ tới file** ("đọc toàn văn file …, nội dung là toàn bộ việc của bạn") kèm 1–2 câu
  về chủ đề video — không dán đề bài vào phiên chính. Chạy tối đa 2 lô song song (các lô không đụng file của nhau);
  Sonnet làm lô đủ tốt. Phiên chính **không mở** mã thẻ — chỉ đọc vài dòng báo cáo của phiên con.
- Không có subagent nhưng có CLI agent: `compose_batch.py --job JOB --shots S01-S08 --run` mở phiên con mới được sửa
  file trong job (in phần cuối câu trả lời; log đầy đủ ở `JOB/batch-*.log`). `--runner auto` (mặc định) thử codex
  trước (sandbox cho mạng để tải font khi chụp ảnh), codex trả rỗng/hết quota thì tự chuyển `claude -p` (model
  `VREMAKE_BATCH_MODEL`, mặc định `sonnet`; chỉ được sửa file và chạy lệnh trong job). Ép một lối: `--runner claude`.
  Chạy lần lượt từng lô.
- Không có cả hai: tự làm từng lô theo đề bài đó, dùng các lệnh `--shots` để output gọn.

Phiên con báo "còn …" hoặc cần đổi thẻ → phiên chính quyết rồi giao lại lô nhỏ hơn (chỉ cảnh đó). Xong mọi lô thì
phiên chính chạy `lint_cards.py --job JOB` (toàn bộ), `tsc`, rồi mục 6.

0. Không thêm mục "ngang hàng" mà lời không nêu: thẻ dạng hàng/lưới (3 thẻ, 4 ô…) mà lời chỉ có 2 thứ → bớt ô
   (căn giữa phần còn lại), không bịa ô thứ ba và không lấy tiêu đề nhóm làm một ô. Không mượn chữ của ý sau.
1. Mọi chữ hiển thị → tiếng Việt **lấy từ câu của ý đó** (rút gọn thành tiêu đề/nhãn, không bịa lệnh/URL mà video
   gốc không nêu). Chữ nằm ở **mọi chỗ**, không chỉ hằng `TEXT`: mảng menu/nav (`['Home','Inbox',…]`), danh sách
   `stats`/`tasks`/`rows`, nhãn tag, `label:`/`title:` trong object, chú thích trục, dòng terminal, chữ JSX giữa thẻ.
2. **Số liệu:** chỉ giữ số có trong kịch bản. Demo dạng dashboard/KPI/biểu đồ đầy số (`$11M`, `92%`, `24 films`…) →
   thay mỗi ô số bằng **nhãn chữ** lấy từ kịch bản (vd. hạng "A", tên mục), hoặc ký hiệu trung tính (✓, ●, thanh không
   ghi số); bỏ ô thừa. Biểu đồ không có số trong lời → bỏ trục số, giữ hình dạng, gắn "MINH HỌA".
3. Bỏ `ShotcraftMark`, `ShotcraftWordmark`, `MARK_PATHS`, `BRAND.name`/`short`/`repo`, chữ "video-shotcraft" (`BRAND.font` và màu `BRAND.ink`/`paper`/`amber` dùng tiếp được).
4. Ảnh trang mẫu (`textures/live/*.png`, có chữ Anh/Trung và thương hiệu thư viện) **không được để lộ** → thay bằng
   component tự vẽ hợp chủ đề (SVG, chữ thật). Nếu trang tự dựng trông như tài liệu/sản phẩm thật mà không có nguồn,
   gắn nhãn "MINH HỌA".
5. **Demo dùng `<DesignStage>`** (`import_card.py` in cảnh báo): demo vẽ trong hệ **480×270** rồi phóng 4× lên 1920.
   Chữ/khối chèn thêm *bên trong* DesignStage phải tính theo hệ 480×270 (cỡ chữ 44 px trên 1920 → `fontSize: 11`;
   `TopicHeading` hay component cỡ 1920 đặt vào đó sẽ to gấp 4 và tràn khung). Muốn dùng cỡ 1920 thì đặt **ngoài**
   `DesignStage` (anh em của nó trong cùng `AbsoluteFill`).
6. Cỡ chữ đủ đọc: khung dọc thu demo ~0,56× → chữ ≥ 44 px trong hệ 1920; khung 16:9 → ≥ 32 px.
7. **Vùng an toàn cho chữ** (phụ đề do khung `Remake` vẽ ở đáy, tối đa 2 dòng):
   - 16:9 (1920×1080): phụ đề 2 dòng chiếm dải **y ≈ 850–1004**, giữa 72% chiều ngang → chữ quan trọng đặt trong
     y ≤ 820 (hoặc sát hai mép trái/phải, ngoài 72% giữa).
   - 9:16 (1080×1920): phụ đề chiếm **y ≈ 1520–1690** → chữ quan trọng trong y ≤ 1480. DemoStage đã chừa 20% dưới;
     chữ chèn thêm trong demo không xuống quá mép dưới dải demo.
8. Trong `shots/<id>.tsx` đặt `headline` và `kicker` (cụm 2–6 từ). Chúng **chỉ hiện ở khung 9:16 và 1:1** (dải trên).
   Ở **16:9** demo phủ kín khung và DemoStage bỏ qua headline — khi đó chữ trong chính demo (mục 1) phải mang thông điệp.
   Demo ít chữ (sóng, cloner, hạt…) ở 16:9 → tự thêm một khối chữ (tiêu đề ngắn từ câu của ý) ở góc trên trái hoặc
   giữa trên, ngoài `DesignStage`, trong vùng an toàn (mục 7), cỡ 56–80 px.
9. **Khung dọc 9:16 / 1:1 — đừng để dải demo 16:9 lọt thỏm giữa màn hình** (zoom 1 chỉ cao ~608 px, trên dưới trống,
   chữ nhỏ). Mỗi cảnh:
   - `zoom` 1.3–1.7 cho nội dung chính phủ gần hết bề ngang (lề ≥ 40 px, không cắt chữ). Cao dải = 608 × zoom; đáy dải
     `1920·bandY + dải/2` ≤ 1400 (phụ đề ở dưới). `bandY` 0.43–0.50. Hàng ngang quá rộng để phóng → xếp lại trong thẻ
     (3 thẻ ngang → 3 hàng dọc, tài liệu trên + nút dưới…), không để bị cắt.
   - `pageBg` = màu nền thẻ (thẻ sáng → kèm `ink` tối cho tiêu đề): trang liền với thẻ, không thành băng sáng cắt ngang.
     Mép trên/dưới dải tự mờ dần; thẻ có khối tối đè lên mép dải → canh cả khối vào trong dải hoặc đổi tông cho liền.
   - Tiêu đề `headline` bám ngay trên dải. Thẻ có sẵn tiêu đề cùng chữ (thêm ở bước 16:9 cho khung ngang) → bỏ một
     trong hai ở khung dọc; thẻ mà dòng tiêu đề là chính hiệu ứng (gạch chân, gõ chữ) → bỏ `headline`.
   - Chữ nhỏ nhất sau phóng ≥ ~24 px trên khung 1080 (≈ 24 / (0,5625 × zoom) px trong toạ độ thẻ).
   Video đã dựng 16:9 mà muốn thêm bản dọc: chép job sang thư mục mới (bỏ `segments`, `stills`, `review`, `final.mp4`),
   đặt `aspect` = `9:16` trong `job.json` và `shotlist.json`, chạy lại `new_project.py`, rồi chỉnh các cảnh theo mục này
   bằng phiên con theo lô. Lời đọc, timing và kiểm ý giữ nguyên.

Dò chữ còn sót (bắt buộc, chạy lại tới khi `SẠCH`):

```
PY ROOT/scripts/lint_cards.py --job JOB [--shots S01-S08] [--max 40]
```

`--shots` chỉ quét các cảnh đó (dùng khi sửa theo lô); in tối đa `--max` dòng.

Script quét `shots/S*.tsx` và các file thẻ mà cảnh thực sự import, báo: `CHU_LA` (từ Latin không có trong kịch bản,
chữ Trung/Nhật), `SO_LIEU` (số không có trong kịch bản; số nguyên ≤ 12 đứng riêng được phép), `LAP_CHU` (chữ lặp),
`THUONG_HIEU`, `ANH_MAU`. Từ hợp lệ không có trong kịch bản (tên riêng, thuật ngữ) → thêm vào `JOB/lint_allow.txt`
(mỗi dòng một từ, `# lý do`). Chuỗi không hiển thị (khoá nội bộ, mảng của nhánh không chạy) → thêm chú thích cuối
dòng `// lint-ok: lý do`. `vremake_cli.py done --step shotlist` từ chối khi lint chưa sạch. Lint chỉ bắt chữ trong mã;
chữ vẽ sẵn trong ảnh và chữ tràn khung vẫn phải xem ảnh tĩnh (mục 6).

DemoStage còn có các prop `zoom`, `bandY`, `bg`, `ink`, `accent`, `pageBg`. Cảnh tự viết thì nhận `ShotProps` (`shot`, `sentences`
tính từ đầu cảnh, `width`, `height`). Cảnh playwright dùng `ClipShot` mặc định, không cần đăng ký.
Phụ đề, lời đọc và chuyển cảnh do khung `Remake` lo — **không** tự vẽ phụ đề trong cảnh.

**Nhận diện kênh** (`job.json → branding`, ghi bằng `vremake_cli.py init/brief`) cũng do khung `Remake` vẽ — **không**
tự vẽ logo/intro/outro trong cảnh: intro chạy trước phần nội dung, logo ở góc suốt phần nội dung, outro (tên kênh, câu
kêu gọi, nút "Theo dõi", tiếng `outro.wav`) sau cùng. `new_project.py` chép logo và `outro.wav` vào `public/`.
- Thời gian trong `shotlist.json`/`timing.json` vẫn tính từ đầu phần nội dung (0 = câu đầu), không cộng intro.
- Logo góc trên: DemoStage tự đẩy headline né logo. Chữ tự chèn thêm ở góc có logo (16:9 hoặc ngoài DemoStage) phải
  chừa ô cỡ `size × cạnh ngắn + 7%` ở góc đó (dùng `useLogoInset()` từ `../Branding` nếu cần).
- Logo góc dưới dễ đè phụ đề — khuyên người dùng chọn góc trên.

Kiểm kiểu: `cd JOB/remotion && npx tsc --noEmit`.

## 6. Tự kiểm từng cảnh

Xuất ảnh tĩnh mọi cảnh trong **một lần chạy** (bundle một lần), rồi **xem bảng gộp**:

```
node ROOT/scripts/render.mjs still --job JOB --shots all --prefix v1
#   → JOB/stills/v1-S01.png … (mỗi cảnh ở 70% thời lượng, đổi bằng --pos) + JOB/stills/v1-sheet-1.jpg, -2.jpg …
```

- Ảnh ở 70% mà mờ/nhoè hay nửa cảnh này nửa cảnh kia thường là đang **chuyển cảnh** hoặc camera đang bay, không phải lỗi:
  chụp thêm `--pos 0.5` (hoặc `--at <giây>`) cho cảnh đó trước khi sửa.
- Chữ mono (terminal, mã) phải là **JetBrains Mono** (DemoStage đã nạp bản có `vietnamese`; `import_card.py` đặt nó lên
  đầu chuỗi font). Tự viết `fontFamily: 'monospace'`/`Menlo`/`Courier` thì mất dấu móc Ư/Ơ → luôn ghi
  `'"JetBrains Mono", monospace'`.

Xem **các bảng gộp** `v1-sheet-*.jpg` (6 cảnh một tấm, nhãn vàng là tên cảnh) — ít ảnh hơn hẳn mở từng ảnh. Cảnh nào
nghi có chữ nhỏ sai thì mới mở ảnh lẻ `v1-<cảnh>.png`. Sửa xong chỉ chụp lại các cảnh đã sửa: `--shots S03,S07 --prefix v2`.

Chụp ở mốc tuỳ ý: `--at 2.5,6.1 --prefix p` (→ `p-<giây>.png`). `--at` tính theo giây của shotlist (job có intro thì tự cộng độ dài intro). Muốn xem chính intro/outro: thêm `--abs`
(giây tuyệt đối của video, ví dụ `--abs --at 1.2` cho intro). Có logo/intro/outro thì xem thêm 1 ảnh intro, 1 ảnh outro
lúc nút đã đổi "Đã theo dõi", và kiểm logo không che tiêu đề.

Xuất **mọi cảnh**, không chọn mẫu. Xem và sửa: chữ tràn/bị cắt, chồng lên phụ đề, chữ sai dấu, chữ lặp, chữ Anh/Trung
còn sót (kể cả trong ảnh), số liệu không có trong lời, khung trống, còn Placeholder đỏ "CHƯA CÀI CẢNH". Sửa xong xuất
lại với `--prefix` mới (`v2`, `v3`…) **chỉ cho các cảnh đã sửa** và xem lại.

Làm tiếp một job dở ở bước này: chạy `vremake_cli.py status --job JOB` — mục **TIẾN ĐỘ** cho biết việc nào đã xong.

## 7. Render và rà soát độc lập

```
PY ROOT/scripts/vremake_cli.py done --job JOB --step shotlist
node ROOT/scripts/render.mjs --job JOB
PY ROOT/scripts/vremake_cli.py report --job JOB
PY ROOT/scripts/run_review.py --job JOB [--has-subagent]
```

`render.mjs` từ chối chạy nếu `check_shots.py` chưa đạt, `shotlist.json` đổi sau lần kiểm, hoặc còn cảnh chưa đăng ký.
Có BGM (`job.json` → `bgm`) thì xuất thêm `final-nobgm.mp4` (dùng lại hình, chỉ trộn tiếng khác).

**Render theo đoạn:** mỗi cảnh (và intro/outro) là một đoạn hình trong `JOB/segments/`, tiếng render riêng, rồi ghép
bằng ffmpeg không nén lại. Lần sau `render.mjs` tự so khoá từng đoạn (mã cảnh, thư mục thẻ, câu thoại, khung chung,
nhận diện kênh) và **chỉ render lại đoạn đã đổi** — sửa 1 cảnh mất vài chục giây thay vì render cả video. `--only S12`
ép render lại một đoạn; `--full` render cả video một lượt như cũ (dùng khi nghi ghép đoạn bị lỗi).

Khoá mã của một cảnh = file cảnh + mọi file nó `import` (lần theo import tương đối, `scripts/seg_deps.mjs`). File
chứa **nhiều cảnh** (`export const S01 …`, `export const S02 …`) vẫn tách được: chỉ khối của đúng cảnh đó và phần chung
của file (import, hàm phụ không export) được tính → sửa S07 không render lại S01–S06 cùng file. Helper dùng chung giữa
các cảnh (vd. `shots/kit.tsx`) chỉ làm render lại **các cảnh import nó**. File khung (Remake, Branding, Subtitles,
transitions, types — lần từ `src/index.ts`, không qua `shots/index.ts`) đổi thì mọi đoạn render lại; đăng ký thêm cảnh ở
`shots/index.ts` không làm đoạn cũ render lại. Muốn tối đa phần dùng lại: helper dùng chung đặt file riêng, sửa ít.

**Chạy render ở tiền cảnh, đợi xong** (đặt timeout của lệnh ≥ 20 phút). Lệnh chỉ in một dòng tóm tắt; tiến độ ở
`JOB/render.log`. Không chạy nền rồi hỏi tiến độ nhiều lần — mỗi lần hỏi là một lượt đọc lại cả ngữ cảnh.
**Không** chuyển hướng output của lệnh vào `JOB/render.log` (`> render.log`, `Tee-Object`): script tự ghi file đó, hai
bên cùng mở → `EBUSY`, render dừng. Cần lưu output thì ghi ra file khác. Agent có giới hạn thời gian một lệnh (vd. 10 phút)
mà render lâu hơn → chạy nền một lần rồi đợi thông báo xong, không hỏi tiến độ.

Bước rà soát **không được bỏ**: chưa rà thì mục "Rà soát độc lập" trong `report.md` còn trống và `status` báo
`BƯỚC TIẾP: review` chứ không `XONG`. Render lại sau khi rà → phải `report` và rà lại.

`report` tạo `JOB/report.md`, trích khung giữa mỗi cảnh vào `JOB/review/` và ghép **bảng gộp**
`JOB/review/sheets/sheet-N.jpg` (người rà xem bảng thay vì từng ảnh). `run_review.py` mở **phiên agent mới**
(codex có đính kèm ảnh, hoặc claude) chấm theo `SC/references/final-review.md` + các điểm bắt buộc (tiếng Việt đúng dấu,
không lộ thương hiệu mẫu, hình khớp lời, không lặp thẻ, bố cục hợp khung); kết quả vào `JOB/review.json` và mục
"Rà soát độc lập" của `report.md`.

- Agent có subagent: `--has-subagent` → script báo cần subagent; chạy `--print-prompt`, giao **nguyên văn** cho một
  subagent mới (cho nó xem các ảnh `JOB/review/*.jpg`), lưu câu trả lời vào file rồi `--from-file <file>`.
- Giao đề bài rà soát cũng **trỏ tới file** (`--print-prompt > JOB/review_prompt.md`, subagent đọc file và tự mở ảnh),
  không dán vào phiên chính.
- Người rà xem **khung giữa cảnh** (`review/<cảnh>.jpg`). Nội dung chính của cảnh phải hiện đủ trước ~45% thời lượng;
  sửa cảnh thì chụp kiểm ở **hai mốc** `--pos 0.5` và `--pos 0.9` (chỉ xem 0.9 thì lỗi giữa cảnh còn nguyên — lần nghiệm
  thu trước mất một vòng rà vì vậy). Cảnh cố ý đi lần lượt qua nhiều khung theo lời (vd. 3 cửa sổ terminal) → nói rõ
  trong yêu cầu cho người rà để khỏi bị chấm "thiếu ý", hoặc cho các khung cùng hiện từ giữa cảnh.
- Thoát 1 (có lỗi `NẶNG`) → sửa **đúng các cảnh bị báo** (lô nhỏ cho phiên con nếu nhiều cảnh), `render.mjs` (chỉ
  render lại đoạn đổi), `report`, rồi `run_review.py`: từ vòng 2 script **chỉ đưa các đoạn đã đổi** cho người rà, kèm lỗi
  cũ của chúng, và giữ nguyên kết quả của các cảnh không đổi (`--full` để rà lại toàn bộ). Tối đa 3 vòng; vẫn còn lỗi
  nặng thì báo người dùng kèm danh sách lỗi. Góp ý "nhẹ" ghi trong báo cáo, không bắt buộc sửa.

## 8. Thêm nội dung vào video đã xong (không render lại cả video)

Thêm câu vào `script.vi.md` rồi đọc lại → mốc mọi câu đổi → mọi đoạn render lại (~15–25 phút). Thay vào đó dựng một
**phần thêm** độc lập rồi chèn vào `final.mp4` tại ranh giới một cảnh:

```
PY ROOT/scripts/addon.py init   --job JOB --name cach-dung --after S15     # JOB/addons/cach-dung/ + script.vi.md mẫu
#   viết JOB/addons/cach-dung/script.vi.md: [I17] …, [I18] … (mã ý tiếp số sau ý cuối của video)
PY ROOT/scripts/narrate.py      --job JOB/addons/cach-dung                  # đọc riêng, cùng giọng và tốc độ
PY ROOT/scripts/addon.py props  --job JOB --name cach-dung --shots S17,S18 [--transitions zoom-in,wipe-right]
#   viết JOB/remotion/src/shots/S17.tsx, S18.tsx như cảnh thường, đăng ký ở shots/index.ts
PY ROOT/scripts/addon.py render --job JOB --name cach-dung --sheet          # clip.mp4 + bảng gộp ảnh để tự kiểm
PY ROOT/scripts/addon.py splice --job JOB                                   # chèn mọi phần thêm vào final.mp4
```

- Một cảnh mỗi ý; ranh giới cảnh tự đặt giữa khoảng lặng. Phần thêm có phụ đề và logo góc như video chính, không intro/outro.
- `splice` giữ bản gốc ở `final-base.mp4` và luôn chèn từ đó → chạy lại không chèn trùng. Render lại video chính
  (`render.mjs` ghi đè `final.mp4`) → chạy lại `splice`. Hình mã hoá lại một lượt khi ghép (~1 phút).
- Rà soát phần thêm: cho phiên rà độc lập xem `addons/<tên>/sheet-*.jpg` cùng lời trong `addons/<tên>/script.vi.md`.

## Tiết kiệm token (áp dụng suốt bước dựng)

- Không in nguyên file lớn vào ngữ cảnh (shotlist.json, timing.json, mã thẻ, log render); đọc đúng đoạn cần.
- Dùng lệnh gộp: `import_card.py --all`, `still --shots …` + bảng gộp, `lint_cards.py --shots … --max …`.
- Lệnh dài (render, still) chạy tiền cảnh tới khi xong, không hỏi tiến độ.
- Việc sửa từng cảnh giao phiên con theo lô (mục 5); phiên chính chỉ điều phối.
