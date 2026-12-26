// Bộ tranh phẳng có người minh họa. Mọi hình có gốc (0,0) ở GIỮA CHÂN, vẽ lên trên (y âm), đặt bằng <At x y s>.
// Cách dùng và quy tắc phong cách: skills/compose/nguoi-minh-hoa.md (sửa API ở đây thì sửa cả đó).
import React from 'react';
import { useCurrentFrame, useVideoConfig } from 'remotion';
import { Scene, T, mix, pr } from './kit';
import type { Sentence, ShotProps } from '../types';

export const C = {
  ink: '#1c2b41', // mực riêng: tranh luôn nền sáng, không theo theme.json (theme tối có chữ trắng)
  sky: '#d6e8ee', hill: '#bdd6d6', hill2: '#a6c8c0', grass: '#b9d1a0', grassD: '#8fb57d', leaf: '#5f9b63', earth: '#d8bd90',
  wall: '#f6ecd9', wallD: '#ecdcc0', floor: '#d9b98a', wood: '#b4743f', woodD: '#8a552c', stone: '#cdd6d8', stoneD: '#a7b4b9',
  roof: '#c8523a', roofD: '#a43f2b', cream: '#fff7e6', yellow: '#f3b23c', red: '#c8372b', navy: '#27425f', teal: '#17657d', blue: '#5b9bc0',
  skin: '#f2c49d', skinD: '#dc9d72', hair: '#2c2321', gray: '#c4c3bf', white: '#ffffff', water: '#7dbfd2', pink: '#e98f7d', gold: '#d99a2b',
};
/** Đậm hơn: pha c với màu mực. */
export const dk = (c: string, pct = 14) => `color-mix(in srgb, ${C.ink} ${pct}%, ${c})`;
export const useT = () => useCurrentFrame() / useVideoConfig().fps;
/** Giây (từ đầu cảnh) mà lời đọc tới cụm chữ này. Sai chữ → báo lỗi ngay khi chụp. */
export const cue = (ss: Sentence[], words: string) => {
  for (const s of ss) { const i = s.text.indexOf(words); if (i >= 0) return s.start + ((s.end - s.start) * i) / s.text.length; }
  throw new Error(`Không thấy «${words}» trong lời của cảnh`);
};

/** Tấm SVG phủ vùng hình (toạ độ = vùng hình), vẽ tràn ra ngoài được. */
export const Art: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <svg style={{ position: 'absolute', left: 0, top: 0, width: '100%', height: '100%', overflow: 'visible' }}>{children}</svg>);
type From = 'pop' | 'up' | 'down' | 'left' | 'right' | 'fade';
/** Đặt một hình: chân ở (x,y), cỡ s, lật, xoay r độ, p = tiến độ vào cảnh. */
export const At: React.FC<{ x?: number; y?: number; s?: number; flip?: boolean; r?: number; p?: number; from?: From; o?: number; children: React.ReactNode }> =
  ({ x = 0, y = 0, s = 1, flip, r = 0, p = 1, from = 'pop', o = 1, children }) => {
    if (p <= 0) return null;
    const d = (1 - p) * 160, k = from === 'pop' ? p : 1;
    const [dx, dy] = { pop: [0, 0], up: [0, d], down: [0, -d], left: [-d * 2, 0], right: [d * 2, 0], fade: [0, 0] }[from];
    return <g transform={`translate(${x + dx} ${y + dy}) rotate(${r}) scale(${(flip ? -1 : 1) * s * k} ${s * k})`} opacity={Math.min(1, p * 2) * o}>{children}</g>;
  };

// ───────────── Nhân vật ─────────────
type P2 = [number, number];
const POSES = {
  idle: [[-61, -152], [61, -152]], wave: [[-61, -152], [98, -356]], point: [[-61, -152], [168, -278]], up: [[-86, -374], [86, -374]], hips: [[-46, -178], [46, -178]],
  think: [[20, -204], [16, -290]], hold: [[-26, -206], [26, -206]], give: [[-61, -152], [130, -222]], shrug: [[-106, -228], [106, -228]], cry: [[-17, -332], [17, -332]],
  salute: [[-61, -152], [40, -368]], fold: [[34, -214], [-34, -206]], push: [[104, -262], [122, -236]], desk: [[-46, -196], [52, -196]], read: [[-34, -226], [34, -226]],
} satisfies Record<string, [P2, P2]>;
export type Pose = keyof typeof POSES;
export type Mood = 'happy' | 'laugh' | 'calm' | 'sad' | 'angry' | 'worry' | 'wow' | 'sleep' | 'talk';
export type Wear = 'tee' | 'shirt' | 'suit' | 'robe' | 'coat' | 'fur' | 'stripe' | 'aodai' | 'police' | 'overall' | 'dress' | 'baba';
export type Hair = 'short' | 'long' | 'bun' | 'bob' | 'wild' | 'old' | 'none';
export type Hat = 'non' | 'helmet' | 'police' | 'hard' | 'grad' | 'crown';

