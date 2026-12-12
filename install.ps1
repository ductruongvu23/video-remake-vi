# Cài video-remake-vi trên Windows. Chạy lại an toàn: bước nào đã có thì bỏ qua.
#   powershell -ExecutionPolicy Bypass -File install.ps1 [-Light] [-SkipModels]
param(
  [switch]$Light,
  [switch]$SkipModels
)
$ErrorActionPreference = 'Stop'
$Src = $PSScriptRoot
$VHome = if ($env:VREMAKE_HOME) { $env:VREMAKE_HOME } else { Join-Path $HOME '.video-remake-vi' }
$Pkg = Join-Path $VHome 'skill\video-remake-vi'
$Venv = Join-Path $VHome 'venv'
$Py = Join-Path $Venv 'Scripts\python.exe'
$WhisperModel = if ($Light) { 'small' } else { 'large-v3-turbo' }
New-Item -ItemType Directory -Force $VHome | Out-Null

function Step($m) { Write-Host "==> $m" -ForegroundColor Cyan }

# 1. Chép gói vào nơi cố định (để xoá thư mục giải nén cũng không hỏng).
Step "Chép gói vào $Pkg"
if ((Resolve-Path $Src).Path -ne $Pkg) {
  New-Item -ItemType Directory -Force $Pkg | Out-Null
  robocopy $Src $Pkg /MIR /XD .devvenv node_modules job __pycache__ .pytest_cache /NFL /NDL /NJH /NJS /NP | Out-Null
  if ($LASTEXITCODE -ge 8) { throw "robocopy lỗi $LASTEXITCODE" }
}

# 2. uv
Step "uv"
$uv = (Get-Command uv -ErrorAction SilentlyContinue).Source
if (-not $uv) {
  $uv = Join-Path $VHome 'bin\uv.exe'
  if (-not (Test-Path $uv)) {
    $env:UV_INSTALL_DIR = Join-Path $VHome 'bin'; $env:UV_NO_MODIFY_PATH = '1'
    Invoke-RestMethod https://astral.sh/uv/install.ps1 | Invoke-Expression
  }
}

# 3. Python 3.12 + venv + thư viện
Step "Python 3.12 và thư viện"
if (-not (Test-Path $Py)) {
  & $uv python install 3.12
  & $uv venv $Venv --python 3.12
}
& $uv pip install --python $Py -r (Join-Path $Pkg 'pyproject.toml')
if ($LASTEXITCODE -ne 0) { throw "Cài thư viện Python thất bại" }

# 4. Node.js
Step "Node.js"
$node = (Get-Command node -ErrorAction SilentlyContinue).Source
if (-not $node) { throw "Thiếu Node.js >= 18. Tải tại https://nodejs.org rồi chạy lại install.ps1" }
$major = [int]((node --version).TrimStart('v').Split('.')[0])
if ($major -lt 18) { throw "Node.js quá cũ ($major). Cần >= 18." }

# 5. video-shotcraft
Step "video-shotcraft"
$sc = $null
foreach ($c in @((Join-Path $HOME '.codex\skills\video-shotcraft'), (Join-Path $HOME '.claude\skills\video-shotcraft'),
                 (Join-Path $HOME '.agents\skills\video-shotcraft'), (Join-Path $VHome 'video-shotcraft'))) {
  if (Test-Path (Join-Path $c 'SKILL.md')) { $sc = $c; break }
}
if (-not $sc) {
  $sc = Join-Path $VHome 'video-shotcraft'
  if (Get-Command git -ErrorAction SilentlyContinue) {
    git clone --depth 1 https://github.com/Vincentwei1021/video-shotcraft $sc
  } else {
    $zip = Join-Path $env:TEMP 'video-shotcraft.zip'
    Invoke-WebRequest https://codeload.github.com/Vincentwei1021/video-shotcraft/zip/refs/heads/main -OutFile $zip
    $tmp = Join-Path $env:TEMP 'video-shotcraft-x'
    if (Test-Path $tmp) { Remove-Item -Recurse -Force $tmp -Confirm:$false }
    Expand-Archive $zip $tmp
    Move-Item (Get-ChildItem $tmp | Select-Object -First 1).FullName $sc
  }
}
Write-Host "    dùng $sc"

# 6. Remotion + Playwright (node_modules dùng chung cho mọi job)
Step "Remotion và Playwright"
$rm = Join-Path $VHome 'remotion'
New-Item -ItemType Directory -Force $rm | Out-Null
Copy-Item (Join-Path $Pkg 'remotion\package.json') $rm -Force
if (Test-Path (Join-Path $Pkg 'remotion\package-lock.json')) { Copy-Item (Join-Path $Pkg 'remotion\package-lock.json') $rm -Force }
Push-Location $rm
try {
  if (-not (Test-Path 'node_modules\remotion')) { npm install --no-audit --no-fund; if ($LASTEXITCODE -ne 0) { throw "npm install lỗi" } }
  npx --yes playwright install chromium
} finally { Pop-Location }

# 7. Liên kết skill vào các agent tìm thấy
Step "Liên kết skill vào agent"
$links = @()
foreach ($agent in @('.codex', '.claude', '.agents')) {
  $base = Join-Path $HOME $agent
  if (-not (Test-Path $base)) { continue }
  $skills = Join-Path $base 'skills'
  New-Item -ItemType Directory -Force $skills | Out-Null
  $dst = Join-Path $skills 'video-remake-vi'
  if (-not (Test-Path $dst)) { New-Item -ItemType Junction -Path $dst -Target $Pkg | Out-Null }
  $links += $dst
  if ($agent -like '*claude*') {  # loại phiên con gọn (4 công cụ) cho bước dựng cảnh; nhận ở phiên Claude mở sau khi cài
    $ag = Join-Path $base 'agents'
    New-Item -ItemType Directory -Force $ag | Out-Null
    Copy-Item (Join-Path $Pkg 'agents\vremake-canh.md') $ag -Force
  }
  Write-Host "    $dst"
}

# 8. Model + config + doctor
Step "Tải model và ghi cấu hình"
$args8 = @((Join-Path $Pkg 'scripts\setup_config.py'), '--shotcraft', $sc, '--whisper-model', $WhisperModel)
foreach ($l in $links) { $args8 += @('--link', $l) }
if ($SkipModels) { $args8 += '--skip-models' }
$env:PYTHONIOENCODING = 'utf-8'
& $Py @args8
if ($LASTEXITCODE -ne 0) { throw "setup_config lỗi" }

Step "Kiểm tra (doctor)"
& $Py (Join-Path $Pkg 'doctor.py')
exit $LASTEXITCODE
