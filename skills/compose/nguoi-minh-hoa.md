# Kiểu người minh họa (tranh phẳng có nhân vật)

Dùng khi `JOB/design.md` có cụm **"người minh họa"**. `plan_shots.py` tự chép toàn bộ file này vào gói đề bài; chỗ nào
mâu thuẫn với "Quy tắc hình" của gói thì theo file này. Khung 16:9.

## Phong cách
- Người vẽ phẳng: đầu tròn to, thân gọn, tay chân nét dày bo tròn, mảng màu đặc, **không viền đen, không đổ khối**; bóng chỉ
  là một vệt mờ dưới chân. Mặt đơn giản (mắt chấm, lông mày, miệng), cảm xúc đọc được ngay cả khi thu nhỏ.
- Người luôn sống: tự thở, tự chớp mắt, tay đổi dáng mượt. Nền sáng, màu dịu; chỉ một vật nổi bật mỗi lúc.
- Mỗi cảnh kể một tình huống bằng NGƯỜI và VẬT: ai, làm gì, ở đâu. Chữ chỉ là nhãn 1–5 từ, tối đa 5 nhãn cùng lúc.
- **Mỗi nhân vật một bộ đồ, một kiểu tóc, một màu áo suốt video.** Khai báo một lần rồi dùng lại (xem dưới). Hai nhân vật
  khác nhau ít nhất hai thứ trong: màu áo, kiểu tóc, kính, mũ; đừng chỉ đổi màu áo.
- Người là hình minh họa: không vẽ giống người thật có tên, không gán lời hay thành tích cho người thật.

## Dàn nhân vật
Tạo `src/shots/cast.tsx` trong job TRƯỚC khi chia lô, ghi tên các nhân vật vào `JOB/design.md`, mọi cảnh import từ đó:
```tsx
import React from 'react';
import { C, Person } from './art';
type PP = React.ComponentProps<typeof Person>;
export const Nam: React.FC<PP> = (p) => <Person wear="tee" top="#2f7fc2" bottom={C.navy} hair="short" {...p} />;
export const Nu: React.FC<PP> = (p) => <Person wear="shirt" top={C.yellow} bottom={C.navy} hair="long" {...p} />;
export const Ban: React.FC<PP> = (p) => <Person wear="tee" top="#7a5bb5" bottom="#3c4657" hair="short" hairC="#6b4530" glasses {...p} />;
export const Co: React.FC<PP> = (p) => <Person wear="shirt" top={C.teal} bottom={C.navy} hair="bun" glasses {...p} />;
```
Vai phụ: bác sĩ `wear="coat" top={C.teal} hair="bun"` · công nhân `wear="overall" top="#e9a13b" hat="hard"` · nông dân `wear="baba" top="#7b5a3f" hat="non"`
· quản lý `wear="suit" top={C.navy} glasses` · cụ già `wear="baba" top="#7b5a3f" hair="old" hairC="#dcdbd8"` · trẻ em thêm `kid`.

## Bố cục và diễn xuất
- Vùng hình 1680×620, gốc (0,0) ở góc trên trái, nền do `Stage` vẽ tràn khung. Chân người ở y = 600–612. Phụ đề che từ y = 650;
  tiêu đề nằm trên y = −20: không đặt vật ngoài khoảng 0…625.
- Người cao 400 × s. Người chính s = 0,85–1,1; đám đông 0,55–0,75; hai người cạnh nhau cách ≥ 210 × s. Nhãn không che mặt.
- Lấp đều bề ngang. Có màn hình, thẻ, cửa sổ (`Box`, `Ico` của kit) thì người đứng cạnh nhìn vào (`look`) và chỉ tay (`to="point"`).
- Khớp lời bằng `cue(p.sentences, 'đúng nguyên văn cụm chữ')` (trả về giây trong cảnh, sai chữ thì báo lỗi): vật xuất hiện,
  đổi `mood`, đổi `pose → to` theo `k` đúng lúc lời nhắc tới. Trước đó cảnh vẫn có sẵn người và nơi chốn.
- `C.red`/`v="bad"` chỉ cho điều sai, cũ, bị cấm. Không máu me, không cảnh gây sợ.
- Chữ nằm trong `Art` (SVG `<text>`) mà đổi cỡ theo thời gian sẽ bị giật: dùng `Note` hoặc chữ HTML ngoài `Art`.
- `id` của Vig, Globe, Bars phải duy nhất (`s<số cảnh>…`).