const elbow = ([sx, sy]: P2, [hx, hy]: P2, dir: number): P2 => {
  const dx = hx - sx, dy = hy - sy, d = Math.hypot(dx, dy) || 1, k = Math.sqrt(Math.max(0, 66 * 66 - (d * d) / 4));
  const px = -dy / d, py = dx / d, s = py + 0.6 * dir * px > 0 ? 1 : -1;
  return [(sx + hx) / 2 + s * k * px, (sy + hy) / 2 + s * k * py];
};
const Line: React.FC<{ d: string; c: string; w: number; o?: number }> = ({ d, c, w, o }) =>
  <path d={d} fill="none" stroke={c} strokeWidth={w} strokeLinecap="round" strokeLinejoin="round" opacity={o} />;

const HAIR_BACK: Partial<Record<Hair, string>> = {
  long: 'M-49 -340C-58 -412 58 -412 49 -340L58 -258Q34 -240 0 -246Q-34 -240 -58 -258Z', bob: 'M-50 -344C-58 -410 58 -410 50 -344L54 -300Q30 -286 0 -290Q-30 -286 -54 -300Z',
  wild: 'M-50 -340C-64 -424 64 -424 50 -340L66 -282L46 -292L44 -262L24 -282L0 -262L-24 -282L-44 -262L-46 -292L-66 -282Z',
};
const FRINGE = 'M-47 -318C-57 -384 -28 -403 0 -403C28 -403 57 -384 47 -318C46 -348 34 -372 3 -384C-30 -372 -45 -348 -47 -318Z';
const HAIR_FRONT: Record<Hair, string> = {
  short: 'M-46 -332C-56 -376 -34 -404 2 -403C38 -403 56 -374 46 -332C45 -346 43 -356 37 -368C20 -362 -4 -363 -24 -376C-28 -364 -42 -352 -46 -332Z',
  long: FRINGE, bun: FRINGE, bob: 'M-47 -334C-56 -388 -28 -402 0 -402C28 -402 56 -388 47 -334C44 -352 42 -364 37 -369Q0 -361 -37 -369C-42 -364 -44 -352 -47 -334Z',
  wild: 'M-48 -330C-60 -386 -30 -406 0 -406C30 -406 60 -386 48 -330L40 -366L25 -361L10 -378L-8 -361L-24 -376L-38 -358Z',
  old: 'M-45 -322C-56 -340 -54 -368 -40 -374C-44 -356 -42 -340 -45 -322ZM45 -322C56 -340 54 -368 40 -374C44 -356 42 -340 45 -322Z', none: '',
};

