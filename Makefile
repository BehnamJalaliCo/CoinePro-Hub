# CoinePro HQ — operator commands. Everything goes through infra/compose/hq.sh,
# which picks the memory profile and loads the env files.
SHELL := /usr/bin/env bash
.SHELLFLAGS := -euo pipefail -c
.DEFAULT_GOAL := help

HQ       := infra/compose/hq.sh
ENV_FILE := infra/compose/.env
# ⟨1.20⟩ §38: the hub-ops dispatcher switches a profile as user Hub without sudo (HQ_NO_SUDO=1); the
# units those targets enable were enabled once by `make hubops-install` (each does nothing while
# its switch is off).
SUDO     := $(if $(HQ_NO_SUDO),:,sudo)

.PHONY: help env bootstrap profile up down ps logs backup restore-test check openbao-init unseal \
	install-systemd llm-provision claude-token llm-smoke test-services lock owner-enroll openapi \
	audit-reanchor verify-live bootstrap-month1 prompt-check stt-fetch stt-eval tracing-on tracing-off \
	backup-hourly restore-weekly pitr-test disk-hygiene gdrive-auth backup-password openbao-snapshot-token mcp-secret account-secret \
	hetzner-token owner-ssh-key intake-secret telegram-bot-token connection-secret growth-secret newsletter-secret \
	chatgpt-login gemini-login chatgpt-web-login gemini-web-login deepseek-web-login \
	aistudio-web-login pinterest-web-login youtube-web-login youtube-bj-login youtube-mtc-login
.PHONY: mcp-build mcp-test mcp-index catalogue-rerender publications-backfill

help: ## Show the available commands
	@grep -hE '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-16s %s\n", $$1, $$2}'

$(ENV_FILE):
	@infra/compose/gen-env.sh

env: $(ENV_FILE) ## Create infra/compose/.env with random secrets (never overwrites)

bootstrap: $(ENV_FILE) ## Once (needs sudo): anchor dir + the containers' secret files; then make up needs no sudo
	@infra/backup/anchor-dir.sh
	$(HQ) up -d openbao
	@infra/openbao/init.sh
	@infra/openbao/unseal.sh
	@infra/openbao/provision.sh

profile: ## Print the active memory profile (lean/full)
	@$(HQ) --print-profile

up: $(ENV_FILE) ## Start every service of the active profile and wait until healthy
	@infra/compose/gen-env.sh
	@echo "profile: $$($(HQ) --print-profile)"
	$(HQ) up -d openbao
	@infra/openbao/init.sh
	@infra/openbao/unseal.sh
	@infra/openbao/provision.sh
	@infra/backup/anchor-dir.sh --check
	@# Prompt 12 §14: the MCP container servers (by digest, never pulled), only while HQ_MCP=on.
	@infra/mcp/build.sh --if-on
	@# Every image of the active profiles, the one-shots (scale 0: never started by up) too.
	$(HQ) build
	$(HQ) up -d --build --remove-orphans --wait --wait-timeout 300
	@# The hourly backup's image (own profile, nothing depends on it): built and checked here.
	$(HQ) --profile backup-tools build backup-tools
	$(HQ) --profile backup-tools run --rm --no-deps backup-tools >/dev/null

down: ## Stop and remove the containers of every profile (volumes are kept)
	HQ_ALL_PROFILES=1 $(HQ) down

ps: ## Show service status
	$(HQ) ps

logs: ## Follow logs: make logs s=<service>
	$(HQ) logs -f --tail=200 $(s)

backup: ## Dump every database now (pg_dump -Fc) into /home/Hub/backups
	@infra/backup/backup.sh

restore-test: ## Restore the latest backup into a throwaway Postgres and verify it
	@infra/backup/restore-test.sh

backup-hourly: ## Run the hourly encrypted backup now (restic: local, Google Drive when connected)
	@infra/backup/hourly.sh

.PHONY: fresh-start
fresh-start: ## Prompt 16: the fresh start, only on the owner's own words (HQ_FRESH_START_CONFIRM)
	@infra/fresh-start/fresh-start.sh

restore-weekly: ## Run the weekly restore test now (newest snapshot, every check, PITR to a random moment)
	@infra/backup/restore-weekly.sh

