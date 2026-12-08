export type Aspect = '9:16' | '16:9' | '1:1';

export type Shot = {
  id: string;
  idea_ids: string[];
  start: number;
  end: number;
  kind: 'card' | 'playwright';
  card: string | null;
  style_key: string | null;
  transition_in: string;
  clip: string | null;
};

export type Sentence = {
  idx: number;
  idea_id: string;
  text: string;
  start: number;
  end: number;
};

export type LogoCfg = {
  /** Tên file trong public/ (new_project.py chép từ job.json). */
  path: string;
  position: 'top-right' | 'top-left' | 'bottom-right' | 'bottom-left';
  /** Cạnh dài nhất của logo = size × cạnh ngắn của khung. */
  size: number;
  opacity: number;
};

/** Nhận diện kênh (job.json → branding). Thời gian shotlist/timing tính từ đầu phần nội dung, sau intro. */
export type Branding = {
  channel: string | null;
  logo: LogoCfg | null;
  /** sfx: tiếng intro tự sinh (public/intro_sfx.wav), null = intro im lặng. */
  intro: { seconds: number; title: string | null; sound?: boolean; sfx?: string | null } | null;
  outro: { seconds: number; text: string; voice: boolean; audio: string | null } | null;
};

export type RemakeProps = {
  shotlist: { aspect: Aspect; fps: 60; shots: Shot[] };
  timing: { tempo: number; voice: string; sample_rate: number; sentences: Sentence[] };
  audio: string;
  bgm: string | null;
  bgmVolume?: number;
  subtitles?: boolean;
  branding?: Branding | null;
};

/** Props mọi component cảnh nhận được. Thời gian trong `sentences` tính theo giây từ đầu CẢNH. */
export type ShotProps = {
  shot: Shot;
  sentences: Sentence[];
  width: number;
  height: number;
};

export const SIZES: Record<Aspect, { width: number; height: number }> = {
  '9:16': { width: 1080, height: 1920 },
  '16:9': { width: 1920, height: 1080 },
  '1:1': { width: 1080, height: 1080 },
};

export const FPS = 60;
