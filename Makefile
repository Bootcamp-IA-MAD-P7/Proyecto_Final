# Single entry point for every project command (CONTRIBUTING §10). Run `make help` to list them.
#
# Every service lives in its own folder with a Makefile that defines, for local work without Docker:
#   install  install dependencies
#   dev      run the service locally
#   test     run its tests
#   lint     run its linters and format checks
# This Makefile finds those folders automatically and adds <service>-<target> commands for each one.

SHELL := bash
.DEFAULT_GOAL := help

SERVICES := $(patsubst %/Makefile,%,$(wildcard */Makefile))
# Ports of the root .env (the same ones Compose publishes), for make e2e. Only these two are read,
# and the shell wins: `FRONTEND_PORT=8080 make e2e`.
BACKEND_PORT ?= $(shell sed -n 's/^BACKEND_PORT=//p' .env 2>/dev/null)
FRONTEND_PORT ?= $(shell sed -n 's/^FRONTEND_PORT=//p' .env 2>/dev/null)
export BACKEND_PORT FRONTEND_PORT

COMPOSE := docker compose
COMPOSE_PROD := docker compose -f compose.yaml -f compose.production.yaml
# Public demo (ADR-0007): its own variables and project name, so it never touches the data of
# `make up-prod`, not even on the same computer.
COMPOSE_DEMO := COMPOSE_PROJECT_NAME=coteach-demo docker compose --env-file .env.demo -f compose.yaml -f compose.production.yaml -f compose.demo.yaml
# Server without the web (ADR-0007): same .env, project name and data as `make up-prod`.
COMPOSE_SERVER := $(COMPOSE_PROD) -f compose.server.yaml
# Asked inside the container, so it works whatever address and port publish the API.
API_READY := $(COMPOSE) exec -T backend python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/ready')" < /dev/null > /dev/null 2>&1
# `make models`, `models-check` and `measure-stages` use the development worker unless PROD=1, which
# uses the worker image of `make up-prod`; that image has neither backend/.env nor scripts/ (#163).
PROD ?=
ifeq ($(PROD),1)
MODELS_COMPOSE := $(COMPOSE_PROD)
MODELS_ENV_MOUNT := -v "$$(pwd -W 2>/dev/null || pwd)/backend/.env:/app/.env:ro"
MODELS_SCRIPTS_MOUNT := -v "$$(pwd -W 2>/dev/null || pwd)/backend/scripts:/app/scripts:ro"
# The production worker writes the models as uid 10001: give it the volumes first, also when
# `make up` created them (#153). volume-owner reuses the production image of backend.
MODELS_VOLUME_OWNER := $(COMPOSE_PROD) build backend && $(COMPOSE_PROD) run --rm volume-owner &&
else ifneq ($(PROD),)
$(error PROD must be empty or 1)
else
MODELS_COMPOSE := $(COMPOSE)
endif
# `make ci CI_CACHE=gha` (Servicios job) adds the layer cache of GitHub Actions to the builds of
# make ci. Passing -f turns off the automatic compose.override.yaml, so the dev images name it.
CI_CACHE ?=
ifeq ($(CI_CACHE),gha)
CI_COMPOSE := CI_CACHE_ENV=dev $(COMPOSE) -f compose.yaml -f compose.override.yaml -f compose.ci-cache.yaml
CI_COMPOSE_PROD := CI_CACHE_ENV=prod $(COMPOSE_PROD) -f compose.ci-cache.yaml
else ifneq ($(CI_CACHE),)
$(error CI_CACHE must be empty or gha)
else
CI_COMPOSE := $(COMPOSE)
CI_COMPOSE_PROD := $(COMPOSE_PROD)
endif

.PHONY: help setup env hooks install dev test lint ci ci-production-build ci-auth-secret-regression ci-version-regression ci-startup-order-regression ci-cache-regression ci-deployment-regression python-lock e2e e2e-install up-e2e up-prod-e2e models models-check measure-stages rehearse db-backup db-restore up down logs ps jobs doctor worker-up worker-down worker-logs maintenance-up maintenance-down maintenance-logs up-prod down-prod secret up-server down-server env-demo up-demo down-demo demo-reset labels github-setup github-protect claude-skills

