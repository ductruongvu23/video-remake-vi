import React from 'react';
import { AbsoluteFill, Audio, Sequence, staticFile, useVideoConfig } from 'remotion';
import { SHOTS } from './shots';
import { ClipShot } from './shots/ClipShot';
import { Placeholder } from './shots/Placeholder';
import { Subtitles } from './Subtitles';
import { TransitionIn } from './transitions';
import type { RemakeProps } from './types';

export const Remake: React.FC<RemakeProps> = ({ shotlist, timing, audio, bgm, bgmVolume = 0.12, subtitles = true }) => {
  const { fps, width, height } = useVideoConfig();
  return (
    <AbsoluteFill style={{ background: '#0c0f14' }}>
      {shotlist.shots.map((shot) => {
        const from = Math.round(shot.start * fps);
        const dur = Math.max(1, Math.round(shot.end * fps) - from);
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
      {bgm && <Audio src={staticFile(bgm)} volume={bgmVolume} loop />}
    </AbsoluteFill>
  );
};
