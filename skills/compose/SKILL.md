---
name: video-remake-compose
description: Dựng lại video từ kịch bản tiếng Việt đã lồng tiếng (timing.json) bằng động tác của thẻ video-shotcraft và Remotion, có thể chèn quay màn hình Playwright; mỗi thẻ animation chỉ làm chủ đạo một lần, hai cảnh liền nhau không trùng chuyển cảnh. Bước cuối của video-remake-vi. Compose a narrated Vietnamese explainer with non-repeating shotcraft motion cards.
---

# Dựng cảnh — lối nhanh (mặc định)

`ROOT` = thư mục gói, `PY` = python trong `~/.video-remake-vi/venv`. Cần có `JOB/narration.wav`, `JOB/timing.json`.

**Luật token:** mỗi lượt gọi đọc lại toàn bộ ngữ cảnh, nên *số lượt* là thứ quyết định chi phí. Cả bước dựng–render–rà
của phiên chính làm trong **khoảng 10 lượt**: đúng các lượt dưới đây, gộp mọi lệnh độc lập vào một tin nhắn. Không mở
mã nguồn script, schema, kit, SKILL.md của video-shotcraft hay file thẻ: mọi thứ cần đã nằm trong output của lệnh.

## Lượt 1 — lấy dữ liệu

```
PY ROOT/scripts/plan_shots.py --job JOB --brief
```
In lời + mốc giây và danh sách thẻ gọn.

## Lượt 2 — viết kế hoạch và dựng khung, trong MỘT lệnh/tin nhắn

Viết ba file rồi chạy `PY ROOT/scripts/plan_shots.py --job JOB --build`:

- `JOB/theme.json`: màu, chỉ ghi khoá cần đổi: `bg ink dim line card accent hot ok bad codeBg codeInk codeKey codeStr grid`
  (`grid` = màu lưới nền, vd. `"rgba(61,220,132,.05)"`, rỗng = không lưới). Áp cho mọi cảnh, intro và outro. Chữ trên khối
  `accent/ok/bad` là trắng nên các màu đó phải đủ đậm.
- `JOB/design.md`: **≤ 15 dòng**: phong cách, không khí, điều cấm riêng của video này. Không chép lại mã màu hay quy tắc
  chung (gói đề bài đã có). Chọn kiểu tranh có nhân vật → ghi cụm **người minh họa** kèm tên các nhân vật, và viết
  `src/shots/cast.tsx` sau khi dựng khung, trước khi giao gói (xem `nguoi-minh-hoa.md`); gói tự kèm bộ hình và quy tắc vẽ.
- `JOB/plan.txt`: mỗi cảnh một dòng, đúng thứ tự lời:
  `ý | thẻ[:kiểu] | chuyển cảnh hoặc - | tiêu đề 2–6 từ | nhãn nhỏ hoặc - | hình phải vẽ`
  - 1 ý → 1 cảnh; ý < 1,5 s gộp với ý bên cạnh (`I01,I02`); ý > 9 s có thể tách bằng `I05@2` (bắt đầu từ câu thứ 2).
    Cảnh 3–7 s là đẹp; **ít cảnh hơn = rẻ hơn**, đừng tách vụn.
  - Thẻ không dùng lại. Chọn theo động tác hợp nội dung. Chuyển cảnh để `-` cho script tự xoay vòng.
  - Cột "hình" là chỗ quyết định chất lượng: ghi cụ thể vật gì, nhãn chữ gì, quan hệ gì, thứ gì hiện trước sau. Chỉ lấy
    từ lời; không bịa số liệu, không thêm mục ngang hàng mà lời không nêu.

Script báo lỗi dòng nào thì sửa `plan.txt` rồi chạy lại. Hết thẻ phù hợp → dừng hỏi người dùng. Đạt → in danh sách
`GÓI …` (`JOB/packs/*.md`, ~9 cảnh một gói, tự đủ mọi thứ).

Người dùng đã chọn **duyệt mẫu** → chỉ giao một gói nhỏ 2–3 cảnh (`compose_batch.py --job JOB --shots S01-S03 --pack`), gửi
bảng ảnh cho họ, chờ duyệt rồi mới giao phần còn lại.

## Lượt 3 — giao mọi gói cùng lúc

Trong **một tin nhắn**, mỗi gói một subagent (loại `vremake-canh` nếu có trong danh sách — nhẹ hơn nhiều; không thì loại
thường, model Sonnet), lời giao đúng một câu: «Đọc `<gói>` rồi làm đúng các lượt ghi trong đó.» Các lô không đụng file nhau
và tự xếp hàng khi chụp ảnh. Trong lúc đợi **không làm gì**: không xem tiến độ, không mở ảnh lô; lô nào xong trước thì
trả lời một dòng rồi đợi tiếp.

Không có subagent: `PY ROOT/scripts/compose_batch.py --job JOB --shots S01-S09 --run` (mở `codex`/`claude`), hoặc tự làm
theo từng gói.

## Lượt 4 — kiểm và render trong MỘT lệnh

```
PY ROOT/scripts/compose_batch.py --job JOB --shots S01-S35 --check --finish
```
Dò chữ, kiểm kiểu mọi cảnh, đánh dấu xong, render, tạo `report.md` và ghi `JOB/review_prompt.md`. Lỗi ở bước nào thì dừng ở
bước đó và in lỗi. Chạy **nền** rồi đợi báo xong (5–20 phút), không hỏi tiến độ, không chuyển output vào `JOB/render.log`.

## Lượt 5 — rà độc lập (bắt buộc, không tự chấm)

Một subagent mới (`vremake-canh` hoặc Sonnet): «Đọc `JOB/review_prompt.md`, làm đúng như vậy, ghi câu trả lời vào
`JOB/review_raw_1.txt` rồi trả lời một dòng.» Sau đó:

```
PY ROOT/scripts/run_review.py --job JOB --from-file JOB/review_raw_1.txt
```
Phiên chính **không** tự xem lại các bảng ảnh mà người rà đã xem.

- Thoát 0 → xong, giao video.
- Thoát 1 (lỗi NẶNG) → sửa đúng cảnh bị báo: mở file các cảnh đó trong một lượt, sửa + `--check --finish --only S03,S07`
  trong lượt sau (chỉ render lại đoạn đổi, đề bài rà mới chỉ gồm cảnh đổi), rồi rà lại. Tối đa 3 vòng, vẫn còn thì báo
  người dùng. Góp ý "nhẹ" không bắt buộc sửa.

Không có subagent: `PY ROOT/scripts/run_review.py --job JOB`.

## Khi cần thêm — mở ĐÚNG mục trong `chi-tiet.md`

| Việc | Mục |
|---|---|
| Chèn quay màn hình Playwright (`kind: "playwright"`, sửa trong `shotlist.json` sau `--build`) | 3 |
| Người dùng đòi đúng nguyên demo của thẻ shotcraft | 5 |
| Logo, intro, outro | cuối mục 5 |
| Render theo đoạn, `--full`, xem khung tuỳ ý `--at` | 6, 7 |
| Thêm nội dung vào video đã xong (`addon.py`) | 8 |
| Video đã dựng ngang muốn thêm bản dọc | chép job, đổi `aspect` trong `job.json`, `--build` lại rồi giao gói (cảnh viết theo `B.w`, `B.h`) |
