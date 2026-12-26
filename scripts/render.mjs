#!/usr/bin/env node
// Render video cuối của một job (sau new_project.py).
//   node scripts/render.mjs --job JOB            → JOB/final.mp4 (+ final-nobgm.mp4 nếu có BGM)
//       Render THEO ĐOẠN: mỗi cảnh (và intro/outro) là một đoạn hình trong JOB/segments/, tiếng render riêng một lần,
//       rồi ghép bằng ffmpeg (không nén lại). Lần sau chỉ render lại đoạn có thay đổi (mã cảnh, thẻ, câu thoại,
//       khung chung…) — sửa 1 cảnh chỉ mất vài chục giây.
//       --only S12,S14   ép render lại các đoạn này (kể cả khi không thấy đổi)
//       --full           render cả video một lượt như cũ (không dùng đoạn)
//   node scripts/render.mjs still --job JOB --shots all|S01,S05 [--prefix v1] [--pos 0.7]
//       → ảnh tĩnh mỗi cảnh ở 70% thời lượng cảnh (JOB/stills/v1-S01.png…) + BẢNG GỘP v1-sheet-N.jpg để xem một lần
//   node scripts/render.mjs still --job JOB --at 12.5[,20] [--out frame.png] [--prefix p]
//       → ảnh tĩnh tại giây 12.5 của shotlist (có intro thì tự cộng; --abs = giây tuyệt đối, vd. chụp intro/outro)
// Lệnh chạy tới khi xong rồi mới thoát và chỉ in vài dòng tóm tắt; tiến độ chi tiết ghi vào JOB/render.log.
// → Agent chạy ở tiền cảnh (timeout ≥ 20 phút), KHÔNG chạy nền rồi hỏi tiến độ.
// Từ chối render bản giao khi check_shots.py chưa đạt hoặc còn cảnh chưa cài (Placeholder).
import { spawnSync } from 'node:child_process';
import crypto from 'node:crypto';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { coreFiles, shotDeps } from './seg_deps.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));

const argv = process.argv.slice(2);
const mode = argv[0] === 'still' ? 'still' : 'render';
const arg = (k, d = null) => {
  const i = argv.indexOf(`--${k}`);
  return i >= 0 ? argv[i + 1] : d;
};
const flag = (k) => argv.includes(`--${k}`);
const die = (m) => { console.error(m); process.exit(1); };

const job = path.resolve(arg('job') ?? die('Thiếu --job'));
const proj = path.join(job, 'remotion');
const propsPath = path.join(proj, 'public', 'props.json');
if (!fs.existsSync(propsPath)) die('Chưa có dự án Remotion. Chạy scripts/new_project.py --job JOB trước.');
const props = JSON.parse(fs.readFileSync(propsPath, 'utf8'));
// node_modules là junction tới ~/.video-remake-vi/remotion — dùng đường dẫn thật (ngắn) để tránh giới hạn
// 260 ký tự của Windows khi job nằm sâu.
const nm = fs.realpathSync(path.join(proj, 'node_modules'));
const bin = path.join(nm, '.bin', process.platform === 'win32' ? 'remotion.cmd' : 'remotion');
const chromeDir = path.join(nm, '.remotion', 'chrome-headless-shell');
const extra = [];
if (fs.existsSync(chromeDir)) {
  const exe = fs.readdirSync(chromeDir, { recursive: true })
    .find((p) => /chrome-headless-shell(\.exe)?$/.test(String(p)) && fs.statSync(path.join(chromeDir, String(p))).isFile());
  if (exe) extra.push(`--browser-executable=${path.join(chromeDir, String(exe))}`);
}
const browserExecutable = extra[0]?.split('=').slice(1).join('=') ?? null;
const VHOME = process.env.VREMAKE_HOME ?? path.join(os.homedir(), '.video-remake-vi');
const logPath = path.join(job, 'render.log');
const log = (m) => fs.appendFileSync(logPath, `${new Date().toISOString().slice(11, 19)} ${m}\n`);