# Commands are grouped by the `# --- Section ---` comments of this file.
help: ## List every available command
	@echo "Usage: make <command>"
	@echo
	@grep -hE '^# --- .* ---$$|^[a-z][a-z0-9-]*:.*## ' Makefile | awk -F ':.*## ' '/^# --- Per service/ {exit} /^# ---/ {gsub(/^# --- | ---$$/, ""); print "\n" $$0; next} {printf "  %-28s %s\n", $$1, $$2}'
	@echo
	@if [ -n "$(SERVICES)" ]; then \
		echo "Per service ($(SERVICES)):"; \
		echo "  <service>-install  Install the service dependencies locally"; \
		echo "  <service>-dev      Run the service locally, without Docker"; \
		echo "  <service>-test     Run the service tests"; \
		echo "  <service>-lint     Run the service linters"; \
		echo "  <service>-up       Run only this service with Docker"; \
		echo "  <service>-down     Stop this service in Docker"; \
		echo "  <service>-logs     Follow this service logs in Docker"; \
	else \
		echo "No services yet: the walking skeleton adds them (WORKFLOW §5)."; \
	fi

# --- Setup ---

setup: hooks env install ## Prepare a fresh clone: git hooks, .env files and dependencies

hooks: ## Enable the repository git hooks (commit message check)
	@git config core.hooksPath .githooks
	@echo "Git hooks enabled (.githooks)."

env: ## Create every missing .env from its .env.example
	@find . -name .env.example -not -path './.git/*' -not -path '*/node_modules/*' | while read -r example; do \
		target="$${example%.example}"; \
		if [ ! -f "$$target" ]; then cp "$$example" "$$target"; echo "Created $$target"; fi; \
	done

install: $(addsuffix -install,$(SERVICES)) ## Install every service locally

# --- Local, without Docker ---

dev: ## Run every service locally, without Docker
	@if [ -z "$(SERVICES)" ]; then echo "No services yet."; else $(MAKE) -j$(words $(SERVICES)) $(addsuffix -dev,$(SERVICES)); fi

test: $(addsuffix -test,$(SERVICES)) ## Run every service test suite

lint: $(addsuffix -lint,$(SERVICES)) ## Run every service linter

# --- CI: the same checks as the Servicios job, in Docker ---

ci: env ci-auth-secret-regression ci-version-regression ci-startup-order-regression ci-cache-regression ci-deployment-regression ## Run every service lint and tests in its dev image, then build the production images
	@if [ -z "$(SERVICES)" ]; then echo "No services yet."; exit 0; fi; \
	for service in $(SERVICES); do \
		$(CI_COMPOSE) --progress quiet run --rm --build $$service make lint test || exit 1; \
	done; \
	$(MAKE) ci-production-build

ci-production-build: ## Build production images with an ephemeral Compose authentication secret
	@# AUTH_SECRET exists only while Compose interpolates this build; make up-prod still requires one.
	@AUTH_SECRET="$$(openssl rand -hex 32)" $(CI_COMPOSE_PROD) --progress quiet build

ci-auth-secret-regression: ## Verify the CI-only authentication secret is ephemeral and generated per build
	@bash .github/scripts/test-ci-auth-secret.sh

ci-version-regression: ## Verify the beta tags the CI computes from the commit types and the Release-As footer
	@bash .github/scripts/test-version.sh

ci-startup-order-regression: env ## Verify worker and maintenance start after backend applies the migrations (#87) and production after volume-owner (#153)
	@bash .github/scripts/test-compose-startup-order.sh

ci-cache-regression: env ## Verify the CI layer cache covers every built image and only applies with CI_CACHE=gha (#114)
	@bash .github/scripts/test-ci-cache.sh

ci-deployment-regression: env ## Verify what the demo and the server run and publish, and that they refuse the example password
	@bash .github/scripts/test-deployment-config.sh

# --- Python dependencies ---

# uv keeps the versions of the current constraints.txt unless a requirement or UPGRADE=1 changes them.
python-lock: ## Resolve every Python version into backend/constraints.txt after changing a requirements file (UPGRADE=1 updates the indirect ones)
	MSYS_NO_PATHCONV=1 docker run --rm -v "$$(pwd -W 2>/dev/null || pwd)/backend:/backend" -w /backend python:3.11-slim sh -c '\
		pip install -q --root-user-action=ignore --disable-pip-version-check uv==0.13.14 && \
		uv pip compile -q --universal --python-version 3.11 $(if $(filter 1,$(UPGRADE)),--upgrade) \
			--extra-index-url https://download.pytorch.org/whl/cpu --index-strategy unsafe-best-match \
			--no-emit-index-url --custom-compile-command "make python-lock" \
			requirements.txt requirements-dev.txt requirements-inference.txt -o constraints.txt && \
		chown "$$(stat -c %u:%g requirements.txt)" constraints.txt'