const Face: React.FC<{ mood: Mood; look: number; t: number; seed: number; glasses?: boolean; mask?: 'doctor' | 'robber'; beard?: string }> = ({ mood, look, t, seed, glasses, mask, beard }) => {
  const dx = look * 13, shut = mood === 'sleep' || (t + seed * 1.37) % 3.6 < 0.13;
  const [a, b] = { happy: [-355, -354], laugh: [-358, -355], calm: [-353, -353], talk: [-355, -354], sad: [-359, -350], worry: [-361, -350], angry: [-346, -357], wow: [-362, -362], sleep: [-353, -352] }[mood];
  const mouth = { happy: 'M-13 -4Q0 11 13 -4', laugh: '', calm: 'M-9 0Q0 5 9 0', talk: '', sad: 'M-11 7Q0 -6 11 7', worry: 'M-12 4Q-6 -4 0 2Q6 8 12 1', angry: 'M-11 6Q0 -4 11 6', wow: '', sleep: 'M-6 0Q0 4 6 0' }[mood];
  return (
    <g>
      {beard ? <path d={`M${-36 + dx * 0.5} -318Q${dx} -316 ${36 + dx * 0.5} -318Q${36 + dx * 0.4} -268 ${dx} -262Q${-36 + dx * 0.4} -268 ${-36 + dx * 0.5} -318Z`} fill={beard} opacity={0.96} /> : null}
      {[-1, 1].map((e) => <ellipse key={e} cx={e * 27 + dx * 0.7} cy={-317} rx={9} ry={6} fill="#e5735c" opacity={0.3} />)}
      {[-1, 1].map((e) => (shut ? <Line key={e} d={`M${e * 17 + dx - 6} -334q6 5 12 0`} c={C.ink} w={3.6} />
        : <ellipse key={e} cx={e * 17 + dx} cy={-334} rx={mood === 'wow' ? 6 : 5} ry={mood === 'wow' ? 8 : 6.6} fill={C.ink} />))}
      {[-1, 1].map((e) => <Line key={e} d={`M${e * 9 + dx} ${a}Q${e * 18 + dx} ${Math.min(a, b) - 4} ${e * 26 + dx} ${b}`} c={C.hair} w={4.6} />)}
      <Line d={`M${dx * 1.35 + look * 3} -330q${look < 0 ? -6 : 6} 9 ${look < 0 ? 2 : -2} 11`} c={C.skinD} w={3.6} />
      <g transform={`translate(${dx} -306)`}>
        {mouth ? <Line d={mouth} c={beard ? '#f0b9a0' : C.ink} w={4.4} /> : mood === 'wow' ? <ellipse cy={2} rx={6.5} ry={9} fill="#7a2b28" />
          : mood === 'laugh' ? <path d="M-15 -6Q0 -2 15 -6Q12 13 0 13Q-12 13 -15 -6Z" fill="#7a2b28" /> : <ellipse cy={1} rx={8.5} ry={2 + 6 * Math.abs(Math.sin(t * 11 + seed))} fill="#7a2b28" />}
      </g>
      {glasses ? <g fill="none" stroke={C.ink} strokeWidth={3.4}><circle cx={-17 + dx} cy={-333} r={12.5} /><circle cx={17 + dx} cy={-333} r={12.5} /><path d={`M${-4.5 + dx} -334h9`} /></g> : null}
      {mask === 'doctor' ? <path d={`M${-30 + dx} -326Q${dx} -334 ${30 + dx} -326L${26 + dx} -298Q${dx} -286 ${-26 + dx} -298Z`} fill="#a9d5dd" /> : null}
      {mask === 'robber' ? <path d={`M-45 -352Q0 -362 45 -352L44 -326Q${dx} -334 -44 -326ZM${-17 + dx} -346a8 8 0 100 15a8 8 0 000 -15ZM${17 + dx} -346a8 8 0 100 15a8 8 0 000 -15Z`} fill={C.ink} fillRule="evenodd" /> : null}
    </g>
  );
};

const HatArt: React.FC<{ hat: Hat; c?: string }> = ({ hat, c }) => ({
  non: <g><Line d="M-36 -356Q-30 -292 0 -286Q30 -292 36 -356" c={C.pink} w={4} /><path d="M-92 -362Q0 -334 92 -362L7 -448Q0 -455 -7 -448Z" fill="#ecd8a4" /><path d="M0 -453Q6 -453 7 -448L92 -362Q46 -348 6 -348Z" fill="#dcc387" /><Line d="M-52 -394Q0 -378 52 -394M-28 -420Q0 -412 28 -420" c="#c9ad6d" w={3} /></g>,
  helmet: <g><Line d="M-44 -344Q-34 -290 0 -286Q34 -290 44 -344" c={C.ink} w={4} /><path d="M-54 -342Q-62 -416 0 -418Q62 -416 54 -342Q44 -358 0 -358Q-44 -358 -54 -342Z" fill={c ?? C.red} /><path d="M-12 -417Q0 -419 12 -417L14 -358Q0 -359 -14 -358Z" fill={C.cream} /></g>,
  police: <g><path d="M-62 -386Q-56 -424 0 -426Q56 -424 62 -386L46 -366H-46Z" fill={c ?? '#d8b26c'} /><path d="M-47 -380H47V-364H-47Z" fill={C.red} /><path d="M-48 -365Q0 -340 48 -365Q0 -374 -48 -365Z" fill={C.ink} /><Star x={0} y={-394} r={12} /></g>,
  hard: <g><path d="M-49 -360Q-50 -412 0 -413Q50 -412 49 -360Z" fill={c ?? C.yellow} /><path d="M-9 -416H9V-360H-9Z" fill={dk(c ?? C.yellow)} /><rect x={-60} y={-368} width={120} height={13} rx={6} fill={dk(c ?? C.yellow, 10)} /></g>,
  grad: <g><path d="M-42 -392V-358Q0 -344 42 -358V-392Z" fill={dk(C.navy, 40)} /><path d="M-76 -396L0 -424L76 -396L0 -368Z" fill={C.navy} /><Line d="M0 -396L58 -388V-352" c={C.yellow} w={4} /></g>,
  crown: <path d="M-38 -370L-46 -416L-20 -396L0 -426L20 -396L46 -416L38 -370Q0 -360 -38 -370Z" fill={C.yellow} />,
}[hat]);

