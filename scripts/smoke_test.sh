#!/usr/bin/env bash
# Smoke test for the running Docker Compose stack.
# Checks the backend health endpoint, the frontend page, and one normal and
# one attack prediction sent through the frontend's nginx /api proxy.
# Usage: scripts/smoke_test.sh   (override BACKEND_URL / FRONTEND_URL if needed)
set -euo pipefail

BACKEND_URL="${BACKEND_URL:-http://localhost:5000}"
FRONTEND_URL="${FRONTEND_URL:-http://localhost:4200}"
# python3 on Linux/macOS; on Windows (Git Bash) it is usually just "python".
if [ -z "${PYTHON:-}" ]; then
  if python3 -c "" >/dev/null 2>&1; then PYTHON=python3; else PYTHON=python; fi
fi

echo "1. Backend health: $BACKEND_URL/health"
curl -fsS "$BACKEND_URL/health" | "$PYTHON" -c '
import json, sys
d = json.load(sys.stdin)
assert d["status"] == "ok" and d["features"] == 34, d
assert d["family_model"] and d["automated_action"] == "none", d
print("   ok:", d["model"], "+", d["family_model"])'

echo "2. Frontend page: $FRONTEND_URL/"
curl -fsS "$FRONTEND_URL/" | grep -q "<app-root" && echo "   ok: Angular index.html served"

check_prediction() {  # $1 payload file, $2 expected label, $3 expected family
  curl -fsS -H "Content-Type: application/json" --data @"$1" \
       "$FRONTEND_URL/api/predict" | "$PYTHON" -c '
import json, sys
label, family = sys.argv[1], sys.argv[2]
d = json.load(sys.stdin)
assert d["prediction"] == label, d["prediction"]
assert d["family"]["prediction"] == family, d["family"]
assert d["advisory"]["automated_action"] == "none", d["advisory"]
p = d["probabilities"][1]
print(f"   ok: {label}, family {family}, P(attack) = {p:.4f}")' "$2" "$3"
}

echo "3. Normal record through the /api proxy"
check_prediction backend/test_payload_normal.json normal normal
echo "4. Attack record (neptune) through the /api proxy"
check_prediction backend/test_payload.json attack DoS

echo "Smoke test passed."