# --- End-to-end: Playwright on this machine against the running stack ---

e2e-install: ## Install the browser of the end-to-end tests (once per machine)
	$(MAKE) -C frontend e2e-install

up-e2e: ## Run everything with Docker for make e2e: a 3-minute review period and a 5-second maintenance cycle
	$(COMPOSE) -f compose.yaml -f compose.override.yaml -f compose.e2e.yaml up -d --build

up-prod-e2e: ## Run the production configuration with the short periods of make e2e, for make e2e PROD=1 (needs AUTH_SECRET)
	$(COMPOSE_PROD) -f compose.e2e.yaml up -d --build

# The web of make up-prod listens on 8080 unless FRONTEND_PORT says otherwise.
E2E_FRONTEND_PORT := $(if $(FRONTEND_PORT),$(FRONTEND_PORT),$(if $(filter 1,$(PROD)),8080,5173))

e2e: ## Run the end-to-end tests against `make up-e2e` with the models (first time: make e2e-install; PROD=1 against make up-prod-e2e)
	@curl -fsS -o /dev/null "http://localhost:$${BACKEND_PORT:-8000}/ready" || { echo "The API is not ready: run make up-e2e (or make up-prod-e2e with PROD=1) first."; exit 1; }
	@curl -fsS -o /dev/null "http://localhost:$(E2E_FRONTEND_PORT)/" || { echo "The web is not up: run make up-e2e (or make up-prod-e2e with PROD=1) first."; exit 1; }
	@# The models volume is shared, so the check runs with the development configuration also against make up-prod-e2e.
	@$(MAKE) -s models-check PROD= \
		|| { echo "The worker needs INFERENCE_PIPELINE=models and the models: run make models (docs/OPERATIONS.md, section 3)."; exit 1; }
	@mkdir -p frontend/e2e/generated
	@# The development worker has espeak-ng. make up-prod leaves its own worker image under the same name, so build the
	@# development one first, apart from the run: the run writes the audio to stdout. Go back with make up-prod, which rebuilds
	@# the production images, and never with a plain compose up of the production files.
	$(COMPOSE) build worker
	$(COMPOSE) run --rm --no-deps -T worker sh scripts/pedagogical-two-voices.sh > frontend/e2e/generated/pedagogical-two-voices.ogg
	FRONTEND_PORT=$(E2E_FRONTEND_PORT) $(MAKE) -C frontend e2e

# --- Models: download once into the private volume of the worker ---

models: env ## Download the fixed model revisions into the worker volume (needs HF_TOKEN in backend/.env; PROD=1 uses the worker of make up-prod)
	$(MODELS_VOLUME_OWNER) MSYS_NO_PATHCONV=1 $(MODELS_COMPOSE) run --rm --no-deps --build -e HF_HUB_OFFLINE=0 $(MODELS_ENV_MOUNT) worker python -m app.inference.models download

models-check: ## Check that the worker volume has the fixed model revisions (after make models; PROD=1 uses the worker of make up-prod)
	@$(MODELS_COMPOSE) run --rm --no-deps -T worker python -m app.inference.models check

