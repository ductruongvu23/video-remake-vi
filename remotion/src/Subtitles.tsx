import React from 'react';
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import { loadFont } from '@remotion/google-fonts/BeVietnamPro';
import { cues, lines } from './cues';
import type { Sentence } from './types';

const { fontFamily } = loadFont('normal', { weights: ['600', '700'], subsets: ['vietnamese', 'latin'] });
export const SUB_FONT = fontFamily;

const SUP: Record<string, string> = { '0': '⁰', '1': '¹', '2': '²', '3': '³', '4': '⁴', '5': '⁵', '6': '⁶', '7': '⁷', '8': '⁸', '9': '⁹', '-': '⁻' };
/** Hiển thị đẹp cho phụ đề: x^2 → x², dấu trừ toán học. Chữ trong kịch bản giữ nguyên. */
export const prettify = (t: string) =>
  t.replace(/\^\(?(-?\d+)\)?/g, (_, d: string) => d.split('').map((c) => SUP[c] ?? c).join(''))
    .replace(/(\s)-(\s)/g, '$1−$2');

/** Phụ đề tiếng Việt theo timing.json; nằm trong vùng an toàn 18% dưới cùng. */
export const Subtitles: React.FC<{ sentences: Sentence[] }> = ({ sentences }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const t = frame / fps;
  const sent = sentences.find((s) => t >= s.start && t < s.end + 0.12);
  if (!sent) return null;
  const parts = cues(sent, height > width ? 56 : 100);
  const cur = parts.find((s) => t < s.end) ?? parts[parts.length - 1];
  const local = t - cur.start;
  const o = interpolate(local, [0, 0.12], [0, 1], { extrapolateRight: 'clamp' });
  const portrait = height > width;
  const fontSize = Math.round((portrait ? width : height) * (portrait ? 0.046 : 0.042));
  return (
    <AbsoluteFill style={{ justifyContent: 'flex-end', alignItems: 'center', pointerEvents: 'none' }}>
      <div
        style={{
          marginBottom: height * (portrait ? 0.12 : 0.07),
          maxWidth: width * (portrait ? 0.86 : 0.72),
          padding: `${fontSize * 0.35}px ${fontSize * 0.6}px`,
          borderRadius: fontSize * 0.4,
          // Nền gần đặc + viền mảnh: trông giống nhau trên trang sáng lẫn trang tối (khung dọc đổi nền theo thẻ).
          background: 'rgba(18,20,26,0.9)',
          border: '1.5px solid rgba(255,255,255,0.14)',
          boxShadow: '0 8px 28px rgba(0,0,0,0.28)',
          color: '#fff',
          fontFamily,
          fontWeight: 600,
          fontSize,
          lineHeight: 1.32,
          textAlign: 'center',
          textWrap: 'balance',
          opacity: o,
          transform: `translateY(${(1 - o) * 10}px)`,
        }}
      >
        {lines(cur.text, portrait ? 30 : 50).map((l, i) => <div key={i}>{prettify(l)}</div>)}
      </div>
    </AbsoluteFill>
  );
};
