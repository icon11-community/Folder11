#!/usr/bin/env bash
# Builds dist/f11/f11 (standalone, icons inside) and dist/folder11-<version>-macos.mcpb on a Mac.
# Usage (from the repo root): ./scripts/build-mac.sh     needs Python 3.10+ and Node.js
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m venv .venv-mac
PY=.venv-mac/bin/python
$PY -m pip install -q -e ".[all,exe]"
.venv-mac/bin/pyinstaller --noconfirm --clean --onedir --console --name f11 --paths tools \
  --add-data "svg:svg" --add-data "small:small" --add-data "tools/f11/data:f11/data" \
  --collect-all resvg_py --collect-all pypdfium2 --collect-submodules f11 \
  --exclude-module pymupdf --exclude-module fitz --exclude-module numpy --exclude-module onnxruntime \
  scripts/f11_entry.py
dist/f11/f11 --version
dist/f11/f11 search pictures --limit 1
version=$($PY -c "import json;print(json.load(open('mcpb/manifest.json'))['version'])")
pkg=$(dist/f11/f11 --version | awk '{print $NF}')
[ "$pkg" = "$version" ] || { echo "manifest.json version $version differs from f11 $pkg"; exit 1; }
$PY -c "import shutil; shutil.rmtree('build/mcpb', ignore_errors=True)"
mkdir -p build/mcpb/server
$PY scripts/mcpb_manifest.py darwin build/mcpb/manifest.json
$PY scripts/make_mcpb_icon.py build/mcpb/icon.png
cp -R dist/f11/. build/mcpb/server/
npx -y @anthropic-ai/mcpb@2 validate build/mcpb/manifest.json
npx -y @anthropic-ai/mcpb@2 pack build/mcpb "dist/folder11-$version-macos.mcpb"
echo "Built dist/folder11-$version-macos.mcpb - double-click it to install in Claude Desktop."