export const Star: React.FC<{ x: number; y: number; r: number; c?: string }> = ({ x, y, r, c = C.yellow }) => (
  <path d={Array.from({ length: 10 }, (_, i) => { const a = (i * Math.PI) / 5 - Math.PI / 2, q = i % 2 ? r * 0.4 : r; return `${i ? 'L' : 'M'}${(x + q * Math.cos(a)).toFixed(1)} ${(y + q * Math.sin(a)).toFixed(1)}`; }).join('') + 'Z'} fill={c} />);

const TORSO = 'M-30 -291Q-55 -289 -57 -262L-46 -150Q0 -138 46 -150L57 -262Q55 -289 30 -291Q0 -277 -30 -291Z';
const Outfit: React.FC<{ wear: Wear; top: string; skin: string; tie?: string }> = ({ wear, top, skin, tie = C.red }) => {
  const v = <path d="M-17 -291L0 -262L17 -291Q0 -281 -17 -291Z" fill={skin} />;
  switch (wear) {
    case 'shirt': return <g>{v}<path d="M-19 -293L-26 -274L-5 -262L0 -272ZM19 -293L26 -274L5 -262L0 -272Z" fill={dk(top, 8)} /><Line d="M0 -260V-146" c={dk(top, 16)} w={3} /></g>;
    case 'suit': return <g><path d="M-20 -292L0 -222L20 -292Q0 -280 -20 -292Z" fill="#fff" /><path d="M-6 -282H6L4 -272L9 -236L0 -224L-9 -236L-4 -272Z" fill={tie} /><path d="M-20 -292L-38 -266L-28 -256L-34 -250L-1 -206L0 -222ZM20 -292L38 -266L28 -256L34 -250L1 -206L0 -222Z" fill={dk(top, 26)} /><circle cx={2} cy={-186} r={4} fill={dk(top, 45)} /></g>;
    case 'robe': return <g><path d="M-30 -291Q-62 -288 -64 -256L-80 -34Q0 -18 80 -34L64 -256Q62 -288 30 -291Q0 -277 -30 -291Z" fill={top} /><path d="M-14 -290L0 -240L14 -290Q0 -280 -14 -290Z" fill="#fff" /><Line d="M-24 -290L-3 -236V-26M24 -290L3 -236V-26" c={C.gold} w={5} /></g>;
    case 'coat': return <g><path d="M-30 -291Q-58 -288 -59 -260L-60 -86Q0 -74 60 -86L59 -260Q58 -288 30 -291Q0 -277 -30 -291Z" fill="#fff" /><path d="M-18 -291L0 -232L18 -291Q0 -281 -18 -291Z" fill={top} /><Line d="M0 -232V-80" c={C.stone} w={3.4} /><Line d="M-20 -288Q-24 -232 -8 -226M20 -288Q26 -240 20 -216" c={C.navy} w={4} /><circle cx={20} cy={-212} r={7} fill={C.stoneD} /><rect x={-46} y={-140} width={28} height={5} rx={2} fill={C.stone} /></g>;
    case 'fur': return <g><path d={TORSO} fill={skin} /><path d="M-57 -262Q-55 -289 -30 -291L52 -214L46 -150L54 -112L36 -122L22 -104L4 -120L-14 -104L-30 -122L-50 -110L-46 -150Z" fill={top} /><g fill={dk(top, 34)}><ellipse cx={-30} cy={-244} rx={8} ry={6} /><ellipse cx={-4} cy={-218} rx={7} ry={6} /><ellipse cx={-26} cy={-190} rx={8} ry={6} /><ellipse cx={20} cy={-184} rx={9} ry={6} /><ellipse cx={-6} cy={-152} rx={7} ry={6} /><ellipse cx={30} cy={-146} rx={7} ry={5} /></g></g>;
    case 'stripe': return <g>{[-268, -240, -212, -184, -158].map((y) => <Line key={y} d={`M${-51 + (y + 268) * -0.02} ${y}H${51 + (y + 268) * 0.02}`} c={C.stoneD} w={11} />)}</g>;
    case 'aodai': return <g><path d="M-46 -164L-62 -44Q-28 -34 0 -40Q28 -34 62 -44L46 -164Z" fill={top} /><Line d="M0 -150V-42" c={dk(top)} w={3} /><path d="M-15 -304H15L17 -286Q0 -278 -17 -286Z" fill={top} /><Line d="M4 -286Q34 -268 46 -240" c={dk(top, 24)} w={3.4} /></g>;
    case 'police': return <g>{v}<path d="M-19 -293L-26 -274L-5 -262L0 -272ZM19 -293L26 -274L5 -262L0 -272Z" fill={dk(top, 10)} /><path d="M-55 -276L-34 -290L-28 -282L-52 -266ZM55 -276L34 -290L28 -282L52 -266Z" fill={C.red} /><path d="M-47 -164H47L46 -148Q0 -138 -46 -148Z" fill={C.ink} /><rect x={-9} y={-162} width={18} height={14} rx={3} fill={C.yellow} /><path d="M-36 -238H-14V-216H-36ZM14 -238H36V-216H14Z" fill={dk(top, 10)} /></g>;
    case 'overall': return <g><path d="M-32 -236H32L40 -150Q0 -138 -40 -150Z" fill={C.navy} /><Line d="M-26 -232L-34 -286M26 -232L34 -286" c={C.navy} w={11} /><rect x={-16} y={-214} width={32} height={24} rx={4} fill={dk(C.navy, 40)} /></g>;
    case 'dress': return <path d="M-45 -166L-68 -72Q0 -56 68 -72L45 -166Z" fill={top} />;
    case 'baba': return <g>{v}<Line d="M0 -262V-146" c={dk(top, 26)} w={3} /><g fill={dk(top, 34)}><circle cx={0} cy={-238} r={4} /><circle cx={0} cy={-206} r={4} /><circle cx={0} cy={-176} r={4} /></g></g>;
    default: return <path d="M-18 -292Q0 -268 18 -292Q0 -281 -18 -292Z" fill={skin} />;
  }
};