pitr-test: ## Point-in-time recovery into a THROWAWAY Postgres: at="2026-10-18 09:41" (UTC)
	@[[ -n "$(at)" ]] || { echo 'usage: make pitr-test at="YYYY-MM-DD HH:MM[:SS] [zone]"' >&2; exit 2; }
	@infra/backup/pitr.sh "$(at)"

gdrive-auth: ## OWNER: connect the hourly backup to Google Drive: a link, then the address (step=link|code; own=1 = your own OAuth client)
	@GDRIVE_OWN_CLIENT=$(own) infra/backup/gdrive-auth.sh $(step)

backup-password: ## OWNER: show the restic password once, in your own terminal, for the paper copy
	@infra/backup/show-password.sh

openbao-snapshot-token: ## OWNER: store your OpenBao snapshot-only token (hidden input -> OpenBao)
	@infra/openbao/snapshot-token.sh

bootstrap-month1: ## Month-1 setup work (seed/bootstrap/month1.yaml) as service "bootstrap"; wakes real runs
	$(HQ) exec -T worker python -m hq_api.bootstrap month1

catalogue-rerender: ## Prompt 19.2: rebuild every finished catalogue in the one section shape from its stored answers; new deliverable + archive PDF for each company's latest (ALL=1: every one)
	$(HQ) exec -T api python -m hq_api.catalogue_rerender $(if $(ALL),--all,)

publications-backfill: ## Prompt 39 §60.1: one media.publications row per publish chain (idempotent; KEEP tables only), counts per account
	$(HQ) exec -T api python -m hq_api.publications_backfill

prompt-check: ## One REAL call with a charter's prompt (role=advisor): schema and answer checked, nothing stored
	@infra/compose/hq.sh exec -T worker python -m hq_api.agents.check_prompt "$(or $(role),advisor)" \
	  <"$${HQ_SECRETS_DIR:-/home/Hub/.secrets}/llm-router-caller-hq-ops.token"

disk-hygiene: ## The weekly clean-up now (DRY=1 lists only): orphan anonymous volumes, old test image tags, stale build cache
	@infra/maintenance/disk-hygiene.sh $(if $(DRY),--dry-run,)

tracing-on: ## Switch traces on: opt-in profile "tracing" (Tempo + otel-collector), refused over the memory budget
	@infra/compose/set-env.sh HQ_TRACING on
	$(HQ) up -d --wait tempo otel-collector prometheus

tracing-off: ## Switch traces off again (the default): Tempo and the collector go (their data stays), Prometheus stops scraping them
	@infra/compose/set-env.sh HQ_TRACING off
	HQ_ALL_PROFILES=1 $(HQ) rm -sf tempo otel-collector
	$(HQ) up -d --wait prometheus

# Prompt 22 (contract §30.4): n8n for the production lines' rule workflows (opt-in
# profile "automations"; refused over the memory budget; the editor on 127.0.0.1:5678).
.PHONY: n8n-on n8n-off n8n-import n8n-secret
n8n-on: ## Switch n8n on (profile "automations"): its database, then the service and the worker's address for it
	@infra/compose/gen-env.sh
	@infra/compose/set-env.sh HQ_AUTOMATIONS on
	$(HQ) run --rm db-provision
	$(HQ) up -d --wait n8n worker
	@echo "n8n is up on 127.0.0.1:5678 (SSH tunnel; make your owner account on the first visit). Next: make n8n-secret, make n8n-import"

n8n-off: ## Switch n8n off again (the default): a line's n8n step fails plainly
	@infra/compose/set-env.sh HQ_AUTOMATIONS off
	$(HQ) up -d --wait worker
	-$(HQ) --profile automations stop n8n

n8n-import: ## Import automations/n8n/*.json into n8n (and activate them)
	@infra/n8n/import.sh

n8n-secret: ## OWNER: copy the HMAC secret n8n and the hub share into OpenBao (kv/hq/n8n); never shown
	@infra/openbao/n8n-secret.sh

# Prompt 12 §4: the Persian voice (opt-in profile "tts"; a one-shot run by the
# coinepro-hq-tts timer). Off until the owner orders the memory (§0.8 #7).
.PHONY: tts-on tts-off tts-bench tts-bakeoff
tts-on: ## Switch the Persian voice on (profile "tts", refused over the memory budget) and start its timer
	@infra/compose/set-env.sh HQ_TTS on
	$(HQ) build tts
	$(HQ) up -d --wait api worker
	$(SUDO) systemctl enable --now coinepro-hq-tts.timer

