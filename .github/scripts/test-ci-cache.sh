#!/usr/bin/env bash
# Regression of #114: with `make ci CI_CACHE=gha` every image that make ci builds reads and writes
# the layer cache of GitHub Actions, with a scope per service and environment; without it, none.
# Usage: test-ci-cache.sh [repository root]   (default: this repository)
set -euo pipefail

repo_root=${1:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)}
cd "$repo_root"
failed=0

fail() {
  echo "$1" >&2
  failed=1
}

# The Compose command line make ci uses, as the Makefile resolves it. `env CMD` keeps a leading
# VAR=value assignment working when the line is run below.
ci_compose() {
  make -s --no-print-directory CI_CACHE="$1" \
    --eval 'print-ci-compose: ; @echo "$(CI_COMPOSE)|$(CI_COMPOSE_PROD)"' print-ci-compose
}

# Checks the cache of every service with `build` in the resolved configuration of one command line.
# Expected: "none", or the environment whose scope every built service must use.
check_config() {
  local name=$1 expected=$2 command=$3 config
  # AUTH_SECRET only satisfies the interpolation of compose.production.yaml; nothing is started.
  config=$(AUTH_SECRET=ci-cache-regression eval "env $command config --format json") \
    || { fail "$name: docker compose config failed"; return; }
  python3 -c '
import json
import sys

name, expected = sys.argv[1], sys.argv[2]
services = json.load(sys.stdin)["services"]
errors = []
built = {service: spec["build"] for service, spec in services.items() if "build" in spec}
if not built:
    errors.append("no service builds an image")
for service, build in sorted(built.items()):
    cache_from, cache_to = build.get("cache_from", []), build.get("cache_to", [])
    if expected == "none":
        if cache_from or cache_to:
            errors.append(f"{service} must not use a layer cache outside the CI")
        continue
    scope = f"type=gha,scope={expected}-{service}"
    if cache_from != [scope]:
        errors.append(f"{service} must read only the cache {scope}, not {cache_from}")
    if cache_to != [f"{scope},mode=max,ignore-error=true"]:
        errors.append(f"{service} must write {scope} with mode=max and ignore-error, not {cache_to}")
for error in errors:
    print(f"{name}: {error}", file=sys.stderr)
sys.exit(1 if errors else 0)
' "$name" "$expected" <<< "$config" || failed=1
}

IFS='|' read -r local_dev local_prod <<< "$(ci_compose "")"
IFS='|' read -r cache_dev cache_prod <<< "$(ci_compose gha)"

check_config "local development" none "$local_dev"
check_config "local production" none "$local_prod"
check_config "CI development" dev "$cache_dev"
check_config "CI production" prod "$cache_prod"

# The CI dev images keep the development overrides that -f would otherwise drop.
grep -q -- "-f compose.override.yaml" <<< "$cache_dev" \
  || fail "CI development: must load compose.override.yaml explicitly"

# The recipes run those command lines. The dev loop of `ci` is read from the Makefile, because
# `make -n ci` would still run its $(MAKE) line; ci-production-build has none, so -n is safe there.
ci_recipe=$(awk '/^ci:/ { inside = 1; next } inside && !/^\t/ { exit } inside' Makefile)
grep -qF '$(CI_COMPOSE) --progress quiet run --rm --build' <<< "$ci_recipe" \
  || fail "make ci: the dev images must be built with \$(CI_COMPOSE)"
grep -qE '\$\(COMPOSE(_PROD)?\)' <<< "$ci_recipe" \
  && fail "make ci: must not build with \$(COMPOSE) or \$(COMPOSE_PROD), which skip the cache"
production_build() {
  make -n -s --no-print-directory CI_CACHE="$1" ci-production-build
}
grep -qF "$cache_prod --progress quiet build" <<< "$(production_build gha)" \
  || fail "make ci-production-build CI_CACHE=gha must build with the cache"
grep -qF "$local_prod --progress quiet build" <<< "$(production_build "")" \
  || fail "make ci-production-build must build without the cache by default"

if make -s --no-print-directory CI_CACHE=other --eval 'noop: ; @:' noop >/dev/null 2>&1; then
  fail "make must reject a CI_CACHE other than empty or gha"
fi

exit "$failed"