measure-stages: ## Measure seconds per audio minute and peak memory of every stage, including analysis, on AUDIO=<file>; OUT=<folder outside the repo> keeps transcript and analysis (needs make models; PROD=1 uses the worker of make up-prod)
	@test -f "$(AUDIO)" || { echo "Usage: make measure-stages AUDIO=<path of an audio file> [OUT=<folder outside the repository> [REUSE=1]] [DIARIZATION_MAX_SPEAKERS=2] [ANALYSIS_REQUEST_TIMEOUT_SECONDS=3600]"; exit 1; }
	@# The production worker runs as its own user, the only one that can read its models volume:
	@# with PROD=1 it keeps that user, so on Linux OUT must be writable by it (uid 10001).
	@set -e; \
	folder=$$(cd "$$(dirname "$(AUDIO)")" && { pwd -W 2>/dev/null || pwd; }); \
	name=$$(basename "$(AUDIO)"); \
	set -- -v "$$folder:/measure:ro"; \
	if [ -n "$(DIARIZATION_MAX_SPEAKERS)" ]; then set -- "$$@" -e "DIARIZATION_MAX_SPEAKERS=$(DIARIZATION_MAX_SPEAKERS)"; fi; \
	for setting in ANALYSIS_REQUEST_TIMEOUT_SECONDS=$(ANALYSIS_REQUEST_TIMEOUT_SECONDS) ANALYSIS_MAX_TOKENS=$(ANALYSIS_MAX_TOKENS) ANALYSIS_CONTEXT_TOKENS=$(ANALYSIS_CONTEXT_TOKENS); do \
		case "$$setting" in *=) ;; *) set -- "$$@" -e "$$setting";; esac; \
	done; \
	keep=""; \
	if [ -n "$(OUT)" ]; then \
		mkdir -p "$(OUT)"; \
		case "$$(cd "$(OUT)" && pwd)/" in "$$(pwd)/"*) echo "OUT must be outside the repository: it keeps transcripts of real classes." >&2; exit 1;; esac; \
		set -- "$$@" -v "$$(cd "$(OUT)" && { pwd -W 2>/dev/null || pwd; }):/measure-out"; \
		case "$$(uname -s)$(PROD)" in MINGW*|MSYS*|CYGWIN*|*1) ;; *) set -- "$$@" --user="$$(id -u):$$(id -g)" -e HOME=/tmp;; esac; \
		keep="--out /measure-out$(if $(filter 1,$(REUSE)), --reuse)"; \
	fi; \
	MSYS_NO_PATHCONV=1 $(MODELS_COMPOSE) run --rm --no-deps -T $(MODELS_SCRIPTS_MOUNT) "$$@" worker \
		python scripts/measure-stages.py "/measure/$$name" $$keep

extract-audio: ## Extract the audio of every video (mp4, mkv, mov, webm) of IN=<folder> to Opus mono in OUT=<folder>, leaving the originals untouched
	@test -d "$(IN)" && test -n "$(OUT)" || { echo "Usage: make extract-audio IN=<folder of videos> OUT=<folder for the audio>"; exit 1; }
	@mkdir -p "$(OUT)"; \
	case "$$(cd "$(OUT)" && pwd)/" in "$$(pwd)/"*) echo "OUT must be outside the repository: the audio of real classes is never versioned." >&2; exit 1;; esac; \
	source=$$(cd "$(IN)" && { pwd -W 2>/dev/null || pwd; }); \
	target=$$(cd "$(OUT)" && { pwd -W 2>/dev/null || pwd; }); \
	user=""; \
	case "$$(uname -s)" in MINGW*|MSYS*|CYGWIN*) ;; *) user="--user=$$(id -u):$$(id -g)";; esac; \
	MSYS_NO_PATHCONV=1 $(COMPOSE) run --rm --no-deps -T $$user -v "$$source:/videos:ro" -v "$$target:/audio" worker sh -c '\
		found=0; \
		for video in /videos/*.mp4 /videos/*.MP4 /videos/*.mkv /videos/*.MKV /videos/*.mov /videos/*.MOV /videos/*.webm /videos/*.WEBM; do \
			[ -f "$$video" ] || continue; found=1; \
			name=$$(basename "$${video%.*}"); \
			if [ -e "/audio/$$name.ogg" ]; then echo "Skipped, already extracted: $$name.ogg"; continue; fi; \
			ffmpeg -nostdin -loglevel error -i "$$video" -vn -ac 1 -c:a libopus -b:a 32k -f ogg -y "/audio/.$$name.ogg.part" || { rm -f "/audio/.$$name.ogg.part"; exit 1; }; \
			mv "/audio/.$$name.ogg.part" "/audio/$$name.ogg"; \
			echo "Extracted: $$name.ogg"; \
		done; \
		[ "$$found" = 1 ] || { echo "No videos (mp4, mkv, mov, webm) in IN." >&2; exit 1; }'

# --- Batch rehearsal: send a folder of audio through the API and measure it (E6) ---

