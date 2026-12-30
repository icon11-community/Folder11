# Builds dist\f11\f11.exe: a standalone f11 with all Folder11 icons bundled (no Python needed).
# Usage (from the repo root):  .\scripts\build-exe.ps1
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root
if (-not (Test-Path .venv)) { uv venv .venv -p 3.13 }
uv pip install -p .venv -e ".[all,exe]"
& .venv\Scripts\pyinstaller.exe --noconfirm --clean --onedir --console --name f11 `
    --paths tools `
    --add-data "svg;svg" --add-data "small;small" `
    --add-data "tools\f11\data;f11\data" `
    --collect-all resvg_py --collect-all pypdfium2 --collect-submodules f11 --exclude-module pymupdf --exclude-module fitz --exclude-module numpy --exclude-module onnxruntime `
    scripts\f11_entry.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed" }
& dist\f11\f11.exe --version
& dist\f11\f11.exe search pictures --limit 1
Write-Host "Built dist\f11\f11.exe - add dist\f11 to PATH, then: f11 shell install"