/** Người đứng cao 400 (cả tóc). pose→to theo k (0..1): tay chuyển động mượt. walk = đang bước. sit = ngồi. hold = vật ở tay phải. */
export const Person: React.FC<{ x?: number; y?: number; s?: number; flip?: boolean; r?: number; p?: number; from?: From; wear?: Wear; top?: string; bottom?: string; skin?: string; tie?: string;
  hair?: Hair; hairC?: string; hat?: Hat; hatC?: string; beard?: boolean; glasses?: boolean; mask?: 'doctor' | 'robber'; pose?: Pose | [P2, P2]; to?: Pose | [P2, P2]; k?: number; mood?: Mood;
  look?: number; walk?: boolean; sit?: boolean; bare?: boolean; kid?: boolean; hold?: React.ReactNode; holdL?: React.ReactNode; seed?: number }> =
  ({ x = 0, y = 0, s = 1, flip, r, p = 1, from = 'up', wear = 'tee', top = C.teal, bottom = C.navy, skin = C.skin, tie, hair = 'short', hairC = C.hair, hat, hatC, beard, glasses, mask,
    pose = 'idle', to, k = 0, mood = 'happy', look = 0, walk, sit, bare, kid, hold, holdL, seed = 1 }) => {
    const t = useT(), w = walk ? Math.sin(t * 8 + seed) : 0, lift = walk ? Math.cos(t * 8 + seed) : 0;
    const a = typeof pose === 'string' ? POSES[pose] : pose, b = to ? (typeof to === 'string' ? POSES[to] : to) : a;
    const breath = Math.sin(t * 2.1 + seed * 2) * 1.6, dy = (sit ? 62 : 0) + (walk ? Math.abs(w) * -5 : 0);
    const hand = (i: 0 | 1): P2 => {
      const wob = to && k > 0.05 && k < 1 ? 0 : 1;
      return [mix(a[i][0], b[i][0], k) + (walk && a === POSES.idle ? (i ? -w : w) * 30 : Math.sin(t * 1.7 + seed + i * 2) * 2.2 * wob), mix(a[i][1], b[i][1], k) + breath + (pose === 'wave' && i ? Math.sin(t * 9) * 5 : 0)];
    };
    const L = hand(0), R = hand(1), shL: P2 = [-43, -265 + breath * 0.6], shR: P2 = [43, -265 + breath * 0.6], eL = elbow(shL, L, -1), eR = elbow(shR, R, 1);
    const short = wear === 'tee' || wear === 'dress' || wear === 'overall' || wear === 'fur', naked = wear === 'fur';
    const slv = wear === 'coat' ? '#eef3f4' : dk(wear === 'fur' ? skin : top, 9), pants = wear === 'stripe' ? '#eef1f0' : wear === 'overall' ? C.navy : bottom;
    const bareLeg = bare || naked || wear === 'dress', leg = bareLeg ? skin : pants, shoe = naked ? skin : wear === 'suit' || wear === 'police' || wear === 'robe' ? C.ink : dk(bottom, 45);
    const foot = (e: 1 | -1): P2 => (sit ? [e * 34, -8 - dy] : [e * 23 + e * w * 34, -10 - Math.max(0, e * lift) * (walk ? 16 : 0) - dy]);
    const arm = (sh: P2, e: P2, h: P2) => (
      <g>
        <Line d={`M${sh}L${e}L${h}`} c={short ? skin : slv} w={short ? 23 : 28} />
        {short && !naked ? <Line d={`M${sh}L${mix(sh[0], e[0], 0.62)} ${mix(sh[1], e[1], 0.62)}`} c={slv} w={31} /> : null}
      </g>);
    const palm = (h: P2) => <circle cx={h[0]} cy={h[1]} r={14.5} fill={skin} />;
    return (
      <At x={x} y={y} s={s * (kid ? 0.72 : 1)} flip={flip} r={r} p={p} from={from}>
        <ellipse cx={0} cy={-2} rx={62} ry={9} fill={C.ink} opacity={0.13} />
        <g transform={`translate(0 ${dy})`}>
          {HAIR_BACK[hair] ? <path d={HAIR_BACK[hair]} fill={hairC} transform={kid ? 'translate(0 60) scale(1.22)' : undefined} /> : null}
          {([-1, 1] as const).map((e) => { const f = foot(e); return (
            <g key={e}>
              <Line d={sit ? `M${e * 20} -160L${e * 36} -118L${f[0]} ${f[1] - 12}` : `M${e * 20} -160L${f[0]} ${f[1] - 12}`} c={leg} w={36} />
              <path d={`M${f[0] - 20 + look * 5} ${f[1] + 10}q-3 -22 18 -22q24 0 27 16q1 6 -6 6Z`} fill={shoe} />
            </g>); })}
          <g transform={`translate(0 ${breath * 0.4})`}>
            {wear === 'fur' ? null : <path d={TORSO} fill={wear === 'stripe' ? '#eef1f0' : top} />}
            <Outfit wear={wear} top={top} skin={skin} tie={tie} />
            {wear === 'fur' || wear === 'robe' || wear === 'coat' ? null : <path d="M18 -288Q55 -288 57 -262L46 -150Q32 -146 22 -145Z" fill={C.ink} opacity={0.06} />}
          </g>
          <g transform={`${kid ? 'translate(0 60) scale(1.22) ' : ''}translate(0 ${breath}) rotate(${look * 2 + Math.sin(t * 1.3 + seed) * 1.2} 0 -290)`}>
            <path d="M-14 -306H14V-284Q0 -274 -14 -284Z" fill={C.skinD} />
            {hair === 'bun' ? <circle cx={0} cy={-406} r={22} fill={hairC} /> : null}
            <circle cx={-44} cy={-334} r={9} fill={skin} /><circle cx={44} cy={-334} r={9} fill={skin} />
            <path d="M-45 -346C-45 -400 45 -400 45 -346C45 -308 24 -288 0 -288C-24 -288 -45 -308 -45 -346Z" fill={skin} />
            <Face mood={mood} look={look} t={t} seed={seed} glasses={glasses} mask={mask} beard={beard ? hairC : undefined} />
            {HAIR_FRONT[hair] ? <path d={HAIR_FRONT[hair]} fill={hairC} /> : null}
            {hat ? <HatArt hat={hat} c={hatC} /> : null}
          </g>
          {arm(shL, eL, L)}{holdL ? <g transform={`translate(${L})`}>{holdL}</g> : null}{palm(L)}
          {arm(shR, eR, R)}{hold ? <g transform={`translate(${R})`}>{hold}</g> : null}{palm(R)}
        </g>
      </At>
    );
  };

