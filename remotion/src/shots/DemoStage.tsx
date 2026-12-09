import React from 'react';
import { AbsoluteFill, useVideoConfig } from 'remotion';
import { loadFont } from '@remotion/google-fonts/BeVietnamPro';
import { loadFont as loadMono } from '@remotion/google-fonts/JetBrainsMono';
import { DemoClock } from './_shim';
import { useLogoInset } from '../Branding';
import type { ShotProps } from '../types';

const { fontFamily } = loadFont('normal', { weights: ['700', '800'], subsets: ['vietnamese', 'latin'] });
// Chữ mono của demo: font hệ thống (Menlo/Courier) thiếu dấu móc Ư/Ơ → nạp JetBrains Mono bản tiếng Việt.
// import_card.py đặt "JetBrains Mono" lên đầu mọi chuỗi font kết thúc bằng monospace.
loadMono('normal', { weights: ['400', '500', '600', '700'], subsets: ['vietnamese', 'latin'] });

export type DemoStageProps = ShotProps & {
  /** Độ dài demo gốc (frame @30fps, hằng *_DURATION của demo). Demo dài hơn cảnh → tự tăng tốc để kịp xong và còn 15% đứng yên. */
  demoFrames?: number;
  /** Tiêu đề tiếng Việt (rút từ câu của ý, không thêm thông tin). Hiện ở dải trên với khung dọc/vuông. */
  headline?: string;
  /** Dòng nhỏ phía trên tiêu đề (tuỳ chọn). */
  kicker?: string;
  /** Màu nền và chữ của dải tiêu đề — lấy từ design.md. */
  bg?: string;
  ink?: string;
  accent?: string;
  /** Vị trí tâm dải demo theo chiều dọc (0–1) với khung dọc. */
  bandY?: number;
  /** Phóng to dải demo (khung dọc), cắt bớt hai bên. 1 = vừa khít chiều ngang. */
  zoom?: number;
  /** Màu nền cả trang ở khung dọc (mặc định = bg). Đặt bằng màu nền thẻ để dải demo liền với trang. */
  pageBg?: string;
  children: React.ReactNode;
};

/**
 * Đặt demo 1920×1080 của shotcraft vào khung của job.
 * - 16:9: phủ kín khung.
 * - 9:16 / 1:1: dải demo vừa chiều ngang (có thể zoom), tiêu đề tiếng Việt cỡ lớn ở trên, chừa 20% dưới cho phụ đề.
 */
export const DemoStage: React.FC<DemoStageProps> = ({ shot, width, height, demoFrames, headline, kicker,
  bg = '#0e1116', ink = '#f4f1ea', accent = '#ff8a3d', bandY = 0.5, zoom = 1, pageBg, children }) => {
  const { fps } = useVideoConfig();
  const inset = useLogoInset(); // logo góc trên → tiêu đề chừa chỗ bên đó
  const shotDemoFrames = (shot.end - shot.start) * 30;
  const speed = demoFrames ? Math.max(1, demoFrames / (shotDemoFrames * 0.85)) : 1;
  const landscape = width / height > 1.2;
  const scale = landscape ? Math.max(width / 1920, height / 1080) : (width / 1920) * zoom;
  const bandH = 1080 * scale;
  const top = landscape ? (height - bandH) / 2 : height * bandY - bandH / 2;
  const stage = (
    <div style={{ position: 'absolute', left: (width - 1920 * scale) / 2, top, width: 1920, height: 1080,
      transform: `scale(${scale})`, transformOrigin: '0 0', overflow: 'hidden' }}>
      <DemoClock.Provider value={{ speed, demoFrames }}>{children}</DemoClock.Provider>
    </div>
  );
  if (landscape) return <AbsoluteFill style={{ background: bg, overflow: 'hidden' }}>{stage}</AbsoluteFill>;
  const fs = Math.round(width * 0.074);
  // Khung dọc: mép trên/dưới dải demo mờ dần vào nền (không còn vạch cắt cứng), nền trang lấy màu nền thẻ (pageBg).
  const fade = Math.round(bandH * 0.12);
  const mask = `linear-gradient(to bottom, transparent 0, #000 ${fade}px, #000 ${bandH - fade}px, transparent ${bandH}px)`;
  return (
    <AbsoluteFill style={{ background: pageBg ?? bg, overflow: 'hidden' }}>
      <div style={{ position: 'absolute', left: 0, right: 0, top, height: bandH, WebkitMaskImage: mask, maskImage: mask,
        overflow: 'hidden' }}>
        <div style={{ position: 'absolute', left: (width - 1920 * scale) / 2, top: 0, width: 1920, height: 1080,
          transform: `scale(${scale})`, transformOrigin: '0 0', overflow: 'hidden' }}>
          <DemoClock.Provider value={{ speed, demoFrames }}>{children}</DemoClock.Provider>
        </div>
      </div>
      {headline && (
        // Tiêu đề bám ngay trên dải demo (không treo ở mép trên, để khỏi hở khoảng trống lớn).
        <div style={{ position: 'absolute', left: Math.max(width * 0.08, inset.left), right: Math.max(width * 0.08, inset.right),
          bottom: height - top - fade * 0.4 + height * 0.02, maxHeight: Math.max(0, top - height * 0.06), fontFamily, color: ink }}>
          {kicker && (
            <div style={{ fontSize: fs * 0.38, fontWeight: 700, letterSpacing: '0.08em', textTransform: 'uppercase',
              color: accent, marginBottom: fs * 0.3 }}>{kicker}</div>
          )}
          <div style={{ fontSize: fs, fontWeight: 800, lineHeight: 1.12, letterSpacing: '-0.02em' }}>{headline}</div>
        </div>
      )}
    </AbsoluteFill>
  );
};
