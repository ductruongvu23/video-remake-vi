#!/usr/bin/env bash
# Cài video-remake-vi trên macOS / Linux. Chạy lại an toàn.
#   bash install.sh [--light] [--skip-models]
set -euo pipefail
SRC="$(cd "$(dirname "$0")" && pwd)"
VHOME="${VREMAKE_HOME:-$HOME/.video-remake-vi}"
PKG="$VHOME/skill/video-remake-vi"
VENV="$VHOME/venv"
PY="$VENV/bin/python"
WHISPER=large-v3-turbo
SKIP=""
for a in "$@"; do
  case "$a" in
    --light) WHISPER=small ;;
    --skip-models) SKIP="--skip-models" ;;
  esac
done
step() { printf '\033[36m==> %s\033[0m\n' "$1"; }
mkdir -p "$VHOME"

step "Chép gói vào $PKG"
if [ "$SRC" != "$PKG" ]; then
  mkdir -p "$PKG"
  rsync -a --delete --exclude .devvenv --exclude node_modules --exclude job --exclude __pycache__ \
    --exclude .pytest_cache "$SRC/" "$PKG/"
fi

step "uv"
UV="$(command -v uv || true)"
if [ -z "$UV" ]; then
  UV="$VHOME/bin/uv"
  if [ ! -x "$UV" ]; then
    curl -LsSf https://astral.sh/uv/install.sh | env UV_INSTALL_DIR="$VHOME/bin" UV_NO_MODIFY_PATH=1 sh
  fi
fi

step "Python 3.12 và thư viện"
if [ ! -x "$PY" ]; then
  "$UV" python install 3.12
  "$UV" venv "$VENV" --python 3.12
fi
"$UV" pip install --python "$PY" -r "$PKG/pyproject.toml"

step "Node.js"
command -v node >/dev/null || { echo "Thiếu Node.js >= 18 (https://nodejs.org)"; exit 1; }
MAJOR="$(node --version | sed 's/^v//' | cut -d. -f1)"
[ "$MAJOR" -ge 18 ] || { echo "Node.js quá cũ ($MAJOR), cần >= 18"; exit 1; }

step "video-shotcraft"
SC=""
for c in "$HOME/.codex/skills/video-shotcraft" "$HOME/.claude/skills/video-shotcraft" \
         "$HOME/.agents/skills/video-shotcraft" "$VHOME/video-shotcraft"; do
  if [ -f "$c/SKILL.md" ]; then SC="$c"; break; fi
done
if [ -z "$SC" ]; then
  SC="$VHOME/video-shotcraft"
  if command -v git >/dev/null; then
    git clone --depth 1 https://github.com/Vincentwei1021/video-shotcraft "$SC"
  else
    TMP="$(mktemp -d)"
    curl -L https://codeload.github.com/Vincentwei1021/video-shotcraft/tar.gz/refs/heads/main | tar -xz -C "$TMP"
    mv "$TMP"/* "$SC"
  fi
fi
echo "    dùng $SC"

step "Remotion và Playwright"
RM="$VHOME/remotion"
mkdir -p "$RM"
cp "$PKG/remotion/package.json" "$RM/"
[ -f "$PKG/remotion/package-lock.json" ] && cp "$PKG/remotion/package-lock.json" "$RM/"
( cd "$RM" && { [ -d node_modules/remotion ] || npm install --no-audit --no-fund; } && npx --yes playwright install chromium )

step "Liên kết skill vào agent"
LINKS=()
for agent in .codex .claude .agents; do
  base="$HOME/$agent"
  [ -d "$base" ] || continue
  mkdir -p "$base/skills"
  dst="$base/skills/video-remake-vi"
  [ -e "$dst" ] || ln -s "$PKG" "$dst"
  LINKS+=(--link "$dst")
  if [ "$agent" = ".claude" ]; then  # loại phiên con gọn (4 công cụ) cho bước dựng cảnh
    mkdir -p "$base/agents" && cp "$PKG/agents/vremake-canh.md" "$base/agents/"
  fi
  echo "    $dst"
done

step "Tải model và ghi cấu hình"
"$PY" "$PKG/scripts/setup_config.py" --shotcraft "$SC" --whisper-model "$WHISPER" "${LINKS[@]}" $SKIP

step "Kiểm tra (doctor)"
"$PY" "$PKG/doctor.py"
