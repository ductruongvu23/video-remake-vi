// Lớp chuyển đổi cho demo của video-shotcraft (viết ở 30 fps, khung 1920×1080).
// import_card.py đổi `from 'remotion'` trong demo thành `from '<...>/_shim'`.
// Demo thấy: fps = 30, kích thước 1920×1080, frame đếm theo 30 fps (có thể tăng tốc qua DemoClock).
import React, { createContext, useContext } from 'react';
import * as R from 'remotion';

export * from 'remotion';

// demoFrames: độ dài gốc của demo (hằng *_DURATION). Có thì demo thấy durationInFrames = demoFrames
// và frame bị chặn ở khung cuối → giữ tư thế cuối thay vì chạy tiếp/quay lại.
type Clock = { speed: number; demoFrames?: number };
export const DemoClock = createContext<Clock>({ speed: 1 });

const toDemo = (realFrames: number, fps: number, speed: number) => Math.floor((realFrames * 30 * speed) / fps);
const toReal = (demoFrames: number, fps: number, speed: number) => Math.round((demoFrames * fps) / (30 * speed));

export const useCurrentFrame = (): number => {
  const f = R.useCurrentFrame();
  const { fps } = R.useVideoConfig();
  const { speed, demoFrames } = useContext(DemoClock);
  const d = toDemo(f, fps, speed);
  return demoFrames ? Math.min(d, demoFrames - 1) : d;
};

export const useVideoConfig = () => {
  const c = R.useVideoConfig();
  const { speed, demoFrames } = useContext(DemoClock);
  return { ...c, fps: 30, width: 1920, height: 1080,
    durationInFrames: demoFrames ?? toDemo(c.durationInFrames, c.fps, speed) };
};

export const Sequence: React.FC<React.ComponentProps<typeof R.Sequence>> = (props) => {
  const { fps } = R.useVideoConfig();
  const { speed } = useContext(DemoClock);
  const from = props.from === undefined ? undefined : toReal(props.from, fps, speed);
  const dur = props.durationInFrames === undefined || !Number.isFinite(props.durationInFrames)
    ? props.durationInFrames : Math.max(1, toReal(props.durationInFrames, fps, speed));
  return <R.Sequence {...props} from={from} durationInFrames={dur} />;
};

export const Freeze: React.FC<React.ComponentProps<typeof R.Freeze>> = (props) => {
  const { fps } = R.useVideoConfig();
  const { speed } = useContext(DemoClock);
  return <R.Freeze {...props} frame={toReal(props.frame, fps, speed)} />;
};

export const Loop: React.FC<React.ComponentProps<typeof R.Loop>> = (props) => {
  const { fps } = R.useVideoConfig();
  const { speed } = useContext(DemoClock);
  return <R.Loop {...props} durationInFrames={Math.max(1, toReal(props.durationInFrames, fps, speed))} />;
};