# Every batch of the same RUN (today by default) adds to one report: rehearsals/<RUN>/report.md.
REHEARSAL_DIR := rehearsals/$(or $(RUN),$(shell date -u +%Y-%m-%d))

rehearse: ## Send every audio of AUDIO_DIR=<folder> as a class and add a numbers-only report to rehearsals/<RUN>/ (RUN=today, TIMEOUT_HOURS=12)
	@set -euo pipefail; \
	test -d "$(AUDIO_DIR)" || { echo "Usage: make rehearse AUDIO_DIR=<folder> [RUN=<name>] [TIMEOUT_HOURS=12]" >&2; exit 2; }; \
	$(API_READY) || { echo "The API is not ready: run make up-prod, make up-server or make up first." >&2; exit 1; }; \
	sql() { $(COMPOSE) exec -T db sh -c "exec psql -U \"\$$POSTGRES_USER\" -d \"\$$POSTGRES_DB\" -tAc \"$$1\""; }; \
	active="$$(sql "SELECT count(*) FROM jobs WHERE state IN ('queued', 'retry_wait', 'normalizing', 'transcribing', 'diarizing', 'analyzing')")"; \
	if [ "$$active" != "0" ]; then echo "$$active job(s) are still queued or in progress: wait until they finish, because the rehearsal restarts the worker." >&2; exit 1; fi; \
	mkdir -p "$(REHEARSAL_DIR)/.work"; \
	audio="$$(cd "$(AUDIO_DIR)" && { pwd -W 2>/dev/null || pwd; })"; \
	target="$$(cd "$(REHEARSAL_DIR)" && { pwd -W 2>/dev/null || pwd; })"; \
	user=""; \
	case "$$(uname -s)" in MINGW*|MSYS*|CYGWIN*) ;; *) user="--user=$$(id -u):$$(id -g)";; esac; \
	in_worker() { MSYS_NO_PATHCONV=1 $(COMPOSE) run --rm --no-deps -T $$user -v "$$target:/rehearse/out" "$$@"; }; \
	in_worker worker python scripts/rehearse.py prepare --work /rehearse/out/.work; \
	sql "SELECT pg_database_size(current_database())" > "$(REHEARSAL_DIR)/.work/db-before" || true; \
	echo "Restarting the worker, so that its memory peak is the one of this batch."; \
	$(COMPOSE) restart worker; \
	since="$$(docker inspect -f '{{.State.StartedAt}}' "$$($(COMPOSE) ps -q worker)")"; \
	status=0; \
	AUTH_SECRET="$$($(COMPOSE) exec -T backend printenv AUTH_SECRET < /dev/null | tr -d '\r')"; export AUTH_SECRET; \
	in_worker -e AUTH_SECRET -v "$$audio:/rehearse/audio:ro" worker python scripts/rehearse.py submit \
		--audio-dir /rehearse/audio --work /rehearse/out/.work --timeout-hours "$(or $(TIMEOUT_HOURS),12)" || status=$$?; \
	if [ ! -f "$(REHEARSAL_DIR)/.work/batch.json" ]; then exit "$$(( status == 0 ? 1 : status ))"; fi; \
	sql "SELECT pg_database_size(current_database())" > "$(REHEARSAL_DIR)/.work/db-after" || true; \
	$(COMPOSE) logs --no-log-prefix --since "$$since" worker > "$(REHEARSAL_DIR)/.work/worker.log" 2> /dev/null || true; \
	for service in worker backend maintenance db frontend; do \
		id="$$($(COMPOSE) ps -q "$$service")"; \
		if [ -n "$$id" ]; then \
			docker exec "$$id" sh -c 'cat /sys/fs/cgroup/memory.peak 2>/dev/null || cat /sys/fs/cgroup/memory/memory.max_usage_in_bytes 2>/dev/null' \
				> "$(REHEARSAL_DIR)/.work/memory-$$service" 2> /dev/null || true; \
		fi; \
	done; \
	in_worker worker python scripts/rehearse.py report --work /rehearse/out/.work --out /rehearse/out; \
	rmdir "$(REHEARSAL_DIR)/.work"; \
	echo "Report: $(REHEARSAL_DIR)/report.md"; \
	if [ "$$status" -ne 0 ]; then echo "The batch did not complete: the report keeps the last state of each class." >&2; fi; \
	exit "$$status"

# --- Database backup ---

