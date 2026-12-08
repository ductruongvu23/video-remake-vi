// Kiểm thử khói cho record_playwright.mjs: trang HTML cục bộ, 3 thao tác.
//   node tests/record_smoke.mjs
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'vrsmoke-'));
const html = path.join(dir, 'trang thử.html');
fs.writeFileSync(html, `<!doctype html><meta charset="utf-8"><body style="font:24px sans-serif;padding:40px">
<input id="q" placeholder="Nhập"><button id="b" onclick="document.getElementById('r').textContent='Đã bấm: '+q.value">Bấm</button>
<p id="r"></p></body>`);
const steps = path.join(dir, 'steps.json');
fs.writeFileSync(steps, JSON.stringify([
  { action: 'goto', url: pathToFileURL(html).href, label: 'mở trang' },
  { action: 'type', selector: '#q', text: 'xin chào', label: 'gõ chữ' },
  { action: 'click', selector: '#b', label: 'bấm nút' },
]));
const out = path.join(dir, 'clip.mp4');
const r = spawnSync(process.execPath, [path.join(here, '..', 'scripts', 'record_playwright.mjs'), '--script', steps, '--out', out,
  '--size', '800x500'], { stdio: 'inherit' });
if (r.status !== 0) { console.error('FAIL: record lỗi'); process.exit(1); }
const acts = JSON.parse(fs.readFileSync(out.replace('.mp4', '.actions.json'), 'utf8'));
const ok = fs.statSync(out).size > 10000 && acts.length === 3 && acts.every((a, i) => i === 0 || a.t > acts[i - 1].t);
console.log(ok ? `PASS ${JSON.stringify(acts)}` : 'FAIL');
process.exit(ok ? 0 : 1);
