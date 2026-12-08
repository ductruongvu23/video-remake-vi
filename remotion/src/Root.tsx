import React from 'react';
import { Composition, type CalculateMetadataFunction } from 'remotion';
import { Remake } from './Remake';
import { FPS, SIZES, type RemakeProps } from './types';

const calc: CalculateMetadataFunction<RemakeProps> = ({ props }) => {
  const size = SIZES[props.shotlist.aspect] ?? SIZES['9:16'];
  const lastShot = Math.max(...props.shotlist.shots.map((s) => s.end));
  const lastSpeech = Math.max(...props.timing.sentences.map((s) => s.end));
  const intro = props.branding?.intro?.seconds ?? 0;
  const outro = props.branding?.outro?.seconds ?? 0;
  const content = Math.ceil(Math.max(lastShot, lastSpeech) * FPS);
  return { ...size, fps: FPS, durationInFrames: Math.round(intro * FPS) + content + Math.round(outro * FPS) };
};

const demo: RemakeProps = {
  shotlist: { aspect: '9:16', fps: 60, shots: [
    { id: 'S01', idea_ids: ['I01'], start: 0, end: 2, kind: 'card', card: 'demo', style_key: null, transition_in: 'cut', clip: null },
  ] },
  timing: { tempo: 1.12, voice: 'demo', sample_rate: 48000, sentences: [
    { idx: 0, idea_id: 'I01', text: 'Xin chào', start: 0, end: 1.5 },
  ] },
  audio: 'narration.wav',
  bgm: null,
};

export const Root: React.FC = () => (
  <Composition id="Remake" component={Remake} defaultProps={demo} calculateMetadata={calc}
    width={1080} height={1920} fps={FPS} durationInFrames={120} />
);
