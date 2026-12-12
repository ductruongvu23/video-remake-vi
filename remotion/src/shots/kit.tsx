// Bộ khối dựng cảnh (lối nhanh của compose): cảnh viết thẳng trong hệ toạ độ của VÙNG HÌNH, thời gian tính bằng GIÂY từ đầu
// cảnh. Màu lấy từ theme.json (JOB/theme.json ghi đè). Mô tả ngắn cho phiên con: KIT_API trong scripts/compose_batch.py —
// sửa API ở đây thì sửa cả đó.
import React from 'react';
import { AbsoluteFill, Easing, useCurrentFrame, useVideoConfig } from 'remotion';
import { loadFont } from '@remotion/google-fonts/BeVietnamPro';
import { loadFont as loadMono } from '@remotion/google-fonts/JetBrainsMono';
import { useLogoInset } from '../Branding';
import type { ShotProps } from '../types';
import theme from './theme.json';

export const T = theme;
const { fontFamily: SANS } = loadFont('normal', { weights: ['600', '700', '800'], subsets: ['vietnamese', 'latin'] });
loadMono('normal', { weights: ['500', '700'], subsets: ['vietnamese', 'latin'] });
export const MONO = '"JetBrains Mono", monospace';

const EASES = {
  out: Easing.bezier(0.16, 1, 0.3, 1),
  inOut: Easing.bezier(0.65, 0, 0.35, 1),
  back: Easing.bezier(0.34, 1.45, 0.64, 1),
  lin: (x: number) => x,
};
export type EaseName = keyof typeof EASES;
/** Tiến độ 0→1 từ giây `start`, kéo dài `dur` giây. */
export const pr = (t: number, start: number, dur = 0.5, ease: EaseName = 'out') =>
  EASES[ease](Math.min(1, Math.max(0, (t - start) / dur)));
export const mix = (a: number, b: number, p: number) => a + (b - a) * p;
export const typed = (text: string, t: number, start: number, cps = 30) =>
  text.slice(0, Math.max(0, Math.floor((t - start) * cps)));
export const rnd = (i: number) => { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };

export const boxOf = (width: number, height: number) => (height > width * 1.2
  ? { x: 48, y: 470, w: width - 96, h: 940 }
  : width > height * 1.2 ? { x: 120, y: 200, w: width - 240, h: 620 } : { x: 48, y: 220, w: width - 96, h: 600 });

/** Khung cảnh: nền, tiêu đề, vùng hình. children nhận (t, B): giây từ đầu cảnh và cỡ vùng hình. */
export const Scene: React.FC<Omit<ShotProps, 'children'> & { headline?: string; kicker?: string;
  children: (t: number, B: { w: number; h: number }) => React.ReactNode }> = ({ width, height, headline, kicker, children }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const inset = useLogoInset();
  const t = frame / fps;
  const b = boxOf(width, height);
  const wide = width > height * 1.2;
  const fs = wide ? 62 : height > width * 1.2 ? 80 : 58;
  const p = pr(t, 0.05, 0.45);
  return (
    <AbsoluteFill style={{ background: T.bg, color: T.ink, fontFamily: SANS, fontWeight: 700, overflow: 'hidden' }}>
      {T.grid ? <AbsoluteFill style={{ backgroundImage: `linear-gradient(${T.grid} 1px, transparent 1px), linear-gradient(90deg, ${T.grid} 1px, transparent 1px)`, backgroundSize: '54px 54px' }} /> : null}
      {headline ? (
        <div style={{ position: 'absolute', left: Math.max(b.x + 8, inset.left), right: Math.max(b.x + 8, inset.right), bottom: height - b.y + (wide ? 28 : 44),
          opacity: p, transform: `translateY(${(1 - p) * 26}px)` }}>
          {kicker ? <div style={{ fontSize: fs * 0.46, letterSpacing: '0.08em', textTransform: 'uppercase', color: T.accent, marginBottom: fs * 0.16 }}>{kicker}</div> : null}
          <div style={{ fontSize: fs, fontWeight: 800, lineHeight: 1.14, letterSpacing: '-0.02em', textWrap: 'balance' }}>{headline}</div>
        </div>
      ) : null}
      <div style={{ position: 'absolute', left: b.x, top: b.y, width: b.w, height: b.h }}>{children(t, b)}</div>
    </AbsoluteFill>
  );
};

