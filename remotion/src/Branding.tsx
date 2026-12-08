import React, { createContext, useContext } from 'react';
import {
  AbsoluteFill, Audio, Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig, Easing,
} from 'remotion';
import { SUB_FONT } from './Subtitles';
import type { Branding, LogoCfg } from './types';

/** Màu mặc định (giống DemoStage). */
const BG = '#0e1116';
const INK = '#f4f1ea';
const ACCENT = '#ff8a3d';

/** Cạnh ngắn × size = cạnh dài nhất của logo (px). */
export const logoBox = (logo: LogoCfg, width: number, height: number) => Math.round(Math.min(width, height) * logo.size);
const margin = (width: number, height: number) => Math.round(Math.min(width, height) * 0.035);

/** Khoảng logo chiếm ở mép trên (để tiêu đề của DemoStage chừa chỗ). */
export type LogoInset = { left: number; right: number; top: number };
export const LogoInsetContext = createContext<LogoInset>({ left: 0, right: 0, top: 0 });
export const useLogoInset = () => useContext(LogoInsetContext);

export const logoInset = (logo: LogoCfg | null, width: number, height: number): LogoInset => {
  if (!logo || !logo.position.startsWith('top')) return { left: 0, right: 0, top: 0 };
  const w = logoBox(logo, width, height) + margin(width, height) * 2;
  return { left: logo.position === 'top-left' ? w : 0, right: logo.position === 'top-right' ? w : 0, top: w };
};

const LogoImg: React.FC<{ src: string; box: number; style?: React.CSSProperties }> = ({ src, box, style }) => (
  <Img src={staticFile(src)} style={{ maxWidth: box, maxHeight: box, objectFit: 'contain', display: 'block', ...style }} />
);

/** Logo góc màn hình suốt phần nội dung (hiện dần 0,4 s). */
export const LogoOverlay: React.FC<{ logo: LogoCfg }> = ({ logo }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const box = logoBox(logo, width, height);
  const m = margin(width, height);
  const o = interpolate(frame, [0, 0.4 * fps], [0, logo.opacity], { extrapolateRight: 'clamp' });
  const [v, h] = logo.position.split('-');
  return (
    <AbsoluteFill style={{ pointerEvents: 'none' }}>
      <div style={{ position: 'absolute', [v]: m, [h]: m, opacity: o, display: 'flex',
        justifyContent: h === 'right' ? 'flex-end' : 'flex-start', width: box,
        filter: 'drop-shadow(0 2px 6px rgba(0,0,0,0.35))' }}>
        <LogoImg src={logo.path} box={box} />
      </div>
    </AbsoluteFill>
  );
};

/** Intro: logo bật lên, tên kênh và tiêu đề trượt vào, mờ dần ở 0,35 s cuối. */
export const Intro: React.FC<{ b: Branding; seconds: number }> = ({ b, seconds }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const short = Math.min(width, height);
  const pop = spring({ frame, fps, config: { damping: 14, stiffness: 140 } });
  const rise = (d: number) => interpolate(frame, [d * fps, (d + 0.45) * fps], [0, 1],
    { extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic) });
  const out = interpolate(frame, [(seconds - 0.35) * fps, seconds * fps], [1, 0],
    { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const title = b.intro?.title || b.channel || '';
  const sub = b.intro?.title && b.channel ? b.channel : null;
  const line = interpolate(frame, [0.25 * fps, 0.9 * fps], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  return (
    <AbsoluteFill style={{ background: `radial-gradient(circle at 50% 42%, #1b2230 0%, ${BG} 62%)`, opacity: out,
      alignItems: 'center', justifyContent: 'center', fontFamily: SUB_FONT, color: INK }}>
      <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: short * 0.035,
        maxWidth: width * 0.84, textAlign: 'center' }}>
        {b.logo && (
          <div style={{ transform: `scale(${0.6 + 0.4 * pop})`, opacity: pop }}>
            <LogoImg src={b.logo.path} box={short * 0.26} />
          </div>
        )}
        {title && (
          <div style={{ fontSize: short * 0.075, fontWeight: 700, lineHeight: 1.15, letterSpacing: '-0.01em',
            opacity: rise(0.2), transform: `translateY(${(1 - rise(0.2)) * 24}px)` }}>{title}</div>
        )}
        <div style={{ width: short * 0.22 * line, height: Math.max(4, short * 0.006), borderRadius: 4, background: ACCENT }} />
        {sub && (
          <div style={{ fontSize: short * 0.038, fontWeight: 600, color: ACCENT, letterSpacing: '0.06em',
            textTransform: 'uppercase', opacity: rise(0.45) }}>{sub}</div>
        )}
      </div>
    </AbsoluteFill>
  );
};

