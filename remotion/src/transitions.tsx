import React from 'react';
import { AbsoluteFill, Easing, interpolate, useCurrentFrame } from 'remotion';

/**
 * Chuyển cảnh vào (áp lên cảnh mới trong TRANSITION_FRAMES khung đầu).
 * Tên dùng trong shotlist.transition_in. Hai cảnh liền nhau không được trùng tên (check_shots.py).
 */
export const TRANSITIONS = [
  'cut', 'fade', 'slide-left', 'slide-up', 'zoom-in', 'zoom-out', 'blur-in', 'wipe-right', 'iris', 'tilt-in',
] as const;
export type TransitionName = (typeof TRANSITIONS)[number];

export const TRANSITION_FRAMES = 14;

const ease = Easing.bezier(0.22, 1, 0.36, 1);

export const TransitionIn: React.FC<{ name: string; children: React.ReactNode }> = ({ name, children }) => {
  const f = useCurrentFrame();
  const p = interpolate(f, [0, TRANSITION_FRAMES], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: ease });
  let style: React.CSSProperties = {};
  switch (name) {
    case 'fade': style = { opacity: p }; break;
    case 'slide-left': style = { transform: `translateX(${(1 - p) * 100}%)` }; break;
    case 'slide-up': style = { transform: `translateY(${(1 - p) * 100}%)` }; break;
    case 'zoom-in': style = { transform: `scale(${0.82 + 0.18 * p})`, opacity: p }; break;
    case 'zoom-out': style = { transform: `scale(${1.25 - 0.25 * p})`, opacity: p }; break;
    case 'blur-in': style = { filter: `blur(${(1 - p) * 24}px)`, opacity: p }; break;
    case 'wipe-right': style = { clipPath: `inset(0 ${(1 - p) * 100}% 0 0)` }; break;
    case 'iris': style = { clipPath: `circle(${p * 75}% at 50% 50%)` }; break;
    case 'tilt-in': style = { transform: `perspective(1600px) rotateX(${(1 - p) * 35}deg)`, opacity: p, transformOrigin: '50% 100%' }; break;
    default: style = {};
  }
  return <AbsoluteFill style={style}>{children}</AbsoluteFill>;
};