// ───────────── Cảnh nền ─────────────
export const Cloud: React.FC<{ c?: string }> = ({ c = '#fff' }) => <path d="M-90 0Q-104 -40 -60 -44Q-50 -84 -6 -72Q30 -98 58 -58Q104 -56 96 0Z" fill={c} />;
export const Tree: React.FC<{ c?: string; seed?: number }> = ({ c = C.leaf, seed = 1 }) => { const t = useT(); return (
  <g><path d="M-13 0Q-6 -60 -10 -130H12Q8 -60 16 0Z" fill={C.woodD} /><g transform={`rotate(${Math.sin(t * 0.9 + seed) * 1.6} 0 -120)`}>
    <path d="M-92 -150Q-108 -218 -50 -238Q-30 -296 26 -276Q86 -276 88 -216Q116 -168 74 -134Q36 -106 0 -118Q-60 -104 -92 -150Z" fill={c} /><path d="M26 -276Q86 -276 88 -216Q116 -168 74 -134Q36 -106 0 -118Q70 -170 26 -276Z" fill={C.ink} opacity={0.1} /></g></g>); };
export const Palm: React.FC<{ seed?: number }> = ({ seed = 1 }) => { const t = useT(); return (
  <g><path d="M-14 0Q10 -120 -4 -262H12Q28 -120 16 0Z" fill={C.woodD} /><g transform={`translate(4 -262) rotate(${Math.sin(t * 0.8 + seed) * 2.4})`} fill={C.leaf}>
    {[-164, -128, -92, -52, -16, 18].map((a, i) => <path key={a} d="M0 0Q62 -40 142 6Q70 -4 0 0Z" transform={`rotate(${a})`} fill={i % 2 ? C.leaf : dk(C.leaf)} />)}</g></g>); };

