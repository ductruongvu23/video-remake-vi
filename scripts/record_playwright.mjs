#!/usr/bin/env node
// Quay màn hình một chuỗi thao tác trình duyệt bằng Playwright, ghi mốc thời gian từng thao tác.
//   node scripts/record_playwright.mjs --script STEPS.json --out CLIP.mp4 [--size 1280x800] [--headed]
// STEPS.json: [{ "action": "goto"|"click"|"type"|"press"|"hover"|"scroll"|"wait",
//                "url"?, "selector"?, "text"?, "key"?, "ms"?, "dy"?, "label": "mô tả ngắn" }]
// Đầu ra: CLIP.mp4 + CLIP.actions.json = [{ label, t }] (giây tính từ đầu clip, lúc thao tác BẮT ĐẦU).
// Con trỏ chuột được vẽ thêm lên trang để người xem thấy thao tác.
import { createRequire } from 'node:module';
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

const argv = process.argv.slice(2);
const arg = (k, d = null) => { const i = argv.indexOf(`--${k}`); return i >= 0 ? argv[i + 1] : d; };
const die = (m) => { console.error(m); process.exit(1); };

const vhome = process.env.VREMAKE_HOME ?? path.join(os.homedir(), '.video-remake-vi');
const cfg = JSON.parse(fs.readFileSync(path.join(vhome, 'config.json'), 'utf8'));
const require = createRequire(path.join(vhome, 'remotion', 'package.json'));
const { chromium } = require('playwright');

// Bỏ BOM: Set-Content -Encoding utf8 của PowerShell 5 ghi kèm BOM làm JSON.parse báo lỗi.
const steps = JSON.parse(fs.readFileSync(arg('script') ?? die('Thiếu --script'), 'utf8').replace(/^\uFEFF/, ''));
const out = path.resolve(arg('out') ?? die('Thiếu --out'));
const [W, H] = (arg('size', '1280x800')).split('x').map(Number);
const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'vrrec-'));

const CURSOR = `(() => {
  const add = () => {
    if (document.getElementById('__vr_cursor')) return;
    const c = document.createElement('div'); c.id = '__vr_cursor';
    Object.assign(c.style, { position: 'fixed', left: '0px', top: '0px', width: '22px', height: '22px', borderRadius: '50%',
      background: 'rgba(255,140,0,.85)', border: '3px solid #fff', boxShadow: '0 2px 10px rgba(0,0,0,.4)',
      transform: 'translate(-50%,-50%)', zIndex: 2147483647, pointerEvents: 'none', transition: 'width .1s,height .1s' });
    document.documentElement.appendChild(c);
    addEventListener('mousemove', (e) => { c.style.left = e.clientX + 'px'; c.style.top = e.clientY + 'px'; }, true);
    addEventListener('mousedown', () => { c.style.width = c.style.height = '30px'; }, true);
    addEventListener('mouseup', () => { c.style.width = c.style.height = '22px'; }, true);
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', add); else add();
})();`;

const browser = await chromium.launch({ headless: !argv.includes('--headed') });
const context = await browser.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: 1,
  recordVideo: { dir: tmpDir, size: { width: W, height: H } } });
await context.addInitScript(CURSOR);
const page = await context.newPage();
const t0 = Date.now();
const actions = [];
let mouse = { x: W / 2, y: H / 2 };

async function moveTo(selector) {
  const box = await page.locator(selector).first().boundingBox();
  if (!box) throw new Error(`Không thấy phần tử (hoặc đang ẩn): ${selector} — thử thêm \" >> visible=true\" hoặc chọn theo href`);
  const x = box.x + box.width / 2, y = box.y + box.height / 2;
  await page.mouse.move(x, y, { steps: 18 });
  mouse = { x, y };
}

try {
  for (const s of steps) {
    actions.push({ label: s.label ?? s.action, t: (Date.now() - t0) / 1000 });
    switch (s.action) {
      case 'goto': // trang có kết nối nền (GitHub, có #neo…) không bao giờ "yên mạng" → chờ load, rồi chờ thêm tối đa 5 s
        await page.goto(s.url, { waitUntil: 'load', timeout: 45000 });
        await page.waitForLoadState('networkidle', { timeout: 5000 }).catch(() => {});
        break;
      case 'click': await moveTo(s.selector); await page.mouse.down(); await page.mouse.up(); break;
      case 'hover': await moveTo(s.selector); break;
      case 'type': await moveTo(s.selector); await page.locator(s.selector).first().click();
        await page.keyboard.type(s.text ?? '', { delay: s.ms ?? 70 }); break;
      case 'press': await page.keyboard.press(s.key); break;
      case 'scroll': await page.mouse.move(mouse.x, mouse.y); await page.mouse.wheel(0, s.dy ?? 400); break;
      case 'wait': await page.waitForTimeout(s.ms ?? 800); break;
      default: throw new Error(`Thao tác không hỗ trợ: ${s.action}`);
    }
    await page.waitForTimeout(s.after ?? 350);
  }
  await page.waitForTimeout(600);
} finally {
  await context.close();
  await browser.close();
}

const webm = fs.readdirSync(tmpDir).find((f) => f.endsWith('.webm'));
if (!webm) die('Playwright không tạo được video.');
fs.mkdirSync(path.dirname(out), { recursive: true });
const r = spawnSync(cfg.ffmpeg, ['-y', '-hide_banner', '-loglevel', 'error', '-i', path.join(tmpDir, webm),
  '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-r', '30', '-an', out], { stdio: 'inherit' });
if (r.status !== 0) die('ffmpeg chuyển webm → mp4 thất bại.');
fs.writeFileSync(out.replace(/\.mp4$/i, '.actions.json'), JSON.stringify(actions, null, 2));
fs.rmSync(tmpDir, { recursive: true, force: true });
console.log(`OK ${out} — ${actions.length} thao tác`);
