#!/usr/bin/env bash
set -euo pipefail

# One-step free 24/7 deployment to Hugging Face Spaces (Docker SDK, 0$ / no card required)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

SPACE_NAME="${HF_SPACE_NAME:-manim-studio-1080p}"
TOKEN="${HF_TOKEN:-}"

if [[ -z "$TOKEN" ]]; then
  echo "Nhap Hugging Face Write Token (lay tai https://huggingface.co/settings/tokens):"
  read -rs TOKEN
  echo ""
fi

if [[ -z "$TOKEN" ]]; then
  echo "Loi: Chua nhap HF_TOKEN." >&2
  exit 1
fi

WHOAMI_JSON="$(curl -fsS -H "Authorization: Bearer ${TOKEN}" https://huggingface.co/api/whoami-v2)"
HF_USER="$(python3 -c 'import json,sys; print(json.loads(sys.stdin.read())["name"])' <<< "$WHOAMI_JSON")"

if [[ -z "$HF_USER" ]]; then
  echo "Loi: Khong lay duoc username Hugging Face tu token." >&2
  exit 1
fi

echo "Tai khoan Hugging Face: ${HF_USER}"
echo "Dang tao hoac kiem tra Docker Space: ${HF_USER}/${SPACE_NAME}..."

CREATE_RESP="$(mktemp)"
ASKPASS_FILE="$(mktemp)"
chmod 700 "$ASKPASS_FILE"
trap 'rm -f "$CREATE_RESP" "$ASKPASS_FILE"' EXIT

CREATE_PAYLOAD="$(SPACE_NAME="$SPACE_NAME" python3 -c 'import json, os; print(json.dumps({"name": os.environ["SPACE_NAME"], "type": "space", "sdk": "docker", "private": False}))')"
HTTP_CODE="$(curl -sS -o "$CREATE_RESP" -w "%{http_code}" \
  -X POST "https://huggingface.co/api/repos/create" \
  -H "Authorization: Bearer ${TOKEN}" \
  -H "Content-Type: application/json" \
  -d "$CREATE_PAYLOAD")"

if [[ "$HTTP_CODE" != "200" && "$HTTP_CODE" != "201" && "$HTTP_CODE" != "409" ]]; then
  echo "Loi tao Space (HTTP ${HTTP_CODE}):" >&2
  cat "$CREATE_RESP" >&2
  exit 1
fi

cat > "$ASKPASS_FILE" <<'EOF'
#!/usr/bin/env bash
case "$1" in
  *Username*) printf '%s\n' "$HF_PUSH_USER" ;;
  *Password*) printf '%s\n' "$HF_PUSH_TOKEN" ;;
  *) printf '\n' ;;
esac
EOF

echo "Dang day ma nguon len Hugging Face Spaces..."
HF_PUSH_USER="$HF_USER" HF_PUSH_TOKEN="$TOKEN" GIT_ASKPASS="$ASKPASS_FILE" GIT_TERMINAL_PROMPT=0 \
  git push "https://huggingface.co/spaces/${HF_USER}/${SPACE_NAME}.git" HEAD:main --force

echo ""
echo "Hoan tat! Hugging Face dang build Docker image (khoang 2-4 phut lan dau):"
echo "  Trang quan ly Space: https://huggingface.co/spaces/${HF_USER}/${SPACE_NAME}"
echo "  Link web truc tiep:  https://${HF_USER}-${SPACE_NAME}.hf.space/vi/playground"
