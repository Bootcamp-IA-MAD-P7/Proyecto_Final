#!/usr/bin/env bash
# Read-only check of the running service, for `make doctor`. It prints states, sizes and counts,
# never secrets, names or texts. It ends with an error if something stops the service from working.
# Usage: doctor.sh   (from the root of the clone, with the service up)
set -uo pipefail
# Numbers with a point in every language, and container paths untouched by Git Bash.
export LC_ALL=C MSYS_NO_PATHCONV=1

failed=0
ok() { printf '  ok     %s\n' "$1"; }
note() { printf '  note   %s\n' "$1"; }
bad() { printf '  ERROR  %s\n' "$1"; failed=1; }
compose() { docker compose "$@" 2> /dev/null; }
in_backend() { compose exec -T backend "$@" < /dev/null; }
# Value of a setting as the service reads it.
setting() {
  compose exec -T "$1" python -c "from app.settings import Settings; print(Settings.from_env().$2)" < /dev/null | tr -d '\r'
}

echo "Machine"
if ! memory=$(docker info --format '{{.MemTotal}}' 2> /dev/null) || [ -z "$memory" ]; then
  bad "Docker does not answer: is it running, and may this user use it?"
  exit 1
fi
gib=$(awk -v bytes="$memory" 'BEGIN { printf "%.1f", bytes / 1073741824 }')
# 8 GB of memory show up as about 7.6 GiB.
if awk -v value="$gib" 'BEGIN { exit !(value < 7.5) }'; then
  note "Docker has $gib GiB of memory: the models need 8 GB"
else
  ok "Docker has $gib GiB of memory"
fi

echo "Services"
for service in db backend worker maintenance; do
  id=$(compose ps -aq "$service" | head -n 1)
  if [ -z "$id" ]; then bad "$service has no container"; continue; fi
  read -r state health restarts killed < <(docker inspect -f \
    '{{.State.Status}} {{if .State.Health}}{{.State.Health.Status}}{{else}}-{{end}} {{.RestartCount}} {{.State.OOMKilled}}' "$id")
  detail="$service is $state"
  [ "$health" = "-" ] || detail="$detail and $health"
  if [ "$state" != running ] || [ "$health" = unhealthy ]; then bad "$detail"; else ok "$detail"; fi
  [ "$restarts" = 0 ] || note "$service has restarted $restarts time(s) by itself: look at its log"
  [ "$killed" = false ] || bad "$service ran out of memory"
done

echo "API"
if in_backend python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/ready')" 2> /dev/null; then
  ok "ready, with the database"
else
  bad "not ready: look at make logs"
fi
address=$(compose port backend 8000)
case "$address" in
  "") note "its port is not published" ;;
  127.0.0.1:*) ok "published on $address: only this machine reaches it" ;;
  *) note "published on $address: check that only the platform reaches it" ;;
esac
case "$(setting backend auth_dev_issuer)" in
  True) note "the test token issuer is on: never with real classes" ;;
  False) ok "the test token issuer is off" ;;
  *) bad "the test token issuer cannot be checked: backend does not answer" ;;
esac

echo "Processing"
if free=$(compose exec -T db df -Pk /var/lib/postgresql/data < /dev/null | awk 'NR == 2 { printf "%d", $4 / 1048576 }') \
  && [ -n "$free" ]; then
  if [ "$free" -lt 5 ]; then bad "only $free GiB free on the disk of Docker"; else ok "$free GiB free on the disk of Docker"; fi
else
  bad "the free disk cannot be read: db does not answer"
fi
case "$(setting worker inference_pipeline)" in
  models)
    if compose exec -T worker python -m app.inference.models check < /dev/null > /dev/null; then
      ok "the worker has its models"
    else
      bad "the worker lacks its models: run make models (PROD=1 in a server)"
    fi ;;
  fake) note "INFERENCE_PIPELINE=fake: the results are synthetic" ;;
  *) bad "the worker does not answer" ;;
esac
jobs=$(compose exec -T db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -tAc "SELECT count(*) FILTER (WHERE state = '"'failed'"'), count(*) FROM jobs"' < /dev/null | tr -d '\r')
case "$jobs" in
  "") bad "the jobs cannot be read from the database" ;;
  0\|*) ok "no failed jobs (${jobs#*|} in total)" ;;
  *) note "${jobs%|*} failed job(s) of ${jobs#*|}: make jobs" ;;
esac

exit "$failed"