tts-off: ## Switch the Persian voice off again (the default): briefings stay text, audio_state "off"
	@infra/compose/set-env.sh HQ_TTS off
	-$(SUDO) systemctl disable --now coinepro-hq-tts.timer
	$(HQ) up -d --wait api worker

tts-bench: ## The voice's acceptance numbers: 120 words -> Ogg, RTF < 0.5, peak RSS < 300 MB (no network)
	HQ_TTS=off $(HQ) --profile tts build tts
	docker run --rm --read-only --tmpfs /tmp:size=64m,mode=1777 --network none --cap-drop ALL \
	  --memory "$$(sed -n 's/^MEM_TTS=\([0-9]*m\).*/\1/p' infra/compose/profiles/$$($(HQ) --print-profile).env)" \
	  coinepro-hq/tts:0.1.0 python -m hq_tts.bench

tts-bakeoff: ## Prompt 13 §4.2: every shipped voice on the fixed scripts (RTF, peak RAM; Ogg in OUT=/tmp/hq-bakeoff; no network)
	HQ_TTS=off $(HQ) --profile tts build tts
	mkdir -p "$${OUT:-/tmp/hq-bakeoff}" && chmod 777 "$${OUT:-/tmp/hq-bakeoff}"
	docker run --rm --read-only --tmpfs /tmp:size=64m,mode=1777 --network none --cap-drop ALL \
	  --memory "$$(sed -n 's/^MEM_TTS=\([0-9]*m\).*/\1/p' infra/compose/profiles/$$($(HQ) --print-profile).env)" \
	  -v "$${OUT:-/tmp/hq-bakeoff}:/out" coinepro-hq/tts:0.1.0 python -m hq_tts.bakeoff --out /out

# Prompt 22 part 3 (contract §31.3): the newsletter (Listmonk, opt-in profile
# "newsletter"). Off until the owner orders the memory between the opt-ins.
.PHONY: newsletter-on newsletter-off
newsletter-on: ## Switch the newsletter on (Listmonk, profile "newsletter", refused over the memory budget)
	@infra/compose/gen-env.sh
	@infra/compose/set-env.sh HQ_NEWSLETTER on
	$(HQ) up -d --wait listmonk
	@infra/newsletter/seed-admin.sh
	$(HQ) up -d --wait api worker

newsletter-off: ## Switch the newsletter off again (the default): its routes answer «not configured», nothing is read
	@infra/compose/set-env.sh HQ_NEWSLETTER off
	-$(HQ) --profile newsletter stop listmonk
	$(HQ) up -d --wait api worker

newsletter-secret: ## OWNER: the hub's Listmonk API user (USER_NAME=<name>; the token is asked for, hidden)
	@infra/openbao/newsletter-secret.sh "$(USER_NAME)"

# Prompt 13 §2.3: the media studio's render worker (opt-in profile "media"; the
# courier and the network-less renderer, run by the coinepro-hq-media timer).
# Off until the owner orders the memory between the opt-ins.
.PHONY: media-on media-off media-bench
media-on: ## Switch the render worker on (profile "media", refused over the memory budget) and start its timer
	@infra/compose/set-env.sh HQ_MEDIA on
	$(HQ) build media-courier
	$(HQ) up -d --wait api worker
	$(SUDO) systemctl enable --now coinepro-hq-media.timer

media-off: ## Switch the render worker off again (the default): renders wait, items stay in their step
	@infra/compose/set-env.sh HQ_MEDIA off
	-$(SUDO) systemctl disable --now coinepro-hq-media.timer
	$(HQ) up -d --wait api worker

MEDIA_SANDBOX_FLAGS = --network none --read-only --tmpfs /tmp:size=256m,mode=1777 --cap-drop ALL \
	--cap-add SYS_CHROOT --security-opt no-new-privileges:true \
	--security-opt seccomp=infra/browser/seccomp_profile.json --pids-limit 512 --cpus 2 --user 10001:10001