export type Bg = 'sky' | 'wild' | 'room' | 'plain' | 'city' | 'court';
const Backdrop: React.FC<{ bg: Bg }> = ({ bg }) => {
  const t = useT();
  const full = (c: string) => <rect x={-120} y={-200} width={1920} height={1080} fill={c} />;
  const clouds = (o = 1) => [[-60, 150, 0.9], [860, -104, 0.8], [1090, 10, 1.05]].map(([x, y, s], i) => <At key={i} x={x + t * (5 + i * 2)} y={y} s={s} o={o}><Cloud /></At>);
  if (bg === 'wild') return (<Art>{full('#f7e8cb')}<circle cx={1240} cy={-30} r={78} fill="#f6cf7f" />
    <path d="M-120 470L140 150L300 330L470 90L760 460L930 260L1130 450L1360 190L1560 400L1800 230V640H-120Z" fill="#e3caa2" /><path d="M470 90L560 206L500 236L452 196L410 226Z" fill="#fff8ea" />
    <path d="M-120 480Q260 380 640 470T1280 440T1800 470V880H-120Z" fill="#cbb77f" /><path d="M-120 548Q840 500 1800 548V880H-120Z" fill="#b7a869" /></Art>);
  if (bg === 'room') return (<Art>{full(C.wall)}<rect x={-120} y={-200} width={1920} height={190} fill={C.wallD} opacity={0.5} /><rect x={-120} y={516} width={1920} height={24} fill={C.wood} /><rect x={-120} y={540} width={1920} height={340} fill={C.floor} />
    {[620, 710].map((y) => <Line key={y} d={`M-120 ${y}H1800`} c={dk(C.floor, 9)} w={4} />)}</Art>);
  if (bg === 'court') return (<Art>{full('#efe0c8')}<rect x={-120} y={150} width={1920} height={390} fill="#c08a55" />{Array.from({ length: 9 }, (_, i) => <rect key={i} x={-84 + i * 214} y={186} width={170} height={300} rx={8} fill="#b17a46" />)}
    <rect x={-120} y={134} width={1920} height={22} fill="#99673a" /><rect x={-120} y={540} width={1920} height={340} fill="#a06d3f" /></Art>);
  if (bg === 'plain') return (<Art>{full(T.bg)}<circle cx={1500} cy={-40} r={330} fill={C.sky} opacity={0.7} /><circle cx={40} cy={520} r={260} fill={C.sky} opacity={0.6} /><path d="M-120 560Q840 520 1800 560V880H-120Z" fill="#d5e3e4" /></Art>);
  return (<Art>{full(C.sky)}<circle cx={1180} cy={-84} r={66} fill="#fbe1a0" />{clouds()}
    {bg === 'city' ? <g fill={C.hill}>{[[-120, 190], [60, 300], [210, 230], [370, 350], [560, 250], [760, 320], [930, 210], [1100, 330], [1290, 260], [1450, 370], [1620, 280]].map(([x, h], i) => <g key={i}><rect x={x} y={540 - h} width={150 + (i % 3) * 18} height={h} />
      {Array.from({ length: 6 }, (_, k) => <rect key={k} x={x + 26 + (k % 2) * 58} y={566 - h + Math.floor(k / 2) * 54} width={30} height={28} fill={C.sky} opacity={0.8} />)}</g>)}</g>
      : <><path d="M-120 440Q160 300 500 420T1120 400T1800 380V640H-120Z" fill={C.hill} /><path d="M-120 500Q300 400 760 480T1800 450V640H-120Z" fill={C.hill2} /></>}
    {bg === 'city' ? <><rect x={-120} y={540} width={1920} height={340} fill={C.stone} /><rect x={-120} y={640} width={1920} height={240} fill="#8b99a3" /></> : <><path d="M-120 546Q840 508 1800 546V880H-120Z" fill={C.grass} /><g fill={C.grassD} opacity={0.55}>{[[20, 604], [330, 640], [980, 652], [1330, 612], [1660, 646], [640, 676]].map(([x, y]) => <path key={x} d={`M${x} ${y}q4 -20 -8 -30q14 6 15 22q2 -22 14 -34q-6 18 -3 34q6 -12 18 -16q-12 10 -10 24Z`} />)}</g></>}</Art>);
};