db-backup: ## Create an atomic custom-format PostgreSQL backup in backups/ (without audio)
	@set -eu; \
	backup_dir="backups"; \
	mkdir -p "$$backup_dir"; \
	timestamp="$$(date -u +%Y%m%dT%H%M%SZ)"; \
	backup="$$backup_dir/coteach-$$timestamp.dump"; \
	index=1; \
	while [ -e "$$backup" ] || [ -e "$$backup.tmp" ]; do \
		backup="$$backup_dir/coteach-$$timestamp-$$index.dump"; \
		index=$$((index + 1)); \
	done; \
	temporary="$$backup.tmp"; \
	trap 'rm -f "$$temporary"' EXIT HUP INT TERM; \
	$(COMPOSE) exec -T db sh -c 'exec pg_dump --format=custom --no-owner --no-privileges --username="$$POSTGRES_USER" --dbname="$$POSTGRES_DB"' > "$$temporary"; \
	test -s "$$temporary"; \
	mv "$$temporary" "$$backup"; \
	trap - EXIT HUP INT TERM; \
	printf 'Database backup written to %s\n' "$$backup"

db-restore: ## Restore FILE=<custom PostgreSQL backup> after explicit confirmation (without audio)
	@set -euo pipefail; \
	file="$(FILE)"; \
	if [ -z "$$file" ]; then echo "Usage: make db-restore FILE=<custom PostgreSQL backup>" >&2; exit 2; fi; \
	if [ ! -f "$$file" ] || [ ! -r "$$file" ]; then echo "Backup file is missing or not readable." >&2; exit 2; fi; \
	service_count="$$( $(COMPOSE) ps -aq backend worker maintenance | wc -l | tr -d ' ' )"; \
	if [ "$$service_count" -ne 3 ]; then echo "Expected existing backend, worker and maintenance containers." >&2; exit 1; fi; \
	if ! $(COMPOSE) exec -T db pg_restore --list < "$$file" > /dev/null; then echo "Backup file could not be validated by PostgreSQL." >&2; exit 2; fi; \
	printf 'Restoring the database replaces its current contents. Type RESTORE to continue: '; \
	read -r confirmation; \
	if [ "$$confirmation" != "RESTORE" ]; then echo "Restore cancelled."; exit 0; fi; \
	services_touched=0; \
	restart_services() { \
		status=0; \
		$(COMPOSE) start backend || status=1; \
		if [ "$$status" -eq 0 ]; then \
			ready=0; \
			for attempt in $$(seq 1 40); do \
				if $(API_READY); then ready=1; break; fi; \
				sleep 1; \
			done; \
			if [ "$$ready" -ne 1 ]; then echo "Backend did not become ready after restore." >&2; status=1; fi; \
		fi; \
		if [ "$$status" -eq 0 ]; then $(COMPOSE) start worker maintenance || status=1; fi; \
		return "$$status"; \
	}; \
	cleanup() { \
		status=$$?; \
		trap - EXIT HUP INT TERM; \
		if [ "$$services_touched" -eq 1 ] && ! restart_services; then \
			echo "Restore failed and services could not be restarted." >&2; \
			if [ "$$status" -eq 0 ]; then status=1; fi; \
		fi; \
		exit "$$status"; \
	}; \
	trap cleanup EXIT HUP INT TERM; \
	services_touched=1; \
	$(COMPOSE) stop backend worker maintenance; \
	restore_status=0; \
	$(COMPOSE) exec -T db sh -c 'exec pg_restore --clean --if-exists --exit-on-error --single-transaction --no-owner --no-privileges --username="$$POSTGRES_USER" --dbname="$$POSTGRES_DB"' < "$$file" || restore_status=$$?; \
	if [ "$$restore_status" -ne 0 ]; then \
		echo "Database restore failed." >&2; \
		if ! restart_services; then echo "Restore failed and services could not be restarted." >&2; fi; \
		services_touched=0; \
		trap - EXIT HUP INT TERM; \
		exit "$$restore_status"; \
	fi; \
	restart_services; \
	services_touched=0; \
	trap - EXIT HUP INT TERM; \
	printf 'Database restored from %s\n' "$$file"

# --- Docker: development ---

up: ## Run everything with Docker (compose.yaml + compose.override.yaml)
	$(COMPOSE) up -d --build