media-bench: ## The render worker's numbers, offline, in its sandbox: a 30 s reel, a Lottie still, a design page, a blocked request; and no network
	HQ_MEDIA=off $(HQ) --profile media build media-courier
	docker volume create hq-media-bench >/dev/null
	@for kind in reel lottie design sneak; do \
	  docker run --rm $(MEDIA_SANDBOX_FLAGS) -v hq-media-bench:/jobs \
	    --memory "$$(sed -n 's/^MEM_MEDIA_RENDER=\([0-9]*m\).*/\1/p' infra/compose/profiles/$$($(HQ) --print-profile).env)" \
	    coinepro-hq/media-render:0.1.0 bench $$kind || exit 1; \
	done
	docker run --rm $(MEDIA_SANDBOX_FLAGS) coinepro-hq/media-render:0.1.0 probe
	docker volume rm hq-media-bench >/dev/null

# Prompt 14 §4: the archive's OCR (opt-in profile "ocr": Tesseract with the
# pinned fas + eng traineddata, on the internal hq-ocr with the worker only).
# Off until the owner orders the memory between the opt-ins.
.PHONY: ocr-fetch ocr-on ocr-off ocr-bench ocr-test
OCR_SANDBOX_FLAGS = --network none --read-only --tmpfs /tmp:size=128m,mode=1777 --cap-drop ALL \
	--security-opt no-new-privileges:true --pids-limit 64 --cpus 2 --user 10001:10001 \
	-v coinepro-hq_ocr-models:/models:ro
ocr-fetch: ## Download the pinned OCR traineddata into the ocr-models volume (sha256-checked; set=fast|best)
	HQ_OCR=off $(HQ) --profile ocr build ocr-fetch
	HQ_OCR=off $(HQ) --profile ocr run --rm -e OCR_MODEL="$(set)" ocr-fetch

ocr-on: ## Switch the archive's OCR on (profile "ocr", refused over the memory budget); the worker gets HQ_OCR_URL
	@infra/compose/set-env.sh HQ_OCR on
	$(HQ) build ocr
	$(HQ) up -d --wait ocr worker

ocr-off: ## Switch the archive's OCR off again (the default): scanned files keep text_state "none"
	@infra/compose/set-env.sh HQ_OCR off
	HQ_ALL_PROFILES=1 $(HQ) stop ocr
	$(HQ) up -d --wait worker

ocr-bench: ## The OCR's numbers, offline, in its sandbox: the Persian sample scan and its PDF (seconds, confidence, peak memory)
	HQ_OCR=off $(HQ) --profile ocr build ocr
	@for f in scan_fa.png scan_fa.pdf; do \
	  docker run --rm $(OCR_SANDBOX_FLAGS) -v "$(abspath services/ocr/tests/samples):/s:ro" \
	    --memory "$$(sed -n 's/^MEM_OCR=\([0-9]*m\).*/\1/p' infra/compose/profiles/$$($(HQ) --print-profile).env)" \
	    coinepro-hq/ocr:0.1.0 python -m hq_ocr.bench /s/$$f || exit 1; \
	done

ocr-test: ## The OCR's tests with real Tesseract and the pinned traineddata (needs make ocr-fetch once)
	HQ_OCR=off $(HQ) --profile ocr build ocr
	docker run --rm $(OCR_SANDBOX_FLAGS) -v "$(abspath services/ocr/tests):/app/ocr/tests:ro" \
	  coinepro-hq/ocr:0.1.0 python -m unittest discover -s tests -v

stt-fetch: ## Download the pinned speech model into the stt-models volume (sha256-checked; model=small)
	HQ_STT=off $(HQ) --profile stt build stt-fetch
	HQ_STT=off $(HQ) --profile stt run --rm -e STT_MODEL="$(or $(model),small)" stt-fetch

.PHONY: stt-on stt-off stt-cold
stt-on: ## Install speech to text ON DEMAND (prompt 18): fetch the model, HQ_STT=on, the host starts stt when the worker asks
	$(MAKE) stt-fetch
	@infra/compose/set-env.sh HQ_STT on
	HQ_STT_START=1 $(HQ) build stt
	$(HQ) up -d --wait api worker
	$(SUDO) systemd-tmpfiles --create /etc/tmpfiles.d/coinepro-hq-oneshot.conf
	$(SUDO) systemctl enable --now coinepro-hq-stt.path

stt-off: ## Switch speech to text off again: the app records only; nothing is started on demand
	@infra/compose/set-env.sh HQ_STT off
	-$(SUDO) systemctl disable --now coinepro-hq-stt.path
	-HQ_STT=off $(HQ) --profile stt stop stt
	$(HQ) up -d --wait api worker

