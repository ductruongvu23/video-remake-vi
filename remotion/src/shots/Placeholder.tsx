import React from 'react';
import { AbsoluteFill } from 'remotion';
import type { ShotProps } from '../types';

/** Hiện khi cảnh chưa được cài đặt — không bao giờ được còn trong bản giao. */
export const Placeholder: React.FC<ShotProps> = ({ shot, width }) => (
  <AbsoluteFill style={{ background: '#1b1f27', color: '#ff6b6b', justifyContent: 'center', alignItems: 'center',
    fontSize: width * 0.04, fontFamily: 'monospace', textAlign: 'center' }}>
    CHƯA CÀI CẢNH<br />{shot.id} · {shot.card ?? shot.kind}
  </AbsoluteFill>
);
