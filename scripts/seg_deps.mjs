// Phụ thuộc mã của từng cảnh, để khoá đoạn render chỉ đổi khi mã cảnh đó đổi.
//  - Lần theo import tương đối ('./x', '../x') từ file cảnh → các file nó thật sự dùng.
//  - Một file chứa NHIỀU cảnh (export const S01 …, export const S02 …): chỉ băm khối của đúng cảnh đó
//    + phần chung của file (import, hàm phụ không export). Sửa S07 không làm S01–S06 trong cùng file render lại.
//  - File "chung" (đổi thì mọi đoạn render lại) chỉ còn là những file khung dựng lần tới được từ src/index.ts
//    mà không đi qua sổ đăng ký cảnh shots/index.ts (Remake, Branding, Subtitles, transitions, types…).
import fs from 'node:fs';
import path from 'node:path';

const EXTS = ['', '.tsx', '.ts', '.jsx', '.js', '.mjs', '.json', '/index.tsx', '/index.ts'];

export function resolveImport(fromFile, spec) {
  if (!spec.startsWith('.')) return null;
  const base = path.resolve(path.dirname(fromFile), spec);
  for (const e of EXTS) {
    const p = path.normalize(base + e);
    if (fs.existsSync(p) && fs.statSync(p).isFile()) return p;
  }
  return null;
}

export function importsOf(file, text = null) {
  const src = text ?? fs.readFileSync(file, 'utf8');
  const out = [];
  for (const m of src.matchAll(/(?:import|export)\s[^'"]*?from\s+['"]([^'"]+)['"]|import\s+['"]([^'"]+)['"]|import\(\s*['"]([^'"]+)['"]\s*\)/g)) {
    const r = resolveImport(file, m[1] ?? m[2] ?? m[3]);
    if (r) out.push(r);
  }
  return out;
}

/** Bao đóng import tương đối từ `starts`; `stop(file)` = true thì không đi vào file đó. */
export function closure(starts, stop = () => false) {
  const seen = new Set();
  const st = [...starts];
  while (st.length) {
    const f = st.pop();
    if (seen.has(f) || stop(f)) continue;
    seen.add(f);
    if (/\.(tsx?|jsx?|mjs)$/.test(f)) st.push(...importsOf(f));
  }
  return [...seen].sort();
}

const DECL = /^(export\s+)?(?:default\s+)?(?:const|let|var|function|class|type|interface|enum)\s+([A-Za-z_$][\w$]*)/gm;

/** Cắt file thành các khối khai báo cấp cao nhất. Trả { shared, blocks: Map<tên export, text> }. */
export function splitModule(text) {
  const marks = [...text.matchAll(DECL)].map((m) => ({ at: m.index, exported: !!m[1], name: m[2] }));
  const blocks = new Map();
  let shared = marks.length ? text.slice(0, marks[0].at) : text;
  marks.forEach((m, i) => {
    const body = text.slice(m.at, i + 1 < marks.length ? marks[i + 1].at : text.length);
    if (m.exported) blocks.set(m.name, body);
    else shared += body;
  });
  return { shared, blocks };
}

/** Text dùng để băm cảnh `id` trong file `file`: cả file, hoặc phần chung + khối của cảnh nếu file chứa nhiều cảnh. */
export function shotSlice(file, id) {
  const text = fs.readFileSync(file, 'utf8');
  const { shared, blocks } = splitModule(text);
  const shotExports = [...blocks.keys()].filter((n) => /^S\d+\w*$/.test(n));
  if (shotExports.length < 2 || !blocks.has(id)) return text;
  // Khối export không phải cảnh (helper được export) vẫn là phần chung.
  const extra = [...blocks.entries()].filter(([n]) => !/^S\d+\w*$/.test(n)).map(([, b]) => b).join('');
  return shared + extra + blocks.get(id);
}

/** File module chứa cảnh `id`: shots/<id>.tsx, hoặc file mà shots/index.ts import tên `id` từ đó. */
export function shotModule(shotsDir, id) {
  const own = path.join(shotsDir, `${id}.tsx`);
  if (fs.existsSync(own)) return own;
  const reg = path.join(shotsDir, 'index.ts');
  if (!fs.existsSync(reg)) return null;
  const text = fs.readFileSync(reg, 'utf8');
  for (const m of text.matchAll(/import\s*\{([^}]*)\}\s*from\s*['"]([^'"]+)['"]/g)) {
    const names = m[1].split(',').map((x) => x.trim().split(/\s+as\s+/).pop());
    if (names.includes(id)) return resolveImport(reg, m[2]);
  }
  return null;
}

/** Các file khung (chung cho mọi đoạn). */
export function coreFiles(src) {
  const reg = path.resolve(src, 'shots', 'index.ts');
  const entry = path.resolve(src, 'index.ts');
  return closure([entry], (f) => f === reg);
}

/** Danh sách [file, text-để-băm] của cảnh `id` (không gồm file khung). */
export function shotDeps(src, id) {
  const shotsDir = path.resolve(src, 'shots');
  const mod = shotModule(shotsDir, id);
  if (!mod) return [];
  const core = new Set(coreFiles(src));
  const reg = path.resolve(shotsDir, 'index.ts');
  const files = closure([mod], (f) => f === reg || (core.has(f) && f !== mod));
  return files.map((f) => [f, f === mod ? shotSlice(f, id) : fs.readFileSync(f)]);
}
