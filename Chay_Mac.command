#!/usr/bin/env bash
set -euo pipefail

# 1-click launcher for macOS: bootstraps Manim + FFmpeg if needed and opens localhost automatically.
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
xattr -dr com.apple.quarantine "$DIR" >/dev/null 2>&1 || true

_is_python_ok() {
  local py="$1"
  [[ -x "$py" ]] && "$py" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 9) else 1)' >/dev/null 2>&1
}

PYTHON_BIN=""

if _is_python_ok "$DIR/.venv/bin/python"; then
  PYTHON_BIN="$DIR/.venv/bin/python"
elif _is_python_ok "$HOME/.local/share/mamba/envs/manim/bin/python"; then
  PYTHON_BIN="$HOME/.local/share/mamba/envs/manim/bin/python"
elif _is_python_ok "/opt/homebrew/bin/python3"; then
  PYTHON_BIN="/opt/homebrew/bin/python3"
elif _is_python_ok "/usr/local/bin/python3"; then
  PYTHON_BIN="/usr/local/bin/python3"
else
  # Avoid triggering macOS Xcode CLT stub popup if CLT isn't installed
  CANDIDATE_PY="$(command -v python3 2>/dev/null || true)"
  if [[ -n "$CANDIDATE_PY" ]]; then
    if [[ "$CANDIDATE_PY" != "/usr/bin/python3" ]] || xcode-select -p >/dev/null 2>&1; then
      if _is_python_ok "$CANDIDATE_PY"; then
        PYTHON_BIN="$CANDIDATE_PY"
      fi
    fi
  fi
fi

if [[ -z "$PYTHON_BIN" ]]; then
  echo "============================================================"
  echo "  [Thong bao] Chua tim thay Python >= 3.9 tren may Mac nay."
  echo "============================================================"
  if command -v brew >/dev/null 2>&1; then
    echo "Dang cai Python 3.12 qua Homebrew..."
    brew install python@3.12 cairo pango pkg-config ffmpeg
    PYTHON_BIN="/opt/homebrew/bin/python3.12"
    if [[ ! -x "$PYTHON_BIN" ]]; then
      PYTHON_BIN="/usr/local/bin/python3.12"
    fi
  else
    echo "Vui long tai Python >= 3.10 tu: https://www.python.org/downloads/macos/"
    echo "Hoac cai Homebrew roi chay lai Chay_Mac.command."
    open "https://www.python.org/downloads/macos/" >/dev/null 2>&1 || true
    read -r -p "Nhan Enter de dong..." _
    exit 1
  fi
fi

set +e
"$PYTHON_BIN" "$DIR/launch_studio.py" "$@"
EXIT_CODE=$?
set -e

if [[ "$EXIT_CODE" -ne 0 ]]; then
  echo ""
  read -r -p "Co loi xay ra (ma $EXIT_CODE). Nhan Enter de dong..." _
fi
exit "$EXIT_CODE"
