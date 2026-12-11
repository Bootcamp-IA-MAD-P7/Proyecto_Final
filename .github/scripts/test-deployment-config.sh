#!/usr/bin/env bash
# The demo and the server without the web (ADR-0007): which services run, what they publish, the test
# token issuer and the refusal of the example database password. It resolves the configuration and
# replaces `docker compose up`, so nothing is started.
# Usage: test-deployment-config.sh [repository root]   (default: this repository)
set -euo pipefail

repo_root=${1:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)}
cd "$repo_root"
# The shell wins over the env files: what this machine exports must not change the result.
unset API_BIND_ADDRESS BACKEND_PORT FRONTEND_PORT POSTGRES_PASSWORD AUTH_SECRET AUTH_DEV_ISSUER DEMO_DOMAIN
export COMPOSE_PROJECT_NAME=deployment-regression

temporary_dir=$(mktemp -d)
trap 'rm -rf "$temporary_dir"' EXIT
env_file="$temporary_dir/env"
if windows_dir=$(cd "$temporary_dir" && pwd -W 2> /dev/null); then env_file="$windows_dir/env"; fi
failed=0

fail() {
  echo "$1" >&2
  failed=1
}

# AUTH_DEV_ISSUER=true is what a server must ignore.
write_env() {
  { echo "AUTH_SECRET=deployment-regression-0123456789abcdef"
    echo "AUTH_DEV_ISSUER=true"
    if [ "$1" != absent ]; then echo "POSTGRES_PASSWORD=$1"; fi; } > "$env_file"
}

base="docker compose --env-file $env_file -f compose.yaml -f compose.production.yaml"
server="$base -f compose.server.yaml"
demo="$base -f compose.demo.yaml"

# Arguments: name, compose command, services, published ports and issuer that are expected.
check_config() {
  local config
  config=$($2 config --format json) || { fail "$1: docker compose config failed"; return; }
  python3 -c '
import json
import sys

name, services, ports, issuer = sys.argv[1:]
config = json.load(sys.stdin)["services"]
found = " ".join(sorted(config))
published = " ".join(sorted(
    "{}={}:{}".format(service, port.get("host_ip", "*"), port["published"])
    for service, spec in config.items()
    for port in spec.get("ports", [])
))
errors = []
if found != services:
    errors.append(f"runs [{found}], not [{services}]")
if published != ports:
    errors.append(f"publishes [{published}], not [{ports}]")
if config["backend"]["environment"]["AUTH_DEV_ISSUER"] != issuer:
    errors.append(f"AUTH_DEV_ISSUER must be {issuer}")
for error in errors:
    print(f"{name}: {error}", file=sys.stderr)
sys.exit(1 if errors else 0)
' "$1" "$3" "$4" "$5" <<< "$config" || failed=1
}

write_env own-password
server_services="backend db maintenance volume-owner worker"
check_config "server" "$server" "$server_services" "backend=127.0.0.1:8000" false
API_BIND_ADDRESS=10.0.0.5 BACKEND_PORT=9000 \
  check_config "server with an address" "$server" "$server_services" "backend=10.0.0.5:9000" false
check_config "demo" "$demo" "backend caddy db frontend volume-owner worker" "caddy=*:443 caddy=*:80" true

# `config` goes to the real docker and `up` only leaves a mark. make receives this command by its
# path: a fake docker in PATH is not enough, because on Windows make finds docker.exe first.
started="$temporary_dir/started"
fake_docker="$temporary_dir/fake-docker.sh"
cat > "$fake_docker" <<EOF
if [[ " \$* " == *" config "* ]]; then exec docker "\$@"; fi
if [[ " \$* " == *" up "* ]]; then touch "$started"; exit 0; fi
echo "unexpected: docker \$*" >&2
exit 1
EOF

# Arguments: make target, password (or absent), started or refused.
check_start() {
  local output result=refused
  rm -f "$started"
  write_env "$2"
  output=$(make -s --no-print-directory -o env -o env-demo "$1" \
    COMPOSE_SERVER="bash $fake_docker ${server#docker }" COMPOSE_DEMO="bash $fake_docker ${demo#docker }" 2>&1) || true
  if [ -e "$started" ]; then result=started; fi
  [ "$result" = "$3" ] || fail "$1 with the password '$2' must be $3: $output"
  if [ "$3" = refused ] && [[ "$output" != *POSTGRES_PASSWORD* ]]; then
    fail "$1 with the password '$2' must name POSTGRES_PASSWORD: $output"
  fi
  if [ "$2" = "$example" ] && grep -qw -- "$example" <<< "$output"; then
    fail "$1 must not show the password: $output"
  fi
}

example=$(sed -n 's/^POSTGRES_PASSWORD=//p' .env.example | tr -d '\r')
for target in up-server up-demo; do
  check_start "$target" own-password started
  for password in "$example" "" absent; do check_start "$target" "$password" refused; done
done

exit "$failed"
