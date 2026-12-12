import React, { createContext, useContext } from 'react';
import {
  AbsoluteFill, Audio, Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig, Easing,
} from 'remotion';
import { SUB_FONT } from './Subtitles';
import type { Branding, LogoCfg } from './types';
import theme from './shots/theme.json';

/** Màu theo theme.json (mặc định giống DemoStage). */
const { bg: BG, ink: INK, accent: ACCENT } = theme;
/** Chữ trên nền màu c: tối nếu c sáng, trắng nếu c đậm. */
const on = (c: string) => {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16));
  return 0.3 * r + 0.59 * g + 0.11 * b > 150 ? '#14110d' : '#ffffff';
};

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

const ACCENT2 = '#3aa8ff';
const clamp = { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' } as const;
/** Số giả ngẫu nhiên cố định theo chỉ số (render ổn định giữa các khung). */
const rnd = (i: number) => {
  const x = Math.sin(i * 127.1 + 311.7) * 43758.5453;
  return x - Math.floor(x);
};

/**
 * Intro ngắn kiểu "logo reveal" (đẹp nhất 1,8–2,5 s):
 * nền loé sáng → hai vòng sáng xanh/cam vẽ vòng quanh tâm → logo bật ra có quầng sáng, vệt sáng quét qua logo →
 * hạt vuông bắn ra → chữ hiện từng ký tự → phóng nhanh và tắt dần vào nội dung.
 */
export const Intro: React.FC<{ b: Branding; seconds: number }> = ({ b, seconds }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const short = Math.min(width, height);
  const t = frame / fps;
  const k = Math.min(1, seconds / 2); // intro ngắn hơn 2 s → co mọi mốc theo tỉ lệ
  const at = (s: number) => s * k;

  const title = b.intro?.title || b.channel || '';
  const sub = b.intro?.title && b.channel ? b.channel : null;
  const logoBoxPx = short * 0.36;
  const R = logoBoxPx * 0.66; // bán kính vòng sáng

  const flash = interpolate(t, [0, at(0.1), at(0.4)], [0, 0.9, 0], clamp);
  const pop = spring({ frame: frame - at(0.12) * fps, fps, config: { damping: 11, stiffness: 170, mass: 0.8 } });
  const ringDraw = interpolate(t, [at(0.05), at(0.75)], [0, 1], { ...clamp, easing: Easing.out(Easing.cubic) });
  const spin = t * 140;
  const sweep = interpolate(t, [at(0.55), at(1.05)], [-60, 160], { ...clamp, easing: Easing.inOut(Easing.cubic) });
  const glow = interpolate(t, [at(0.2), at(0.6), seconds], [0, 1, 0.7], clamp);
  const outT = interpolate(t, [seconds - 0.3, seconds], [0, 1], { ...clamp, easing: Easing.in(Easing.cubic) });
  const zoom = 1 + 0.04 * (t / seconds) + 0.18 * outT;

  const circ = 2 * Math.PI * R;
  const ring = (color: string, r: number, from: number, dir: number, w: number) => (
    <circle cx={0} cy={0} r={r} fill="none" stroke={color} strokeWidth={w} strokeLinecap="round"
      strokeDasharray={`${circ * 0.42 * ringDraw} ${circ}`}
      transform={`rotate(${from + dir * spin})`}
      style={{ filter: `drop-shadow(0 0 ${short * 0.012}px ${color})` }} />
  );

  const N = 22;
  const burst = interpolate(t, [at(0.3), at(1.3)], [0, 1], { ...clamp, easing: Easing.out(Easing.quad) });
  const letters = [...title];

  return (
    <AbsoluteFill style={{ background: `radial-gradient(circle at 50% 44%, #13233d 0%, #0a0f1a 55%, #05070c 100%)`,
      opacity: 1 - outT, overflow: 'hidden', fontFamily: SUB_FONT, color: '#f4f1ea' /* nền intro luôn tối */ }}>
      {/* lưới mờ chạy chậm */}
      <AbsoluteFill style={{ opacity: 0.18,
        backgroundImage: `linear-gradient(${ACCENT2}22 1px, transparent 1px), linear-gradient(90deg, ${ACCENT2}22 1px, transparent 1px)`,
        backgroundSize: `${short * 0.06}px ${short * 0.06}px`, backgroundPosition: `0 ${t * short * 0.03}px`,
        maskImage: 'radial-gradient(circle at 50% 44%, black 0%, transparent 65%)',
        WebkitMaskImage: 'radial-gradient(circle at 50% 44%, black 0%, transparent 65%)' }} />
      <AbsoluteFill style={{ transform: `scale(${zoom})`, alignItems: 'center', justifyContent: 'center' }}>
        <div style={{ position: 'relative', display: 'flex', flexDirection: 'column', alignItems: 'center',
          gap: short * 0.045, maxWidth: width * 0.86, textAlign: 'center' }}>
          <div style={{ position: 'relative', width: R * 2.4, height: R * 2.4, display: 'flex',
            alignItems: 'center', justifyContent: 'center' }}>
            {/* quầng sáng sau logo */}
            <div style={{ position: 'absolute', inset: 0, borderRadius: '50%', opacity: glow,
              background: `radial-gradient(circle, ${ACCENT2}55 0%, ${ACCENT}22 40%, transparent 68%)` }} />
            {/* hạt vuông bắn ra */}
            {Array.from({ length: N }, (_, i) => {
              const ang = (i / N) * Math.PI * 2 + rnd(i) * 0.5;
              const dist = R * (0.9 + 1.1 * rnd(i + 50)) * burst;
              const sz = short * (0.008 + 0.012 * rnd(i + 99));
              const o = burst > 0 ? (1 - burst) * 0.95 : 0;
              return <div key={i} style={{ position: 'absolute', left: '50%', top: '50%', width: sz, height: sz,
                background: i % 3 === 0 ? ACCENT2 : ACCENT, opacity: o, borderRadius: sz * 0.2,
                transform: `translate(-50%,-50%) translate(${Math.cos(ang) * dist}px, ${Math.sin(ang) * dist}px) rotate(${i * 37}deg)` }} />;
            })}
            <svg width={R * 2.4} height={R * 2.4} viewBox={`${-R * 1.2} ${-R * 1.2} ${R * 2.4} ${R * 2.4}`}
              style={{ position: 'absolute', inset: 0, overflow: 'visible' }}>
              {ring(ACCENT2, R, -90, 1, short * 0.008)}
              {ring(ACCENT, R * 1.1, 90, -1, short * 0.006)}
            </svg>
            {b.logo ? (
              <div style={{ position: 'relative', transform: `scale(${0.3 + 0.7 * pop}) rotate(${(1 - pop) * -25}deg)`,
                opacity: Math.min(1, pop * 1.5), filter: `drop-shadow(0 0 ${short * 0.03 * glow}px ${ACCENT2}aa)` }}>
                <LogoImg src={b.logo.path} box={logoBoxPx} />
                {/* vệt sáng quét qua, cắt theo hình logo */}
                <div style={{ position: 'absolute', inset: 0,
                  background: `linear-gradient(105deg, transparent ${sweep - 18}%, rgba(255,255,255,0.75) ${sweep}%, transparent ${sweep + 18}%)`,
                  maskImage: `url(${staticFile(b.logo.path)})`, WebkitMaskImage: `url(${staticFile(b.logo.path)})`,
                  maskSize: 'contain', WebkitMaskSize: 'contain', maskRepeat: 'no-repeat', WebkitMaskRepeat: 'no-repeat',
                  maskPosition: 'center', WebkitMaskPosition: 'center', mixBlendMode: 'screen' }} />
              </div>
            ) : null}
          </div>
          {title && (
            <div style={{ fontSize: short * 0.08, fontWeight: 800, lineHeight: 1.12, letterSpacing: '0.02em',
              marginTop: b.logo ? -R * 0.1 : 0 }}>
              {letters.map((ch, i) => {
                const p = interpolate(t, [at(0.5) + i * at(0.035), at(0.5) + i * at(0.035) + at(0.3)], [0, 1],
                  { ...clamp, easing: Easing.out(Easing.back(1.6)) });
                return <span key={i} style={{ display: 'inline-block', whiteSpace: 'pre', opacity: p,
                  transform: `translateY(${(1 - p) * short * 0.04}px) scale(${0.7 + 0.3 * p})`,
                  filter: `blur(${(1 - p) * 6}px)`,
                  textShadow: `0 0 ${short * 0.02}px ${ACCENT2}88` }}>{ch}</span>;
              })}
            </div>
          )}
          <div style={{ width: short * 0.3 * interpolate(t, [at(0.75), at(1.15)], [0, 1], { ...clamp, easing: Easing.out(Easing.cubic) }),
            height: Math.max(4, short * 0.006), borderRadius: 4,
            background: `linear-gradient(90deg, ${ACCENT2}, ${ACCENT})`, marginTop: -short * 0.02 }} />
          {sub && (
            <div style={{ fontSize: short * 0.038, fontWeight: 600, color: ACCENT, letterSpacing: '0.08em',
              textTransform: 'uppercase', opacity: interpolate(t, [at(0.9), at(1.2)], [0, 1], clamp) }}>{sub}</div>
          )}
        </div>
      </AbsoluteFill>
      <AbsoluteFill style={{ background: `radial-gradient(circle at 50% 44%, #ffffff 0%, ${ACCENT2}66 22%, transparent 50%)`,
        opacity: flash + 0.5 * outT, mixBlendMode: 'screen', pointerEvents: 'none' }} />
      {b.intro?.sfx && <Audio src={staticFile(b.intro.sfx)} />}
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
    <AbsoluteFill style={{ background: `radial-gradient(circle at 50% 40%, ${theme.card} 0%, ${BG} 64%)`,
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
            background: done ? theme.line : ACCENT, color: done ? INK : on(ACCENT),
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