down: ## Stop everything in Docker
	$(COMPOSE) down

logs: ## Follow every service log in Docker
	$(COMPOSE) logs -f

ps: ## List the running containers
	$(COMPOSE) ps

jobs: ## Count the classes by the state of their job
	@$(COMPOSE) exec -T db sh -c 'psql -U "$$POSTGRES_USER" -d "$$POSTGRES_DB" -c "SELECT state, count(*) AS classes FROM jobs GROUP BY state ORDER BY state"'

doctor: ## Check the running service: memory, containers, API, models, disk and failed jobs (read-only)
	@bash deploy/doctor.sh

# worker and maintenance share backend/, so make help does not list them under <service>-up, -down and -logs.
worker-up: ## Run only the worker with Docker
	$(COMPOSE) up -d --build worker

worker-down: ## Stop the worker in Docker
	$(COMPOSE) stop worker

worker-logs: ## Follow the worker log in Docker
	$(COMPOSE) logs -f worker

maintenance-up: ## Run only maintenance with Docker
	$(COMPOSE) up -d --build maintenance

maintenance-down: ## Stop maintenance in Docker
	$(COMPOSE) stop maintenance

maintenance-logs: ## Follow the maintenance log in Docker
	$(COMPOSE) logs -f maintenance

# --- Docker: production configuration ---

up-prod: ## Run everything with the production configuration
	$(COMPOSE_PROD) up -d --build

down-prod: ## Stop the production configuration
	$(COMPOSE_PROD) down

# --- Docker: server without the web (ADR-0007) ---