function ffmpegBin() {
  try {
    const cfg = JSON.parse(fs.readFileSync(path.join(VHOME, 'config.json'), 'utf8'));
    if (cfg.ffmpeg && fs.existsSync(cfg.ffmpeg)) return cfg.ffmpeg;
  } catch { /* chưa có config */ }
  const b = path.join(VHOME, 'bin', process.platform === 'win32' ? 'ffmpeg.exe' : 'ffmpeg');
  return fs.existsSync(b) ? b : 'ffmpeg';
}
function pythonBin() {
  const c = process.platform === 'win32' ? path.join(VHOME, 'venv', 'Scripts', 'python.exe') : path.join(VHOME, 'venv', 'bin', 'python');
  return fs.existsSync(c) ? c : 'python';
}

function run(args) {
  args = [...args, ...extra];
  const r = spawnSync(`"${bin}"`, args.map((a) => (/[\s"]/.test(a) ? `"${a}"` : a)), {
    cwd: proj, stdio: 'inherit', shell: true,
  });
  if (r.status !== 0) die(`remotion ${args[0]} thất bại (mã ${r.status})`);
}

async function open(inputProps = props) {
  const { createRequire } = await import('node:module');
  const req = createRequire(path.join(nm, 'package.json'));
  const { bundle } = req('@remotion/bundler');
  const R = req('@remotion/renderer');
  const serveUrl = await bundle({ entryPoint: path.join(proj, 'src', 'index.ts'), publicDir: path.join(proj, 'public') });
  const puppeteerInstance = await R.openBrowser('chrome', { browserExecutable });
  const comp = await R.selectComposition({ serveUrl, id: 'Remake', inputProps, puppeteerInstance });
  return { R, serveUrl, puppeteerInstance, comp };
}

// Bundle webpack của Remotion nằm trong thư mục tạm (~90 MB mỗi lần) và không tự xoá — lượt nghiệm thu 2026-12-09
// để lại 289 thư mục ≈ 8 GB làm đầy ổ C. Xoá ngay khi dùng xong (chỉ đúng thư mục bundle trong tmp).
function dropBundle(serveUrl) {
  try {
    const p = path.resolve(serveUrl);
    if (path.basename(p).startsWith('remotion-webpack-bundle-') && !path.relative(os.tmpdir(), p).startsWith('..')) {
      fs.rmSync(p, { recursive: true, force: true });
    }
  } catch { /* không quan trọng */ }
}

// ---- Thời điểm các cảnh (khớp Remake.tsx) ----
const FPS = 60;
const introF = Math.round((props.branding?.intro?.seconds ?? 0) * FPS);
const outroF = Math.round((props.branding?.outro?.seconds ?? 0) * FPS);
const shots = props.shotlist.shots;

function segments(total) {
  const contentF = Math.max(1, total - introF - outroF);
  const segs = [];
  if (introF > 0) segs.push({ name: 'INTRO', from: 0, to: introF - 1 });
  shots.forEach((s, i) => {
    const a = introF + Math.round(s.start * FPS);
    const b = i + 1 < shots.length ? introF + Math.round(shots[i + 1].start * FPS) - 1 : introF + contentF - 1;
    segs.push({ name: s.id, from: i === 0 ? introF : a, to: b, shot: s });
  });
  if (outroF > 0) segs.push({ name: 'OUTRO', from: introF + contentF, to: total - 1 });
  return segs.filter((s) => s.to >= s.from);
}

if (mode === 'still') {
  const prefix = arg('prefix', 't');
  const want = arg('shots');
  const off = flag('abs') ? 0 : introF / FPS;
  const { R, serveUrl, puppeteerInstance, comp } = await open();
  const jobs = [];
  if (want) {
    const poss = String(arg('pos', '0.7')).split(',').map(Number); // nhiều mốc: --pos 0.5,0.9
    const ids = want === 'all' ? shots.map((s) => s.id) : want.split(',').map((x) => x.trim());
    for (const id of ids) {
      const s = shots.find((x) => x.id === id) ?? die(`Không có cảnh ${id} trong shotlist`);
      for (const pos of poss) {
        const tag = poss.length > 1 ? `@${Math.round(pos * 100)}` : '';
        jobs.push({ t: off + s.start + (s.end - s.start) * pos, out: path.join(job, 'stills', `${prefix}-${id}${tag}.png`), label: id + tag });
      }
    }
  } else {
    const ats = String(arg('at', '0')).split(',').map(Number);
    for (const at of ats) {
      jobs.push({ t: at + off, label: at.toFixed(2),
        out: ats.length === 1 && arg('out') ? path.resolve(arg('out')) : path.join(job, 'stills', `${prefix}-${at.toFixed(2)}.png`) });
    }
  }
  for (const j of jobs) {
    fs.mkdirSync(path.dirname(j.out), { recursive: true });
    const frame = Math.min(comp.durationInFrames - 1, Math.round(j.t * comp.fps));
    await R.renderStill({ composition: comp, serveUrl, output: j.out, frame, inputProps: props, puppeteerInstance });
  }
  await puppeteerInstance.close({ silent: true });
  dropBundle(serveUrl);
  console.log(`OK ${jobs.length} ảnh tĩnh trong ${path.join(job, 'stills')} (${prefix}-*)`);
  if (jobs.length > 1) {
    const sheetBase = path.join(job, 'stills', `${prefix}-sheet`);
    const r = spawnSync(pythonBin(), [path.join(HERE, 'contact_sheet.py'),
      '--out', sheetBase, '--aspect', props.shotlist.aspect, ...(flag('dense') ? ['--dense'] : []),
      ...jobs.flatMap((j) => ['--img', `${j.out}::${j.label}`])], { encoding: 'utf8' });
    if (r.status === 0) process.stdout.write(r.stdout);
    else console.log(`(không tạo được bảng gộp: ${(r.stderr || '').trim().split('\n').pop()})`);
  }
  process.exit(0);
}

// ---- Cổng trước khi render bản giao ----
const check = path.join(job, 'shots_check.json');
const shotlist = path.join(job, 'shotlist.json');
if (!fs.existsSync(check)) die('Chưa chạy check_shots.py.');
const chk = JSON.parse(fs.readFileSync(check, 'utf8'));
if (!chk.ok) die('check_shots.py chưa đạt — sửa shotlist.json rồi chạy lại.');
if (fs.statSync(check).mtimeMs < fs.statSync(shotlist).mtimeMs) die('shotlist.json đã đổi sau lần kiểm cuối — chạy lại check_shots.py.');
if (!flag('allow-placeholder')) {
  const reg = fs.readFileSync(path.join(proj, 'src', 'shots', 'index.ts'), 'utf8');
  const missing = shots
    .filter((s) => s.kind === 'card' && !new RegExp(`\\b${s.id}\\b`).test(reg.split('SHOTS')[1] ?? ''))
    .map((s) => s.id);
  if (missing.length) die(`Còn cảnh chưa cài/đăng ký trong src/shots/index.ts: ${missing.join(', ')}`);
}

const finalOut = path.join(job, 'final.mp4');
const noBgmOut = path.join(job, 'final-nobgm.mp4');
fs.writeFileSync(logPath, '');

if (flag('full')) {
  const common = ['--codec=h264', '--audio-codec=aac', '--crf=18', '--pixel-format=yuv420p', '--log=error'];
  run(['render', 'src/index.ts', 'Remake', finalOut, `--props=${propsPath}`, ...common]);
  console.log(`OK ${finalOut}`);
  if (props.bgm) {
    const noBgm = path.join(proj, 'public', 'props-nobgm.json');
    fs.writeFileSync(noBgm, JSON.stringify({ ...props, bgm: null }));
    run(['render', 'src/index.ts', 'Remake', noBgmOut, `--props=${noBgm}`, ...common]);
    console.log(`OK ${noBgmOut}`);
  }
  process.exit(0);
}

// ---- Khoá (dấu vân tay) của từng đoạn: đổi khoá → render lại đoạn đó ----
const src = path.join(proj, 'src');
const shotsDir = path.join(src, 'shots');
const pub = path.join(proj, 'public');
const sha = (x) => crypto.createHash('sha1').update(typeof x === 'string' || Buffer.isBuffer(x) ? x : JSON.stringify(x)).digest('hex');
const walk = (d) => (fs.existsSync(d) ? fs.readdirSync(d, { recursive: true }).map((p) => path.join(d, String(p)))
  .filter((p) => fs.statSync(p).isFile()).sort() : []);
const fileHash = (files) => sha(files.map((f) => `${path.relative(proj, f)}:${sha(fs.readFileSync(f))}`).join('\n'));
const AUDIO_SKIP = new Set(['props.json', 'props-nobgm.json', props.audio, props.bgm, props.branding?.outro?.audio,
  props.branding?.intro?.sfx].filter(Boolean));
const pubFiles = walk(pub).filter((f) => !AUDIO_SKIP.has(path.relative(pub, f).split(path.sep).join('/')));
const pubRel = pubFiles.map((f) => path.relative(pub, f).split(path.sep).join('/'));
// File public được nhắc tới trong đoạn mã → tính vào khoá (theo kích thước + thời điểm sửa).
const pubUsed = (text) => pubFiles.filter((f, i) => text.includes(pubRel[i]) || text.includes(path.basename(f)))
  .map((f) => { const st = fs.statSync(f); return `${path.relative(pub, f)}:${st.size}:${Math.round(st.mtimeMs)}`; });

const cardDirOf = (f) => {
  const rel = path.relative(path.join(shotsDir, 'cards'), f).split(path.sep);
  return rel[0] !== '..' && rel.length > 1 && !rel[0].startsWith('_') ? rel[0] : null;
};
// File khung = lần theo import từ src/index.ts, không đi vào sổ cảnh shots/index.ts (xem seg_deps.mjs).
// Thêm file không phải mã nằm ngoài shots/ (font, css…). Helper chỉ cảnh dùng (vd. shots/kit.tsx) KHÔNG còn là file chung.
const isUnder = (f, d) => !path.relative(d, f).startsWith('..');
const commonFiles = [...new Set([...coreFiles(src),
  ...walk(src).filter((f) => !/\.(tsx?|jsx?|mjs)$/.test(f) && !isUnder(f, shotsDir))])].sort();
const commonText = commonFiles.map((f) => fs.readFileSync(f, 'utf8')).join('\n');
const commonKey = sha({
  files: fileHash(commonFiles), pub: pubUsed(commonText), aspect: props.shotlist.aspect,
  subtitles: props.subtitles ?? true, branding: props.branding ?? null,
  logo: props.branding?.logo ? pubUsed(props.branding.logo.path) : null,
});

function shotKey(s) {
  // Mã cảnh: file cảnh (hoặc riêng khối export của cảnh nếu file chứa nhiều cảnh) + mọi file nó import (trừ khung).
  const deps = shotDeps(src, s.id);
  const seen = new Set(deps.map(([f]) => f));
  for (const [f] of deps) {
    const d = cardDirOf(f); // thẻ shotcraft: tính cả thư mục thẻ (ảnh, json đi kèm)
    if (d) for (const x of walk(path.join(shotsDir, 'cards', d))) if (!seen.has(x)) { seen.add(x); deps.push([x, fs.readFileSync(x)]); }
  }
  deps.sort((a, b) => (a[0] < b[0] ? -1 : 1));
  const code = sha(deps.map(([f, t]) => `${path.relative(proj, f)}:${sha(t)}`).join('\n'));
  const allText = deps.filter(([f]) => /\.(tsx?|json|css)$/.test(f)).map(([, t]) => String(t)).join('\n');
  const sentences = props.timing.sentences.filter((x) => x.end > s.start && x.start < s.end);
  return sha({ c: commonKey, s, code, pub: pubUsed(allText + (s.clip ?? '')), sentences });
}

const t0 = Date.now();
const { R, serveUrl, puppeteerInstance, comp } = await open();
const segs = segments(comp.durationInFrames);
const segDir = path.join(job, 'segments');
fs.mkdirSync(segDir, { recursive: true });
const manPath = path.join(segDir, 'manifest.json');
const man = fs.existsSync(manPath) ? JSON.parse(fs.readFileSync(manPath, 'utf8')) : { segments: {} };
const only = new Set((arg('only') ?? '').split(',').map((x) => x.trim()).filter(Boolean));
// Đầu mỗi cảnh (trừ 'cut') còn thấy cảnh trước nằm dưới (Remake.tsx) → cảnh trước đổi thì đoạn này cũng phải render lại.
segs.forEach((s, i) => {
  const under = s.shot && s.shot.transition_in !== 'cut' ? segs[i - 1]?.shot : null;
  s.key = sha({ k: s.shot ? shotKey(s.shot) : commonKey, under: under ? shotKey(under) : null, n: s.name, from: s.from, to: s.to });
});

const todo = segs.filter((s) => only.has(s.name) || man.segments[s.name]?.key !== s.key
  || !fs.existsSync(path.join(segDir, `${s.name}.mp4`)));
log(`${segs.length} đoạn, cần render ${todo.length}: ${todo.map((s) => s.name).join(', ')}`);
for (const [i, s] of todo.entries()) {
  const out = path.join(segDir, `${s.name}.mp4`);
  let last = -10;
  await R.renderMedia({
    composition: comp, serveUrl, codec: 'h264', crf: 18, pixelFormat: 'yuv420p', muted: true,
    frameRange: [s.from, s.to], outputLocation: out, inputProps: props, puppeteerInstance, overwrite: true,
    logLevel: 'error',
    onProgress: ({ progress }) => {
      const p = Math.floor(progress * 100);
      if (p >= last + 25) { last = p; log(`[${i + 1}/${todo.length}] ${s.name} ${p}%`); }
    },
  });
  man.segments[s.name] = { key: s.key, from: s.from, to: s.to };
  fs.writeFileSync(manPath, JSON.stringify(man, null, 2)); // ghi sau mỗi đoạn → dừng giữa chừng vẫn giữ được phần đã xong
}

// ---- Tiếng: render riêng (giọng đọc, outro, nhạc nền) ----
const audioStat = (rel) => {
  if (!rel) return null;
  const f = path.join(pub, rel);
  if (!fs.existsSync(f)) return null;
  const st = fs.statSync(f);
  return `${rel}:${st.size}:${Math.round(st.mtimeMs)}`;
};
const audioKey = (p) => sha({ n: comp.durationInFrames, intro: introF, outro: outroF, a: audioStat(p.audio),
  o: audioStat(p.branding?.outro?.audio), i: audioStat(p.branding?.intro?.sfx), b: audioStat(p.bgm), v: p.bgmVolume ?? null, src: fileHash(commonFiles) });
async function renderAudio(name, p) {
  const out = path.join(segDir, `${name}.wav`);
  const key = audioKey(p);
  if (man.audio?.[name] === key && fs.existsSync(out)) return out;
  log(`render tiếng ${name}`);
  const c = p === props ? comp : await R.selectComposition({ serveUrl, id: 'Remake', inputProps: p, puppeteerInstance });
  await R.renderMedia({ composition: c, serveUrl, codec: 'wav', outputLocation: out, inputProps: p,
    puppeteerInstance, overwrite: true, logLevel: 'error', enforceAudioTrack: true });
  man.audio = { ...(man.audio ?? {}), [name]: key };
  fs.writeFileSync(manPath, JSON.stringify(man, null, 2));
  return out;
}
const audioMain = await renderAudio('audio', props);
const audioNoBgm = props.bgm ? await renderAudio('audio-nobgm', { ...props, bgm: null }) : null;
await puppeteerInstance.close({ silent: true });
dropBundle(serveUrl);

// ---- Ghép (không nén lại hình) ----
const listPath = path.join(segDir, 'list.txt');
fs.writeFileSync(listPath, segs.map((s) => `file '${path.join(segDir, `${s.name}.mp4`).replace(/\\/g, '/').replace(/'/g, "'\\''")}'`).join('\n') + '\n');
const ff = ffmpegBin();
function mux(audio, out) {
  const r = spawnSync(ff, ['-y', '-hide_banner', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', listPath,
    '-i', audio, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '320k', '-shortest',
    '-movflags', '+faststart', out], { encoding: 'utf8' });
  if (r.status !== 0) die(`ffmpeg ghép đoạn thất bại: ${(r.stderr || '').trim().slice(-800)}`);
}
mux(audioMain, finalOut);
if (audioNoBgm) mux(audioNoBgm, noBgmOut);

// Dọn đoạn thừa (cảnh đã bị xoá/đổi tên).
const keep = new Set(segs.map((s) => `${s.name}.mp4`));
for (const f of fs.readdirSync(segDir)) {
  if (f.endsWith('.mp4') && !keep.has(f)) fs.unlinkSync(path.join(segDir, f));
}
for (const n of Object.keys(man.segments)) if (!keep.has(`${n}.mp4`)) delete man.segments[n];
fs.writeFileSync(manPath, JSON.stringify(man, null, 2));

const sec = Math.round((Date.now() - t0) / 1000);
const names = todo.map((s) => s.name);
console.log(`OK ${finalOut}${audioNoBgm ? ` + ${path.basename(noBgmOut)}` : ''} · ${segs.length} đoạn: render ${todo.length}`
  + `${names.length ? ` (${names.slice(0, 12).join(', ')}${names.length > 12 ? '…' : ''})` : ''}, dùng lại ${segs.length - todo.length} · ${sec} s`);