stt-cold: ## Measure stt's cold start (stopped -> answering /health), under the one-shot lock like the starter
	@infra/stt/cold-start.sh

stt-eval: ## WER of the speech model on dir=<samples> (<name>.<audio> + <name>.txt), offline; write=1 saves a report
	@[[ -d "$(dir)" ]] || { echo "usage: make stt-eval dir=<samples folder> [model=small] [write=1]" >&2; exit 2; }
	@out="$$(docker run --rm --network none --read-only --tmpfs /tmp --cap-drop ALL --user 10001:10001 \
	  --memory 2304m -e STT_MODEL="$(or $(model),small)" -v coinepro-hq_stt-models:/models:ro \
	  -v "$(abspath $(dir)):/samples:ro" coinepro-hq/stt:0.1.0 python -m hq_stt.eval /samples \
	  $(if $(write),--markdown))"; printf '%s\n' "$$out"; \
	if [[ -n "$(write)" ]]; then f="docs/ops/reports/stt-eval-$$(date -u +%Y-%m-%d).md"; \
	  printf '%s\n' "$$out" >"$$f"; echo "stt-eval: wrote $$f"; fi

audit-reanchor: ## After a DB restore: re-anchor the audit chain (typed confirmation + audit row): reason="..."
	@infra/backup/audit-reanchor.sh "$(reason)"

check: ## Quality gates: gitleaks, compose config, ports, memory budget, shellcheck, yamllint
	@scripts/quality/check.sh

verify-live: ## Live checks on the running stack: network isolation, no parameters in the Postgres log
	@scripts/quality/live.sh

openbao-init: ## One-time OpenBao init (keys -> /home/Hub/.secrets, never printed)
	@infra/openbao/init.sh

unseal: ## Unseal OpenBao with the stored key
	@infra/openbao/unseal.sh

install-systemd: ## Install/refresh the backup and unseal timers (needs sudo)
	@infra/systemd/install.sh

# ⟨1.20⟩ contract §38: the hub run from the app. The dispatcher (a timer as user Hub, every 10 s)
# runs only its own allow-list of fixed commands; it needs its own api token (hubops-token).
.PHONY: hubops-install hubops-token hubops-test
hubops-install: ## Install the hub-ops dispatcher's timer (needs sudo) and the opt-in timers it switches without sudo
	@infra/systemd/install.sh
	@# The one-shots a profile switch turns on: each does nothing while its switch is off, so the
	@# dispatcher (no sudo) only flips the switch and starts the containers.
	sudo systemctl enable --now coinepro-hq-tts.timer coinepro-hq-media.timer coinepro-hq-stt.path
	sudo systemctl enable --now coinepro-hq-hubops.timer
	systemctl list-timers 'coinepro-hq-hubops*' --no-pager

hubops-token: ## The hub-ops dispatcher's own api token (made once, never shown), then the api reads it
	@infra/openbao/provision.sh
	$(HQ) up -d --wait api

hubops-test: ## The hub-ops dispatcher's allow-list and masking, with a fake api (no docker, no network)
	@infra/hubops/test-dispatch.sh

llm-provision: ## OpenBao: KV, policies, AppRoles, service tokens (idempotent)
	@infra/openbao/provision.sh

claude-token: ## OWNER: store the token from `claude setup-token` in OpenBao (hidden input); SLOT=2 for the second account
	@infra/openbao/claude-token.sh "$(SLOT)"

mcp-secret: ## OWNER: the secret of one MCP server, KEY=<server key> [FILE=<json key file>] (-> OpenBao)
	@infra/openbao/mcp-secret.sh "$(KEY)" "$(FILE)"

mcp-build: ## Build the MCP container servers reproducibly; each must give its digest in infra/mcp/servers.yaml
	@infra/mcp/build.sh

mcp-test: ## The MCP container servers' own test on the built images, in a throwaway network (prompt 12 §14)
	@infra/mcp/selftest.sh

mcp-index: ## Refresh CodeCortex's index of the hub repository now (only while HQ_MCP=on; FULL=1 rebuilds it)
	@infra/mcp/index.sh $(if $(FULL),--full,)

account-secret: ## OWNER: the secret of one holding service account (KEY=<key>; hidden input)
	@infra/openbao/account-secret.sh "$(KEY)"

connection-secret: ## OWNER: a new LLM connection's API key (KEY=<key>; hidden input -> OpenBao)
	@infra/openbao/connection-secret.sh "$(KEY)"