type Tone = 'accent' | 'hot' | 'ok' | 'bad';
type Look = 'card' | 'plain' | 'code' | 'ghost' | Tone | `soft-${Tone}`;
/** Màu nhạt: pha c với nền thẻ. */
export const tint = (c: string, pct = 12) => `color-mix(in srgb, ${c} ${pct}%, ${T.card})`;
const deep = (c: string) => `color-mix(in srgb, ${c} 72%, ${T.ink})`;
const look = (v: Look): React.CSSProperties => {
  const solid = (c: string) => ({ background: c, color: '#fff', border: `2px solid ${c}` });
  if (v === 'plain') return {};
  if (v === 'ghost') return { border: `3px dashed ${T.line}`, color: T.dim };
  if (v === 'code') return { background: T.codeBg, color: T.codeInk, border: `2px solid ${T.line}`, fontFamily: MONO };
  if (v === 'card') return { background: T.card, border: `2px solid ${T.line}`, boxShadow: '0 14px 40px rgba(8,16,32,.14)' };
  if (v.startsWith('soft-')) { const c = T[v.slice(5) as Tone]; return { background: tint(c), border: `3px solid ${c}`, color: deep(c) }; }
  return v === 'hot' ? { ...solid(T.hot), color: '#14181f' } : solid(T[v as Tone]);
};
type From = 'up' | 'down' | 'left' | 'right' | 'scale' | 'flip' | 'none';
const enter = (from: From, p: number): string => {
  const d = (1 - p) * 70;
  return { up: `translateY(${d}px)`, down: `translateY(${-d}px)`, left: `translateX(${-d * 2}px)`, right: `translateX(${d * 2}px)`,
    scale: `scale(${mix(0.6, 1, p)})`, flip: `perspective(1200px) rotateX(${(1 - p) * 85}deg)`, none: 'none' }[from];
};

/** Khối đặt theo toạ độ vùng hình; p = tiến độ xuất hiện (pr(...)). Mặc định căn giữa nội dung theo hàng ngang. */
export const Box: React.FC<{ x: number; y: number; w: number; h?: number; v?: Look; p?: number; from?: From; size?: number; r?: number;
  col?: boolean; align?: 'start' | 'center'; gap?: number; pad?: number; style?: React.CSSProperties; children?: React.ReactNode }> =
  ({ x, y, w, h, v = 'card', p = 1, from = 'up', size = 46, r = 26, col, align = 'center', gap = 20, pad = 28, style, children }) => {
    const { transform, ...rest } = style ?? {};
    return (
      <div style={{ position: 'absolute', left: x, top: y, width: w, height: h, boxSizing: 'border-box', borderRadius: r, padding: v === 'plain' ? 0 : `0 ${pad}px`,
        display: 'flex', flexDirection: col ? 'column' : 'row', justifyContent: col ? 'center' : align, alignItems: col && align === 'start' ? 'flex-start' : 'center', gap,
        fontSize: size, lineHeight: 1.22, textAlign: align === 'center' ? 'center' : 'left', opacity: Math.min(1, p * 1.6),
        transform: `${enter(from, p)} ${transform ?? ''}`, ...look(v), ...rest }}>{children}</div>
    );
  };

/** Chữ: cỡ, màu, đậm. mark = tiến độ vạch: under (gạch chân bút dạ), strike (gạch bỏ), fill (tô nền). */
export const Txt: React.FC<{ s?: number; c?: string; b?: number; mono?: boolean; mark?: number; kind?: 'under' | 'strike' | 'fill'; style?: React.CSSProperties;
  children: React.ReactNode }> = ({ s, c, b, mono, mark = 0, kind = 'under', style, children }) => {
  const col = kind === 'strike' ? T.bad : T.hot;
  const [y, h] = kind === 'under' ? ['92%', '0.16em'] : kind === 'strike' ? ['52%', '0.1em'] : ['0%', '100%'];
  return (
    <span style={{ position: 'relative', display: 'inline-block', fontSize: s, color: c, fontWeight: b, fontFamily: mono ? MONO : undefined, ...style }}>
      {mark > 0 && kind !== 'strike' ? <i style={{ position: 'absolute', left: '-2%', width: `${mark * 104}%`, top: y, height: h, background: col, borderRadius: 8, opacity: kind === 'fill' ? 0.35 : 1 }} /> : null}
      <span style={{ position: 'relative' }}>{children}</span>
      {mark > 0 && kind === 'strike' ? <i style={{ position: 'absolute', left: '-2%', width: `${mark * 104}%`, top: y, height: h, background: col, borderRadius: 8 }} /> : null}
    </span>
  );
};

