# Builds dist\folder11-<version>.mcpb: a one-click Claude Desktop extension (Windows).
# Users double-click the .mcpb file (or drag it into Claude Desktop > Settings > Extensions). No Python needed.
# Usage (from the repo root):  .\scripts\build-mcpb.ps1   (needs Node.js for the official mcpb packer)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root
if (-not (Test-Path dist\f11\f11.exe) -or $args -contains '-Rebuild') { & "$PSScriptRoot\build-exe.ps1" }
$stage = Join-Path $root 'build\mcpb'
if (Test-Path $stage) { Remove-Item $stage -Recurse -Force }
New-Item -ItemType Directory -Force "$stage\server" | Out-Null
& .venv\Scripts\python.exe scripts\mcpb_manifest.py win32 "$stage\manifest.json"
& .venv\Scripts\python.exe scripts\make_mcpb_icon.py "$stage\icon.png"
Copy-Item dist\f11\* "$stage\server" -Recurse
$version = (Get-Content mcpb\manifest.json -Raw | ConvertFrom-Json).version
$pkg = (& dist\f11\f11.exe --version).Split(' ')[-1]
if ($pkg -ne $version) { throw "manifest.json version $version differs from f11 $pkg - update mcpb\manifest.json" }
npx -y @anthropic-ai/mcpb@2 validate "$stage\manifest.json"
if ($LASTEXITCODE -ne 0) { throw "manifest is not valid" }
npx -y @anthropic-ai/mcpb@2 pack $stage "dist\folder11-$version.mcpb"
if ($LASTEXITCODE -ne 0) { throw "mcpb pack failed" }
Write-Host "Built dist\folder11-$version.mcpb - double-click it to install in Claude Desktop."
