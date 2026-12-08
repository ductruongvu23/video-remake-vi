import React from 'react';
import { AbsoluteFill, OffthreadVideo, interpolate, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import type { ShotProps } from '../types';

/**
 * Cảnh quay màn hình (kind = "playwright"): clip đặt trong một khung bo góc,
 * đẩy nhẹ máy quay vào. Agent có thể thay bằng thẻ PageCam/ClipCard của video-shotcraft.
 * `startFrom` (giây trong clip) để khớp thao tác với lời đọc.
 */
export const ClipShot: React.FC<ShotProps & { startFrom?: number }> = ({ shot, width, height, startFrom = 0 }) => {
  const f = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const s = interpolate(f, [0, durationInFrames], [1, 1.06]);
  const pad = Math.min(width, height) * 0.05;
  if (!shot.clip) return null;
  return (
    <AbsoluteFill style={{ background: 'radial-gradient(120% 90% at 50% 0%, #232a36 0%, #0c0f14 70%)', padding: pad,
      justifyContent: 'center', alignItems: 'center' }}>
      <div style={{ width: '100%', borderRadius: pad * 0.5, overflow: 'hidden', transform: `scale(${s})`,
        boxShadow: '0 30px 80px rgba(0,0,0,.55)' }}>
        <OffthreadVideo src={staticFile(shot.clip)} startFrom={Math.round(startFrom * fps)} muted
          style={{ width: '100%', display: 'block' }} />
      </div>
    </AbsoluteFill>
  );
};