const paint = (line: string) => line.split(/("[^"]*"?|'[^']*'?|\b[\w.]+(?=\())/g).map((s, i) => (
  <span key={i} style={{ color: /^["']/.test(s) ? T.codeStr : i % 2 ? T.codeKey : undefined }}>{s}</span>));
/** Cửa sổ mã/log: các dòng gõ lần lượt từ giây start; hl = chỉ số dòng được tô sáng với tiến độ hlP. */
export const Code: React.FC<{ x: number; y: number; w: number; h?: number; title?: string; lines: string[]; t: number; start?: number; cps?: number;
  size?: number; hl?: number; hlP?: number; p?: number }> = ({ x, y, w, h, title, lines, t, start = 0.2, cps = 45, size = 34, hl, hlP = 1, p = 1 }) => {
  let at = start;
  return (
    <div style={{ position: 'absolute', left: x, top: y, width: w, height: h, boxSizing: 'border-box', borderRadius: 24, overflow: 'hidden', background: T.codeBg, color: T.codeInk,
      border: `2px solid ${T.line}`, boxShadow: '0 18px 50px rgba(8,16,32,.22)', fontFamily: MONO, fontSize: size, fontWeight: 500, lineHeight: 1.6,
      opacity: Math.min(1, p * 1.6), transform: `translateY(${(1 - p) * 60}px)` }}>
      <div style={{ height: 60, display: 'flex', alignItems: 'center', gap: 12, padding: '0 24px', background: 'rgba(255,255,255,.07)', fontSize: 26 }}>
        {[T.bad, T.hot, T.ok].map((c) => <i key={c} style={{ width: 18, height: 18, borderRadius: 9, background: c }} />)}
        <span style={{ marginLeft: 10, opacity: 0.75 }}>{title}</span>
      </div>
      <div style={{ padding: '18px 0' }}>
        {lines.map((l, i) => {
          const s = typed(l, t, at, cps);
          const live = t >= at && s.length < l.length;
          at += l.length / cps + 0.06;
          return <div key={i} style={{ minHeight: '1.6em', padding: '0 28px', whiteSpace: 'pre-wrap', background: hl === i ? `rgba(255,193,90,${0.24 * hlP})` : undefined }}>
            {paint(s)}{live ? <i style={{ display: 'inline-block', width: '0.55em', height: '1.1em', background: T.accent, verticalAlign: 'text-bottom' }} /> : null}</div>;
        })}
      </div>
    </div>
  );
};

/** Bong bóng chat: side right = khách/người hỏi, left = agent. Cao tự theo chữ (≈ 1,3×size mỗi dòng + 56). */
export const Bubble: React.FC<{ x?: number; y: number; w: number; side?: 'left' | 'right'; who?: string; p?: number; size?: number; v?: Look; children: React.ReactNode }> =
  ({ x, y, w, side = 'left', who, p = 1, size = 44, v, children }) => (
    <div style={{ position: 'absolute', top: y, width: w, ...(x !== undefined ? { left: x } : { [side]: 0 }), opacity: Math.min(1, p * 1.6),
      transform: `scale(${mix(0.8, 1, p)})`, transformOrigin: `${side} bottom` }}>
      {who ? <div style={{ fontSize: 36, color: T.dim, margin: '0 12px 8px', textAlign: side }}>{who}</div> : null}
      <div style={{ ...look(v ?? (side === 'right' ? 'accent' : 'card')), borderRadius: 34, [side === 'right' ? 'borderBottomRightRadius' : 'borderBottomLeftRadius']: 8,
        padding: '26px 34px', fontSize: size, lineHeight: 1.3 }}>{children}</div>
    </div>
  );

/** Đường nối vẽ dần trong hệ toạ độ vùng hình: d = path SVG, p = tiến độ; arrow = đầu mũi tên khi vẽ xong. */
export const Wire: React.FC<{ d: string; p?: number; c?: string; w?: number; arrow?: boolean; dash?: boolean }> = ({ d, p = 1, c = T.accent, w = 7, arrow, dash }) => {
  const id = `a${d.replace(/\W/g, '')}`;
  return (
    <svg style={{ position: 'absolute', left: 0, top: 0, width: '100%', height: '100%', overflow: 'visible', pointerEvents: 'none' }}>
      {arrow ? <marker id={id} viewBox="0 0 10 10" refX="7" refY="5" markerWidth="4" markerHeight="4" orient="auto"><path d="M0 0 L10 5 L0 10 z" fill={c} /></marker> : null}
      {p > 0 ? <path d={d} fill="none" stroke={c} strokeWidth={w} strokeLinecap="round" strokeLinejoin="round" {...(dash && p >= 1 ? { strokeDasharray: `${w * 2} ${w * 2}` } : { pathLength: 1, strokeDasharray: 1, strokeDashoffset: 1 - p })}
        markerEnd={arrow && p > 0.97 ? `url(#${id})` : undefined} /> : null}
    </svg>
  );
};

const ICONS = {
  check: 'M5 13l4 4L19 7', x: 'M6 6l12 12M18 6L6 18', user: 'M12 12a4 4 0 100-8 4 4 0 000 8zM4 21c0-4 4-6 8-6s8 2 8 6', bot: 'M5 9h14v10H5zM12 9V4M9 14h.01M15 14h.01M2 13v3M22 13v3',
  doc: 'M6 3h8l4 4v14H6zM14 3v4h4M9 12h6M9 16h6', db: 'M4 6c0-4 16-4 16 0v12c0 4-16 4-16 0zM4 6c0 4 16 4 16 0M4 12c0 4 16 4 16 0', bolt: 'M13 2L4 14h7l-1 8 9-12h-7z', search: 'M11 18a7 7 0 100-14 7 7 0 000 14zM16 16l5 5',
  lock: 'M5 11h14v10H5zM8 11V7a4 4 0 018 0v4', clock: 'M12 21a9 9 0 100-18 9 9 0 000 18zM12 7v5l3 2', shield: 'M12 3l8 3v6c0 5-4 8-8 9-4-1-8-4-8-9V6z', tool: 'M14 6a4 4 0 015-1l-3 3 1 2 3-2a4 4 0 01-6 4l-7 8-3-3 8-7a4 4 0 012-4z',
  chat: 'M4 5h16v11H9l-5 4z', phone: 'M7 2h10v20H7zM11 18h2', chart: 'M4 20V4M4 20h16M8 16v-4M12 16V8M16 16v-6', gear: 'M12 15a3 3 0 100-6 3 3 0 000 6zM12 2v4M12 18v4M2 12h4M18 12h4M5 5l3 3M16 16l3 3M19 5l-3 3M8 16l-3 3', star: 'M12 3l3 6 6 1-4 4 1 7-6-3-6 3 1-7-4-4 6-1z',
  box: 'M3 7l9-4 9 4v10l-9 4-9-4zM3 7l9 4 9-4M12 11v10', globe: 'M12 21a9 9 0 100-18 9 9 0 000 18zM3 12h18M12 3c5 5 5 13 0 18M12 3c-5 5-5 13 0 18', warn: 'M12 3l10 18H2zM12 10v5M12 18h.01', play: 'M7 4l13 8-13 8z', key: 'M8 16a4 4 0 100-8 4 4 0 000 8zM12 12h9M18 12v4', mail: 'M3 5h18v14H3zM3 6l9 7 9-7', code: 'M8 7l-5 5 5 5M16 7l5 5-5 5',
};
export type IconName = keyof typeof ICONS;
export const Ico: React.FC<{ n: IconName; s?: number; c?: string; w?: number; tile?: Tone | 'ink'; style?: React.CSSProperties }> = ({ n, s = 64, c = 'currentColor', w = 2, tile, style }) => (tile ? (
    <span style={{ width: s, height: s, borderRadius: s * 0.26, background: T[tile], display: 'inline-flex', alignItems: 'center', justifyContent: 'center', flex: 'none', ...style }}>
      <Ico n={n} s={s * 0.62} c={tile === 'ink' ? T.bg : tile === 'hot' ? '#14181f' : '#fff'} w={w} /></span>) :
  <svg width={s} height={s} viewBox="0 0 24 24" fill="none" stroke={c} strokeWidth={w} strokeLinecap="round" strokeLinejoin="round" style={{ flex: 'none', ...style }}><path d={ICONS[n]} /></svg>);
/** Nhãn nhỏ bo tròn, đặt trong Box hoặc cạnh chữ. */
export const Tag: React.FC<{ v?: Tone; s?: number; n?: IconName; mono?: boolean; style?: React.CSSProperties; children: React.ReactNode }> = ({ v = 'accent', s = 32, n, mono, style, children }) => (
  <span style={{ display: 'inline-flex', alignItems: 'center', gap: s * 0.3, fontSize: s, lineHeight: 1.2, padding: `${s * 0.22}px ${s * 0.6}px`, borderRadius: s, background: tint(T[v], 16), color: deep(T[v]),
    fontFamily: mono ? MONO : undefined, whiteSpace: 'nowrap', ...style }}>{n ? <Ico n={n} s={s} w={2.4} /> : null}{children}</span>);
/** Dòng chữ giả (nội dung tài liệu/log không nêu trong lời): n vạch dài ngắn khác nhau, p = vẽ dần. */
export const Lines: React.FC<{ w: number; n?: number; h?: number; c?: string; p?: number; seed?: number }> = ({ w, n = 2, h = 16, c = T.line, p = 1, seed = 1 }) => (
  <span style={{ display: 'inline-flex', flexDirection: 'column', gap: h * 0.9, flex: 'none' }}>
    {Array.from({ length: n }, (_, i) => <i key={i} style={{ width: w * (i === n - 1 && n > 1 ? 0.6 : 0.8 + 0.2 * rnd(seed * 7 + i)) * Math.min(1, Math.max(0, p * n - i)), height: h, borderRadius: h, background: c }} />)}</span>);
/** Ngoặc nhọn mảnh cao h; side left = '{', right = '}'. x là mép ngoài cùng của ngoặc. */
export const Brace: React.FC<{ x: number; y: number; h: number; side: 'left' | 'right'; c?: string; w?: number; p?: number }> = ({ x, y, h, side, c = T.accent, w = 12, p = 1 }) => (
  <svg width={60} height={h} style={{ position: 'absolute', left: side === 'left' ? x : x - 60, top: y, overflow: 'visible', opacity: Math.min(1, p * 2), transform: side === 'right' ? 'scaleX(-1)' : undefined }}>
    <path d={`M54 6 Q26 6 26 34 V${h / 2 - 24} Q26 ${h / 2} 6 ${h / 2} Q26 ${h / 2} 26 ${h / 2 + 24} V${h - 34} Q26 ${h - 6} 54 ${h - 6}`} fill="none" stroke={c} strokeWidth={w} strokeLinecap="round" /></svg>);
/** Huy hiệu tròn có biểu tượng (✓ ✗ …), nảy ra theo p. */
export const Badge: React.FC<{ x: number; y: number; n: IconName; v?: 'ok' | 'bad' | 'accent' | 'hot'; s?: number; p?: number }> = ({ x, y, n, v = 'ok', s = 92, p = 1 }) => (
  <div style={{ position: 'absolute', left: x - s / 2, top: y - s / 2, width: s, height: s, borderRadius: s, background: T[v], display: 'flex', alignItems: 'center', justifyContent: 'center',
    transform: `scale(${p})`, boxShadow: `0 0 0 ${(1 - Math.min(1, p)) * 30}px ${T[v]}33` }}><Ico n={n} s={s * 0.6} c={v === 'hot' ? '#14181f' : '#fff'} w={2.6} /></div>);
