#!/usr/bin/env bash
# Quick check of a running platform, local or public, through the frontend's address.
# Creates one throwaway account per run.
# Usage: scripts/smoke_test.sh [http://host[:port]]      default http://localhost:4200
set -euo pipefail

URL="${1:-http://localhost:4200}"
ASSETS="$(cd "$(dirname "$0")/.." && pwd)/frontend/public/assets"
# python3 on Linux/macOS; on Windows (Git Bash) it is usually just "python".
if python3 -c "" >/dev/null 2>&1; then PYTHON=python3; else PYTHON=python; fi

api() { curl -fsS --max-time 60 -H "Content-Type: application/json" "$@"; }
field() { "$PYTHON" -c 'import json, sys; print(json.load(sys.stdin)[sys.argv[1]])' "$1"; }

echo "1. Frontend page"
page=$(curl -fsS --max-time 30 "$URL/")
[[ "$page" == *"<app-root"* ]] || { echo "   the Angular page was not served"; exit 1; }
echo "   ok"

echo "2. PHP API, database and models"
health=$(api "$URL/api/health" | field status)
[ "$health" = ok ] || { echo "   health is $health"; exit 1; }
echo "   ok"

echo "3. Account"
token=$(api "$URL/api/auth/register" \
  -d "{\"name\":\"Smoke test\",\"email\":\"smoke-$(date +%s)-$RANDOM@example.com\",\"password\":\"$(openssl rand -hex 12)\"}" | field token)
echo "   ok"

predict() {  # $1 payload file, $2 expected label
  local label
  label=$(echo "{\"features\": $(cat "$ASSETS/$1")}" |
    api "$URL/api/predictions" -H "Authorization: Bearer $token" --data @- | field prediction)
  [ "$label" = "$2" ] || { echo "   expected $2, got $label"; exit 1; }
  echo "   ok: $label"
}
echo "4. Normal record";  predict test_payload_normal.json normal
echo "5. Attack record";  predict test_payload.json attack

echo "Smoke test passed for $URL"
