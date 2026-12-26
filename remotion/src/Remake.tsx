import React from 'react';
import { AbsoluteFill, Audio, Sequence, staticFile, useVideoConfig } from 'remotion';
import { SHOTS } from './shots';
import { ClipShot } from './shots/ClipShot';
import { Placeholder } from './shots/Placeholder';
import { Subtitles } from './Subtitles';
import { TransitionIn, TRANSITION_FRAMES } from './transitions';
import { Intro, LogoInsetContext, LogoOverlay, Outro, logoInset } from './Branding';
import type { RemakeProps } from './types';
import theme from './shots/theme.json';

/** Phần nội dung: các cảnh + phụ đề + giọng đọc. Thời gian tính từ đầu phần này. */
const Content: React.FC<RemakeProps> = ({ shotlist, timing, audio, subtitles = true }) => {
  const { fps, width, height } = useVideoConfig();
  return (
    <AbsoluteFill>
      {shotlist.shots.map((shot, i) => {
        const from = Math.round(shot.start * fps);
        // Giữ cảnh này nằm dưới trong lúc cảnh sau đang vào; không giữ thì màn hình nháy màu nền.
        const next = shotlist.shots[i + 1];
        const hold = next && next.transition_in !== 'cut' ? TRANSITION_FRAMES : 0;
        const dur = Math.max(1, Math.round(shot.end * fps) - from) + hold;
        const sentences = timing.sentences
          .filter((s) => s.end > shot.start && s.start < shot.end)
          .map((s) => ({ ...s, start: s.start - shot.start, end: s.end - shot.start }));
        const Comp = SHOTS[shot.id] ?? (shot.kind === 'playwright' ? ClipShot : Placeholder);
        return (
          <Sequence key={shot.id} from={from} durationInFrames={dur} name={`${shot.id} · ${shot.card ?? shot.kind}`}>
            <TransitionIn name={shot.transition_in}>
              <Comp shot={shot} sentences={sentences} width={width} height={height} />
            </TransitionIn>
          </Sequence>
        );
      })}
      {subtitles && <Subtitles sentences={timing.sentences} />}
      <Audio src={staticFile(audio)} />
    </AbsoluteFill>
  );
};

export const Remake: React.FC<RemakeProps> = (props) => {
  const { fps, width, height, durationInFrames } = useVideoConfig();
  const { bgm, bgmVolume = 0.12, branding: b } = props;
  const introF = Math.round((b?.intro?.seconds ?? 0) * fps);
  const outroF = Math.round((b?.outro?.seconds ?? 0) * fps);
  const contentF = Math.max(1, durationInFrames - introF - outroF);
  return (
    <AbsoluteFill style={{ background: theme.bg }}>
      {b && introF > 0 && (
        <Sequence durationInFrames={introF} name="Intro">
          <Intro b={b} seconds={b.intro!.seconds} />
        </Sequence>
      )}
      <Sequence from={introF} durationInFrames={contentF} name="Nội dung">
        <LogoInsetContext.Provider value={logoInset(b?.logo ?? null, width, height)}>
          <Content {...props} />
        </LogoInsetContext.Provider>
        {b?.logo && <LogoOverlay logo={b.logo} />}
      </Sequence>
      {b && outroF > 0 && (
        <Sequence from={introF + contentF} durationInFrames={outroF} name="Outro">
          <Outro b={b} seconds={b.outro!.seconds} />
        </Sequence>
      )}
      {bgm && <Audio src={staticFile(bgm)} volume={bgmVolume} loop />}
    </AbsoluteFill>
  );
};
