#!/usr/bin/env bash
set -euo pipefail

# Push source code cleanly to a public GitHub repo so GitHub Actions builds
# ghcr.io/<user>/manim-compiler-studio:latest automatically for ClawCloud Run.
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

REPO_NAME="${GH_REPO_NAME:-manim-compiler-studio}"
TOKEN="${GH_TOKEN:-}"

if [[ -z "$TOKEN" ]]; then
  echo "Nhap GitHub Classic PAT co quyen 'repo' + 'workflow' (https://github.com/settings/tokens/new):"
  read -rs TOKEN
  echo ""
fi

if [[ -z "$TOKEN" ]]; then
  echo "Loi: Chua nhap GH_TOKEN." >&2
  exit 1
fi

CREATE_RESP="$(mktemp)"
ASKPASS_FILE="$(mktemp)"
chmod 700 "$ASKPASS_FILE"
trap 'rm -f "$CREATE_RESP" "$ASKPASS_FILE"' EXIT

USER_JSON="$(curl -fsS -H "Authorization: Bearer ${TOKEN}" -H "Accept: application/vnd.github+json" https://api.github.com/user)"
GH_USER="$(python3 -c 'import json,sys; print(json.loads(sys.stdin.read())["login"])' <<< "$USER_JSON")"
GH_USER_LOWER="$(python3 -c 'import sys; print(sys.stdin.read().strip().lower())' <<< "$GH_USER")"
REPO_LOWER="$(python3 -c 'import sys; print(sys.stdin.read().strip().lower())' <<< "$REPO_NAME")"

if [[ -z "$GH_USER" ]]; then
  echo "Loi: Khong xac dinh duoc tai khoan GitHub tu token." >&2
  exit 1
fi

echo "Tai khoan GitHub: ${GH_USER}"
echo "Dang tao hoac kiem tra repo cong khai: ${GH_USER}/${REPO_NAME}..."

CREATE_PAYLOAD="$(REPO_NAME="$REPO_NAME" python3 -c 'import json, os; print(json.dumps({"name": os.environ["REPO_NAME"], "private": False}))')"
HTTP_CODE="$(curl -sS -o "$CREATE_RESP" -w "%{http_code}" \
  -X POST "https://api.github.com/user/repos" \
  -H "Authorization: Bearer ${TOKEN}" \
  -H "Accept: application/vnd.github+json" \
  -H "Content-Type: application/json" \
  -d "$CREATE_PAYLOAD")"

if [[ "$HTTP_CODE" != "201" ]]; then
  # Check if repo already exists cleanly (HTTP 422 from POST /user/repos when name exists)
  EXISTS_CODE="$(curl -sS -o /dev/null -w "%{http_code}" -H "Authorization: Bearer ${TOKEN}" "https://api.github.com/repos/${GH_USER}/${REPO_NAME}")"
  if [[ "$EXISTS_CODE" != "200" ]]; then
    echo "Loi tao repo GitHub (HTTP ${HTTP_CODE}):" >&2
    cat "$CREATE_RESP" >&2
    exit 1
  fi
fi

cat > "$ASKPASS_FILE" <<'EOF'
#!/usr/bin/env bash
case "$1" in
  *Username*) printf '%s\n' "$GH_PUSH_USER" ;;
  *Password*) printf '%s\n' "$GH_PUSH_TOKEN" ;;
  *) printf '\n' ;;
esac
EOF

echo "Dang day code len GitHub (nhanh main)..."
GH_PUSH_USER="$GH_USER" GH_PUSH_TOKEN="$TOKEN" GIT_ASKPASS="$ASKPASS_FILE" GIT_TERMINAL_PROMPT=0 \
  git push "https://github.com/${GH_USER}/${REPO_NAME}.git" HEAD:main --force

echo ""
echo "Hoan tat day code len GitHub! Cho khoang 2-4 phut de Actions build xong:"
echo "  1. Theo doi build: https://github.com/${GH_USER}/${REPO_NAME}/actions"
echo "  2. Neu package o che do Private, chuyen sang Public tai:"
echo "     https://github.com/users/${GH_USER}/packages/container/${REPO_LOWER}/settings"
echo "  3. Tao App tren ClawCloud Run (https://run.claw.cloud -> App Launchpad):"
echo "     - Image Name:     ghcr.io/${GH_USER_LOWER}/${REPO_LOWER}:latest"
echo "     - Container Port: 8765"
echo "     - Memory / CPU:   2048 MB (2 GB) / 1 CPU"
echo "     - Internet Access: Bat Public Access"
echo "     - Mo URL + /vi/playground"