const Bell: React.FC<{ size: number; color: string }> = ({ size, color }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth={2.2}
    strokeLinecap="round" strokeLinejoin="round">
    <path d="M6 16V11a6 6 0 1 1 12 0v5l1.5 2h-15L6 16Z" />
    <path d="M10 20.5a2.2 2.2 0 0 0 4 0" />
  </svg>
);

/** Outro kêu gọi theo dõi: logo + tên kênh + câu kêu gọi + nút "Theo dõi" được bấm, chuông rung. */
export const Outro: React.FC<{ b: Branding; seconds: number }> = ({ b, seconds }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const short = Math.min(width, height);
  const t = frame / fps;
  const fadeIn = interpolate(frame, [0, 0.3 * fps], [0, 1], { extrapolateRight: 'clamp' });
  const pop = spring({ frame: frame - 0.1 * fps, fps, config: { damping: 13, stiffness: 150 } });
  const txt = interpolate(frame, [0.35 * fps, 0.85 * fps], [0, 1],
    { extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic) });
  // Nút: hiện ở 0,9 s, bấm ở 1,6 s → đổi sang "Đã theo dõi"; chuông rung sau đó.
  const btnIn = spring({ frame: frame - 0.9 * fps, fps, config: { damping: 12, stiffness: 160 } });
  const pressAt = Math.min(1.6, seconds * 0.45);
  const press = interpolate(t, [pressAt - 0.08, pressAt, pressAt + 0.12], [1, 0.9, 1],
    { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const done = t >= pressAt;
  const ring = done ? Math.sin((t - pressAt) * 26) * 18 * Math.max(0, 1 - (t - pressAt) / 0.9) : 0;
  const out = interpolate(frame, [(seconds - 0.3) * fps, seconds * fps], [1, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const ot = b.outro!;
  const fs = short * 0.068;
  return (
    <AbsoluteFill style={{ background: `radial-gradient(circle at 50% 40%, #1b2230 0%, ${BG} 64%)`,
      opacity: fadeIn * out, alignItems: 'center', justifyContent: 'center', fontFamily: SUB_FONT, color: INK }}>
      <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: short * 0.04,
        maxWidth: width * 0.84, textAlign: 'center' }}>
        {b.logo && (
          <div style={{ transform: `scale(${0.7 + 0.3 * pop})`, opacity: pop }}>
            <LogoImg src={b.logo.path} box={short * 0.22} />
          </div>
        )}
        {b.channel && (
          <div style={{ fontSize: short * 0.04, fontWeight: 700, color: ACCENT, letterSpacing: '0.06em',
            textTransform: 'uppercase', opacity: pop }}>{b.channel}</div>
        )}
        <div style={{ fontSize: fs, fontWeight: 700, lineHeight: 1.2, opacity: txt,
          transform: `translateY(${(1 - txt) * 20}px)` }}>{ot.text}</div>
        <div style={{ display: 'flex', alignItems: 'center', gap: short * 0.03, marginTop: short * 0.015,
          opacity: btnIn, transform: `scale(${(0.8 + 0.2 * btnIn) * press})` }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: short * 0.018,
            padding: `${short * 0.022}px ${short * 0.055}px`, borderRadius: 999,
            background: done ? '#2a3140' : ACCENT, color: done ? INK : '#14110d',
            fontSize: short * 0.045, fontWeight: 700 }}>
            {done ? '✓ Đã theo dõi' : 'Theo dõi'}
          </div>
          <div style={{ transform: `rotate(${ring}deg)`, transformOrigin: '50% 10%' }}>
            <Bell size={short * 0.07} color={done ? ACCENT : INK} />
          </div>
        </div>
      </div>
      {ot.audio && <Audio src={staticFile(ot.audio)} />}
    </AbsoluteFill>
  );
};