// ───────────── Khung cảnh ─────────────
/** Khung cảnh có tranh nền tràn khung. children(t, B) như Scene. */
export const Stage: React.FC<Omit<ShotProps, 'children'> & { headline?: string; kicker?: string; bg?: Bg; children: (t: number, B: { w: number; h: number }) => React.ReactNode }> =
  ({ headline, kicker, bg = 'sky', children, ...p }) => (
    <Scene {...p}>{(t, B) => (
      <>
        <Backdrop bg={bg} />
        {children(t, B)}
        <div style={{ position: 'absolute', left: 0, bottom: B.h + 26, opacity: pr(t, 0.05, 0.4), transform: `translateY(${(1 - pr(t, 0.05, 0.4)) * 24}px)` }}>
          {kicker ? <div style={{ display: 'inline-block', fontSize: 30, fontWeight: 800, color: '#fff', background: T.accent, borderRadius: 10, padding: '5px 18px', marginBottom: 12 }}>{kicker}</div> : null}
          <div style={{ color: C.ink, fontSize: 66, fontWeight: 800, lineHeight: 1.1, letterSpacing: '-0.02em' }}>{headline}</div>
        </div>
      </>)}</Scene>);

/** Nhãn giấy: tâm ở (x,y); v = màu; r = nghiêng; p = nảy ra. */
export const Note: React.FC<{ x: number; y: number; s?: number; v?: 'white' | 'accent' | 'hot' | 'ok' | 'bad'; r?: number; p?: number; w?: number; o?: number; children: React.ReactNode }> = ({ x, y, s = 42, v = 'white', r = 0, p = 1, w, o = 1, children }) => (p <= 0 ? null :
  <div style={{ position: 'absolute', left: x, top: y, width: w, transform: `translate(-50%, -50%) rotate(${r}deg) scale(${mix(0.5, 1, p)})`, opacity: Math.min(1, p * 2) * o, fontSize: s, fontWeight: 800, lineHeight: 1.18, whiteSpace: w ? 'normal' : 'nowrap',
    textAlign: 'center', padding: `${s * 0.26}px ${s * 0.56}px ${s * 0.3}px`, borderRadius: s * 0.3, background: v === 'white' ? '#fff' : T[v], color: v === 'white' || v === 'hot' ? C.ink : '#fff', boxShadow: `0 ${s * 0.15}px 0 rgba(28,43,65,.16)` }}>{children}</div>);