# $(call refuse_example_password,<compose command>,<file to change>)
# It reads the value that Compose resolves, because the shell wins over the file.
define refuse_example_password
@set -euo pipefail; \
	password="$$($(1) config | sed -nE 's/^ *POSTGRES_PASSWORD: "?([^"]*)"?$$/\1/p' | head -n 1)"; \
	example="$$(sed -n 's/^POSTGRES_PASSWORD=//p' .env.example | tr -d '\r')"; \
	if [ "$$password" = "$$example" ]; then echo "POSTGRES_PASSWORD is the one of .env.example: set another one in $(2)." >&2; exit 1; fi
endef

secret: env ## Put a generated AUTH_SECRET and POSTGRES_PASSWORD in .env where they are missing or are the example, without showing them
	@set -euo pipefail; \
	chmod 600 .env; \
	value() { sed -n "s/^$$1=//p" "$$2" | tail -n 1 | tr -d '\r'; }; \
	put() { \
		if grep -q "^$$1=" .env; then sed -i "s/^$$1=.*/$$1=$$2/" .env; \
		else [ -z "$$(tail -c 1 .env)" ] || echo >> .env; printf '%s=%s\n' "$$1" "$$2" >> .env; fi; \
		echo "$$1: generated in .env"; \
	}; \
	if [ -n "$$(value AUTH_SECRET .env)" ]; then echo "AUTH_SECRET: kept"; else put AUTH_SECRET "$$(openssl rand -hex 32)"; fi; \
	password="$$(value POSTGRES_PASSWORD .env)"; \
	if [ -n "$$password" ] && [ "$$password" != "$$(value POSTGRES_PASSWORD .env.example)" ]; then echo "POSTGRES_PASSWORD: kept"; exit 0; fi; \
	project="$$($(COMPOSE) config | sed -n 's/^name: //p')"; \
	volumes="$$(docker volume ls -q --filter "name=^$${project}_db-data$$")"; \
	if [ -n "$$volumes" ]; then \
		echo "POSTGRES_PASSWORD: not changed. The database of $$project already exists with the current one and would stop opening: docs/OPERATIONS.md, section 2." >&2; exit 1; fi; \
	put POSTGRES_PASSWORD "$$(openssl rand -hex 24)"

up-server: env ## Run the API, worker, maintenance and database without the web (first time: make secret)
	$(call refuse_example_password,$(COMPOSE_SERVER),.env (make secret))
	@# --remove-orphans also stops the web that make up-prod left running.
	$(COMPOSE_SERVER) up -d --build --remove-orphans

down-server: ## Stop the server configuration, keeping its data
	$(COMPOSE_SERVER) down

# --- Docker: public demo (docs/OPERATIONS.md, section 11) ---

env-demo: ## Create .env.demo with its own secrets (DEMO_DOMAIN=<public name>, localhost by default)
	@if [ -f .env.demo ]; then \
		if [ -n "$(DEMO_DOMAIN)" ]; then sed -i 's/^DEMO_DOMAIN=.*/DEMO_DOMAIN=$(DEMO_DOMAIN)/' .env.demo; fi; \
		echo "Using the existing .env.demo for $$(sed -n 's/^DEMO_DOMAIN=//p' .env.demo)."; exit 0; fi; \
	umask 077; \
	{ echo "# Variables of make up-demo, created by make env-demo. Never version this file."; \
	  echo "# Public name of the machine; Caddy gets its certificate. For localhost it signs its own."; \
	  echo "DEMO_DOMAIN=$(or $(DEMO_DOMAIN),localhost)"; \
	  echo "POSTGRES_PASSWORD=$$(openssl rand -hex 24)"; \
	  echo "AUTH_SECRET=$$(openssl rand -hex 32)"; } > .env.demo; \
	echo "Created .env.demo"

up-demo: env env-demo ## Run the public demo: web and API on one HTTPS address, simulated processing, no models
	$(call refuse_example_password,$(COMPOSE_DEMO),.env.demo)
	$(COMPOSE_DEMO) up -d --build
	@# Compose does not see a change inside the Caddyfile.
	$(COMPOSE_DEMO) up -d --no-deps --force-recreate caddy

down-demo: ## Stop the public demo, keeping its data
	$(COMPOSE_DEMO) down

demo-reset: ## Return the public demo to FILE=<backup> and delete its uploads (only the data of make up-demo)
	@set -euo pipefail; \
	file="$(FILE)"; \
	if [ ! -f "$$file" ] || [ ! -r "$$file" ]; then echo "Usage: make demo-reset FILE=<custom PostgreSQL backup>" >&2; exit 2; fi; \
	if [ -z "$$($(COMPOSE_DEMO) ps -q db)" ]; then echo "The demo is not running: run make up-demo first." >&2; exit 1; fi; \
	if ! $(COMPOSE_DEMO) exec -T db pg_restore --list < "$$file" > /dev/null; then echo "Backup file could not be validated by PostgreSQL." >&2; exit 2; fi; \
	trap '$(COMPOSE_DEMO) up -d --no-build' EXIT; \
	$(COMPOSE_DEMO) stop backend worker; \
	$(COMPOSE_DEMO) exec -T db sh -c 'exec pg_restore --clean --if-exists --exit-on-error --single-transaction --no-owner --no-privileges --username="$$POSTGRES_USER" --dbname="$$POSTGRES_DB"' < "$$file"; \
	$(COMPOSE_DEMO) run --rm --no-deps -T backend python -m app.storage.clear; \
	echo "Demo restored from $$file; its uploads were deleted."

# --- GitHub (gh with admin rights on the repository) ---

labels: ## Create or update the GitHub labels of docs/ISSUE_LABELS.md
	@bash .github/scripts/labels.sh

github-setup: ## Configure GitHub: dev as default branch, rebase and merge commits only, and the labels
	gh repo edit --default-branch dev --enable-rebase-merge --enable-merge-commit --enable-squash-merge=false
	@bash .github/scripts/labels.sh

github-protect: ## Protect dev and main with the rulesets of .github/rulesets/
	@bash .github/scripts/rulesets.sh

# --- AI tools ---

claude-skills: ## Copy the skills of .agents/skills/ to .claude/skills/ for Claude Code
	@mkdir -p .claude/skills
	@for skill in .agents/skills/*/; do \
		name=$$(basename "$$skill"); \
		if [ ! -L ".claude/skills/$$name" ]; then mkdir -p ".claude/skills/$$name" && cp -R "$$skill." ".claude/skills/$$name/"; fi; \
	done
	@echo "Skills copied to .claude/skills/. Run it again when they change."

# --- Per service (each <service>/Makefile defines install, dev, test and lint) ---

%-install:
	$(MAKE) -C $* install

%-dev:
	$(MAKE) -C $* dev

%-test:
	$(MAKE) -C $* test

%-lint:
	$(MAKE) -C $* lint

%-up:
	$(COMPOSE) up -d --build $*

%-down:
	$(COMPOSE) stop $*

%-logs:
	$(COMPOSE) logs -f $*