# Prompt 21 part 3 (contract §29.12): a company's growth connection (Search
# Console, Analytics, Telegram bot, ...), by the owner in their own terminal.
growth-secret: ## OWNER: a growth connection's secret (COMPANY=<CODE> KIND=<kind> [FILE=<json>]; hidden input)
	@infra/openbao/growth-secret.sh "$(COMPANY)" "$(KIND)" "$(FILE)"

# Prompt 12 §9.1 (contract §21.13): the substitute players' sign-ins, by the
# owner in their own terminal only (never Claude); also from the app.
chatgpt-login: ## OWNER: sign the Codex CLI in with ChatGPT (device code; your own terminal)
	@infra/substitutes/cli-login.sh codex

gemini-login: ## Gemini CLI for individuals is discontinued by Google (contract ⟨1.7.2⟩); use make gemini-web-login
	@echo "Gemini CLI for individuals is discontinued by Google; Gemini runs through make gemini-web-login"

chatgpt-web-login: ## OWNER: sign in to ChatGPT in the hub's browser profile (noVNC on 127.0.0.1:6080, 15 min)
	@infra/substitutes/web-login.sh chatgpt-web

gemini-web-login: ## OWNER: sign in to Gemini in the hub's browser profile (noVNC on 127.0.0.1:6080, 15 min)
	@infra/substitutes/web-login.sh gemini-web

deepseek-web-login: ## OWNER: sign in to DeepSeek in the hub's browser profile (noVNC on 127.0.0.1:6080, 15 min)
	@infra/substitutes/web-login.sh deepseek-web

aistudio-web-login: ## OWNER: sign in to Google AI Studio (speech for production lines) in the hub's browser profile (noVNC on 127.0.0.1:6080, 15 min)
	@infra/substitutes/web-login.sh aistudio-web

pinterest-web-login: ## OWNER: sign in to Pinterest (pattern search, read only) in the hub's browser profile (noVNC on 127.0.0.1:6080, 15 min)
	@infra/substitutes/web-login.sh pinterest-web

youtube-web-login: ## OWNER (fallback): sign in to YouTube Studio (DotCoin.me's Shorts uploads) in the hub's browser profile (noVNC on 127.0.0.1:6080, 15 min)
	@infra/substitutes/web-login.sh youtube-web

youtube-bj-login: ## OWNER: sign in to YouTube Studio of @behnamjalali-tech (its own Google account) in the hub's browser profile youtube-bj (noVNC on 127.0.0.1:6080, 15 min)
	@infra/substitutes/web-login.sh youtube-bj

youtube-mtc-login: ## OWNER: sign in to YouTube Studio of Make The Call (@MakeTheCalls, its own Google account) in the hub's browser profile youtube-mtc (noVNC on 127.0.0.1:6080, 15 min)
	@infra/substitutes/web-login.sh youtube-mtc

hetzner-token: ## OWNER: the Hetzner project's API token for new servers (hidden input -> OpenBao)
	@infra/openbao/hetzner-token.sh

owner-ssh-key: ## OWNER: add one of your PUBLIC SSH keys for new servers' work user (-> OpenBao)
	@infra/openbao/owner-ssh-key.sh

intake-secret: ## OWNER: an intake source's HMAC secret, COMPANY=<code> SOURCE=chatwoot|product (hidden)
	@infra/openbao/intake-secret.sh "$(COMPANY)" "$(SOURCE)"

telegram-bot-token: ## OWNER: a support channel's bot token, COMPANY=<code> CHANNEL=telegram_bot|telegram_business
	@infra/openbao/telegram-bot-token.sh "$(COMPANY)" "$(CHANNEL)"

llm-smoke: ## One tiny real call (Haiku, "OK") + ledger row + NATS event
	@services/scripts/llm-smoke.sh

test-services: ## Python services: lint, types, tests (throwaway Postgres/NATS)
	@scripts/quality/services.sh

lock: ## Re-resolve the hash-pinned Python lock files
	@services/scripts/lock.sh

owner-enroll: ## OWNER: one-time passkey enrolment link (printed only in your terminal; also recovery)
	$(HQ) exec api python -m hq_api.enroll

openapi: ## Rewrite apps/api/openapi/hq-api.v1.json from the code (CI checks it matches)
	@scripts/quality/python.sh openapi