## Bộ khối (đủ ở đây, không cần mở file nguồn)
```ts
import { T, mix, pr } from './kit';
import { Art, At, C, Cloud, Note, Palm, Person, Stage, Star, Tree, cue, dk, useT } from './art';
import { Desk, Paper, School } from './things'; // tên đầy đủ ở mục Đồ vật
import type { ShotProps } from '../types';
```
- `<Stage {...p} headline="…" kicker="…" bg="sky|room|plain|city|court|wild">{(t, B) => (<>…</>)}</Stage>`: thay cho `Scene`; t = GIÂY từ đầu cảnh. sky = đồi cỏ, room = trong phòng, city = phố, court = phòng xử án, wild = núi đồi, plain = nền trung tính.
- `<Art>…</Art>`: tấm SVG phủ vùng hình, chứa mọi hình vẽ. `Note` và chữ HTML đặt SAU `Art`.
- `<At x y s flip r p from='pop|up|down|left|right|fade' o>hình</At>`: mọi hình có gốc ở GIỮA CHÂN, vẽ lên trên; `p` = tiến độ vào (0 = chưa có).
- `<Person x y s flip p seed wear top bottom hair hairC hat hatC beard glasses mask pose to k mood look walk sit bare kid hold holdL skin tie/>`
  - wear: tee shirt suit robe(áo choàng thẩm phán) coat(bác sĩ) fur stripe(tù nhân) aodai police overall(thợ) dress baba(bà ba). hair: short long bun bob wild old none. hat: non(nón lá) helmet police hard(mũ bảo hộ) grad(mũ cử nhân) crown. mask: doctor robber.
  - pose/to: idle wave point up hips think hold give shrug cry salute fold push desk read, hoặc `[[xTrái,yTrái],[xPhải,yPhải]]` (vị trí hai bàn tay so với chân; vai ở (±52,−270)); `k` 0..1 chuyển từ pose sang to. Tay "phải" là tay ở bên x dương; muốn quay sang trái thì `flip` hoặc `look` âm.
  - mood: happy laugh calm sad angry worry wow sleep talk. look −1..1. sit = ngồi: chân vẫn chạm đất ở y, mặt ghế cao 95·s (tự vẽ ghế sau lưng người). kid = trẻ con (thấp hơn). hold/holdL = hình đặt ở bàn tay phải/trái (gốc tại bàn tay).
- `<Note x y s=42 v='white|accent|hot|ok|bad' r p w>chữ</Note>`: nhãn giấy, x y là TÂM; bề ngang ≈ 0,56·s·số ký tự + 1,1·s. Chữ ≥ 34.
- Đồ vật (rộng×cao, gốc giữa chân; "TÂM" = gốc ở tâm):
  Gov{ghost,flag} trụ sở nhà nước 600×440 · Home{wall,roof} 280×250 · Hut 260×220 · Factory 380×280 · School 380×270 · Hospital 300×280 · Stall{c} sạp chợ 280×250 · Fence{n,c,p} rộng n·34 cao 100 · Tree · Palm · Flag{w}
  Desk{w=640} cao 190 · Stack{n} chồng giấy · Quiz{done,seed} TÂM 250×330 · Paper{w=200,h=260,n dòng,title "A|B" xuống dòng,ts cỡ chữ,seal 0..1 đóng dấu,sign 0..1 ký,p,c} TÂM · Book{c,label "A|B",star} 160×206 · Envelope{cash} TÂM 160×104 · Passport TÂM 120×164
  Bike{c,spin} xe máy 270×190, đầu bên phải; người lái: `<Person x={-30} y={-22} s={0.72} sit look={1} pose={[[40,-196],[128,-214]]}/>` trong cùng `At` · Car{c,dent} 320×140 · Digger{a góc cần} 340×230
  Cow{c} 300×200 · Hen 130×130 · Boar · Pig{c} ống heo 220×160 · Rice{w} lúa · Feast mâm trái cây 300×110 · Pot bình gốm 90×120
  Scales{tilt,left,right} cân 280×300 · Gavel{hit 0 giơ..1 gõ} 240×110 · Bars{id,children} song sắt 230×250 · Shield{c,crack 0..1,star} TÂM 150×180 · Light{on:'red'|'yellow'|'green'} đèn giao thông 90×336 · Sign{boards:[[chữ,'l'|'r',màu]],w} cột biển 330 · Podium 160×180 · Ballot{drop 0..1} hòm phiếu 190×170
  Coin{r=28,label} TÂM · Cash{n} xấp tiền 150×50 · Clock{h,arc} TÂM r100 · Cal{big,small,c} tờ lịch TÂM 180×190 · Globe{r=110,id} TÂM · Mag kính lúp TÂM r80 · Puzzle{c,l,r,label "A|B",ink} TÂM 240×240 (cạnh nhau cách 240) · Bulb{on} 100×140 · Buoy phao TÂM · Water{w,h} gốc giữa MÉP TRÊN · Fire đống lửa 170×170 · Flame{seed} ngọn lửa 120×140 · Bolt tia chớp TÂM · Virus{c} TÂM r60 · Speaker{on} loa kéo 130×260 · Guitar TÂM · Baby em bé quấn khăn 170×90 · Shake{a,b} bắt tay TÂM 340×110
  Vig{r=130,c,id,ground,children} khung tròn TÂM chứa một tranh nhỏ (gốc tranh ở tâm khung).
- Màu `C`: ink sky hill grass leaf earth wall floor wood woodD stone stoneD roof cream yellow red navy teal blue skin skinD hair gray water pink gold. `dk(màu, 20)` = đậm hơn.
- Thiếu vật nào thì tự vẽ bằng path SVG phẳng cùng phong cách (mảng màu đặc, bo tròn, không viền đen, bóng = `T.ink` opacity 0,1).

## Ví dụ một cảnh
```tsx
export const S01: React.FC<ShotProps> = (p) => {
  const lo = cue(p.sentences, 'gần hết giờ'), xong = cue(p.sentences, 'nộp bài');
  return (
    <Stage {...p} headline="Nộp bài đúng hạn" bg="room">{(t) => (<>
      <Art>
        <At x={420} y={606} p={pr(t, 0, 0.4)}><Desk w={560} /></At>
        <Nam x={860} y={606} look={-1} pose="think" to="up" k={pr(t, xong, 0.35)} mood={t > xong ? 'laugh' : t > lo ? 'worry' : 'calm'} />
        <Co x={1360} y={606} look={-1} pose="hips" p={pr(t, xong - 0.4, 0.4)} />
      </Art>
      <Note x={420} y={230} v="ok" p={pr(t, xong, 0.35, 'back')}>Đã nộp</Note>
    </>)}</Stage>);
};
```
