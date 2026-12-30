#!/bin/sh
# Folder11: install on macOS or Linux with one line:
#   curl -LsSf https://raw.githubusercontent.com/Mulhamx4/Folder11/main/install.sh | sh
# It installs uv if needed (from astral.sh), installs the f11 tool, and connects it to Claude Code and
# Claude Desktop (`f11 setup`). Run it again to update. Remove: `f11 setup --remove`.
set -eu

SRC="${F11_SOURCE:-https://github.com/Mulhamx4/Folder11/archive/refs/heads/main.zip}"

find_uv() {
  command -v uv 2>/dev/null && return 0
  for p in "$HOME/.local/bin/uv" "$HOME/.cargo/bin/uv" /opt/homebrew/bin/uv /usr/local/bin/uv; do
    [ -x "$p" ] && { echo "$p"; return 0; }
  done
  return 1
}

UV="$(find_uv || true)"
if [ -z "$UV" ]; then
  echo "Folder11: installing uv (Python tool manager, astral.sh)..."
  curl -LsSf https://astral.sh/uv/install.sh | sh
  UV="$(find_uv)" || { echo "Folder11: uv did not install; see https://docs.astral.sh/uv/" >&2; exit 1; }
fi

echo "Folder11: installing f11..."
"$UV" tool install --force --reinstall --refresh "$SRC"

BIN="$("$UV" tool dir --bin)"
"$BIN/f11" setup
