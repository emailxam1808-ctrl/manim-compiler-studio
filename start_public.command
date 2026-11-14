#!/usr/bin/env bash
set -euo pipefail

# Double-click launcher for macOS: starts local Manim Studio + free Cloudflare Quick Tunnel
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

PYTHON_BIN="$DIR/.venv/bin/python"
if [[ ! -x "$PYTHON_BIN" ]]; then
  PYTHON_BIN="$HOME/.local/share/mamba/envs/manim/bin/python"
fi
if [[ ! -x "$PYTHON_BIN" ]]; then
  PYTHON_BIN="$(command -v python3)"
fi

OLD_PIDS="$(lsof -ti :8765 2>/dev/null || true)"
if [[ -n "$OLD_PIDS" ]]; then
  kill $OLD_PIDS || true
  sleep 1
fi

cleanup() {
  if [[ -n "${SERVER_PID:-}" ]]; then kill "$SERVER_PID" 2>/dev/null || true; fi
}
trap cleanup EXIT INT TERM

"$PYTHON_BIN" server.py &
SERVER_PID=$!

echo "Web noi bo dang chay tai: http://127.0.0.1:8765/vi/playground"
if command -v cloudflared >/dev/null 2>&1; then
  echo "Dang mo duong ham public Cloudflare Tunnel (mien phi 0 dong)..."
  exec cloudflared tunnel --no-autoupdate --url http://127.0.0.1:8765
else
  wait "$SERVER_PID"
fi
