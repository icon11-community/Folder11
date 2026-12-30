# Folder11: install on Windows with one line (PowerShell):
#   irm https://raw.githubusercontent.com/Mulhamx4/Folder11/main/install.ps1 | iex
# It installs uv if needed (from astral.sh), installs the f11 tool, and connects it to Claude Code and
# Claude Desktop (`f11 setup`). Run it again to update. Remove: `f11 setup --remove`.
$ErrorActionPreference = 'Stop'
$src = if ($env:F11_SOURCE) { $env:F11_SOURCE } else { 'https://github.com/Mulhamx4/Folder11/archive/refs/heads/main.zip' }

function Find-Uv {
  $cmd = Get-Command uv -ErrorAction SilentlyContinue
  if ($cmd) { return $cmd.Source }
  foreach ($p in @("$env:USERPROFILE\.local\bin\uv.exe", "$env:USERPROFILE\.cargo\bin\uv.exe")) {
    if (Test-Path $p) { return $p }
  }
  return $null
}

$uv = Find-Uv
if (-not $uv) {
  Write-Host 'Folder11: installing uv (Python tool manager, astral.sh)...'
  powershell -NoProfile -ExecutionPolicy ByPass -Command 'irm https://astral.sh/uv/install.ps1 | iex'
  $uv = Find-Uv
  if (-not $uv) { throw 'Folder11: uv did not install; see https://docs.astral.sh/uv/' }
}

Write-Host 'Folder11: installing f11...'
& $uv tool install --force --reinstall --refresh $src
if ($LASTEXITCODE -ne 0) { throw 'Folder11: install failed' }

$bin = (& $uv tool dir --bin).Trim()
& (Join-Path $bin 'f11.exe') setup
