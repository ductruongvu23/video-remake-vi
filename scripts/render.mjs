#!/usr/bin/env node
// Render video cuối của một job (sau new_project.py).
//   node scripts/render.mjs --job JOB                 → JOB/final.mp4 (+ JOB/final-nobgm.mp4 nếu có BGM)
//   node scripts/render.mjs still --job JOB --at 12.5 --out frame.png   → ảnh tĩnh tại giây 12.5 của shotlist
//     (có intro thì tự cộng độ dài intro; thêm --abs để dùng giây tuyệt đối, vd. chụp intro/outro)
// Từ chối render bản giao khi check_shots.py chưa đạt hoặc còn cảnh chưa cài (Placeholder).
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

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

function run(args) {
  args = [...args, ...extra];
  const r = spawnSync(`"${bin}"`, args.map((a) => (/[\s"]/.test(a) ? `"${a}"` : a)), {
    cwd: proj, stdio: 'inherit', shell: true,
  });
  if (r.status !== 0) die(`remotion ${args[0]} thất bại (mã ${r.status})`);
}

if (mode === 'still') {
  // --at 3.5            → một ảnh (--out tuỳ chọn)
  // --at 1,4.2,9 [--prefix raw]  → nhiều ảnh trong JOB/stills/, chỉ đóng gói (bundle) một lần
  // --at tính theo thời gian của shotlist (từ đầu phần nội dung); có intro thì tự cộng độ dài intro.
  // --abs: --at là giây tuyệt đối của video (để chụp chính intro/outro).
  const off = flag('abs') ? 0 : Number(props.branding?.intro?.seconds ?? 0);
  const ats = String(arg('at', '0')).split(',').map(Number);
  const { createRequire } = await import('node:module');
  const req = createRequire(path.join(nm, 'package.json'));
  const { bundle } = req('@remotion/bundler');
  const { selectComposition, renderStill, openBrowser } = req('@remotion/renderer');
  const browserExecutable = extra[0]?.split('=').slice(1).join('=') ?? null;
  const serveUrl = await bundle({ entryPoint: path.join(proj, 'src', 'index.ts'), publicDir: path.join(proj, 'public') });
  const puppeteerInstance = await openBrowser('chrome', { browserExecutable });
  const comp = await selectComposition({ serveUrl, id: 'Remake', inputProps: props, puppeteerInstance });
  for (const at of ats) {
    const out = ats.length === 1 && arg('out') ? path.resolve(arg('out'))
      : path.join(job, 'stills', `${arg('prefix', 't')}-${at.toFixed(2)}.png`);
    fs.mkdirSync(path.dirname(out), { recursive: true });
    const frame = Math.min(comp.durationInFrames - 1, Math.round((at + off) * comp.fps));
    await renderStill({ composition: comp, serveUrl, output: out, frame, inputProps: props, puppeteerInstance });
    console.log(`OK ảnh tĩnh: ${out}`);
  }
  await puppeteerInstance.close({ silent: true });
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
  const missing = props.shotlist.shots
    .filter((s) => s.kind === 'card' && !new RegExp(`\\b${s.id}\\b`).test(reg.split('SHOTS')[1] ?? ''))
    .map((s) => s.id);
  if (missing.length) die(`Còn cảnh chưa cài/đăng ký trong src/shots/index.ts: ${missing.join(', ')}`);
}

const common = ['--codec=h264', '--audio-codec=aac', '--crf=18', '--pixel-format=yuv420p'];
const finalOut = path.join(job, 'final.mp4');
run(['render', 'src/index.ts', 'Remake', finalOut, `--props=${propsPath}`, ...common]);
console.log(`OK ${finalOut}`);
if (props.bgm) {
  const noBgm = path.join(proj, 'public', 'props-nobgm.json');
  fs.writeFileSync(noBgm, JSON.stringify({ ...props, bgm: null }));
  const out2 = path.join(job, 'final-nobgm.mp4');
  run(['render', 'src/index.ts', 'Remake', out2, `--props=${noBgm}`, ...common]);
  console.log(`OK ${out2}`);
}
