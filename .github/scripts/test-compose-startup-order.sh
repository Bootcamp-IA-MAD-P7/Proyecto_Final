#!/usr/bin/env bash
# Regression of #87: worker and maintenance start only after backend has applied the migrations.
# Regression of #153: in production, backend, worker and maintenance start only after volume-owner
# has given the shared volumes to the production user.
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
# Compose keeps these image commands: the resolved backend service builds that stage and has no
# `command` or `entrypoint` of its own.
stage_cmd() {
  # Docker uses the last CMD of the stage.
  awk -v stage="$1" '/^FROM / { inside = ($NF == stage) } inside && /^CMD / { cmd = $0 } END { print cmd }' backend/Dockerfile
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
  local name=$1 target=$2
  shift 2
  local config
  config=$(AUTH_SECRET=startup-order-regression docker compose "$@" config --format json) \
    || { fail "$name: docker compose config failed"; return; }
  python3 -c '
import json
import sys

name, target = sys.argv[1], sys.argv[2]
config = json.load(sys.stdin)
services = config["services"]
backend = services["backend"]
errors = []
if backend.get("build", {}).get("target") != target:
    errors.append(f"backend must build the {target} stage, whose CMD is checked above")
for key in ("command", "entrypoint"):
    if backend.get(key):
        errors.append(f"backend must keep the image {key}, which applies the migrations first")
test = services["backend"].get("healthcheck", {}).get("test", [])
if "/ready" not in " ".join(test):
    errors.append("backend healthcheck must query /ready")
for service in ("worker", "maintenance"):
    condition = services[service].get("depends_on", {}).get("backend", {}).get("condition")
    if condition != "service_healthy":
        errors.append(f"{service} must depend on backend with condition service_healthy")
if name == "production":
    owner = services.get("volume-owner")
    if owner is None:
        errors.append("volume-owner must give the shared volumes to the production user (#153)")
    else:
        if owner.get("network_mode") != "none":
            errors.append("volume-owner must run without network (network_mode: none)")
        if owner.get("user") != "0":
            errors.append("volume-owner must run as root to change the owner (user: \"0\")")
        mounted = {volume.get("source") for volume in owner.get("volumes", [])}
        for volume in ("audio-data", "models-data"):
            if volume not in mounted:
                errors.append(f"volume-owner must mount {volume}")
        # Compose names the backend image <project>-backend; reusing it adds no build or pull.
        backend_image = config["name"] + "-backend"
        if "build" in owner or owner.get("image") != backend_image:
            errors.append("volume-owner must reuse the backend image without a build of its own")
    for service in ("backend", "worker", "maintenance"):
        condition = services[service].get("depends_on", {}).get("volume-owner", {}).get("condition")
        if condition != "service_completed_successfully":
            errors.append(f"{service} must depend on volume-owner with condition service_completed_successfully")
for error in errors:
    print(f"{name}: {error}", file=sys.stderr)
sys.exit(1 if errors else 0)
' "$name" "$target" <<< "$config" || failed=1
}

check_environment development dev -f compose.yaml -f compose.override.yaml
check_environment production prod -f compose.yaml -f compose.production.yaml

exit "$failed"
