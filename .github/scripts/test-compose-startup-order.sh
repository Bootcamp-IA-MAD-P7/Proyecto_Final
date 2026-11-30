#!/usr/bin/env bash
# Regression of #87: worker and maintenance start only after backend has applied the migrations.
# Usage: test-compose-startup-order.sh [repository root]   (default: this repository)
set -euo pipefail

repo_root=${1:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)}
cd "$repo_root"
failed=0

fail() {
  echo "$1" >&2
  failed=1
}

# backend answers /ready only after `migrate`: in development `make dev` and in production the CMD.
# Compose keeps these image commands: the resolved backend service must have no `command`.
stage_cmd() {
  awk -v stage="$1" '/^FROM / { inside = ($NF == stage) } inside && /^CMD / { print }' backend/Dockerfile
}
grep -qE '^dev:.*\bmigrate\b' backend/Makefile \
  || fail "backend/Makefile: dev must apply the migrations (dev: migrate) before serving"
grep -qF 'CMD ["make", "dev"]' <<< "$(stage_cmd dev)" \
  || fail "backend/Dockerfile: the dev CMD must run make dev"
grep -qE 'app\.db\.migrate &&.*uvicorn' <<< "$(stage_cmd prod)" \
  || fail "backend/Dockerfile: the prod CMD must run app.db.migrate before uvicorn"

# The resolved configuration of each environment, as make up and make up-prod see it.
# AUTH_SECRET only satisfies the interpolation of compose.production.yaml; nothing is started.
check_environment() {
  local name=$1
  shift
  local config
  config=$(AUTH_SECRET=startup-order-regression docker compose "$@" config --format json) \
    || { fail "$name: docker compose config failed"; return; }
  python3 -c '
import json
import sys

name = sys.argv[1]
services = json.load(sys.stdin)["services"]
errors = []
if services["backend"].get("command"):
    errors.append("backend must keep the image command, which applies the migrations first")
test = services["backend"].get("healthcheck", {}).get("test", [])
if "/ready" not in " ".join(test):
    errors.append("backend healthcheck must query /ready")
for service in ("worker", "maintenance"):
    condition = services[service].get("depends_on", {}).get("backend", {}).get("condition")
    if condition != "service_healthy":
        errors.append(f"{service} must depend on backend with condition service_healthy")
for error in errors:
    print(f"{name}: {error}", file=sys.stderr)
sys.exit(1 if errors else 0)
' "$name" <<< "$config" || failed=1
}

check_environment development -f compose.yaml -f compose.override.yaml
check_environment production -f compose.yaml -f compose.production.yaml

exit "$failed"
