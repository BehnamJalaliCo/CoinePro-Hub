"""Settings from the environment (non-secret). Secrets come from OpenBao."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from urllib.parse import urlsplit

from hq_common import meetings_share, oversight_share, owner_zone


def _int(name: str, default: int) -> int:
    return int(os.environ.get(name, default))


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default)


def _engine_model() -> str:
    from hq_api import engine

    return engine.build_model()


@dataclass(frozen=True)
class Settings:
    db_host: str = field(default_factory=lambda: _env("DB_HOST", "postgres"))
    db_port: int = field(default_factory=lambda: _int("DB_PORT", 5432))
    db_name: str = field(default_factory=lambda: _env("DB_NAME", "hq"))
    db_user: str = field(default_factory=lambda: _env("DB_USER", "hq_api"))
    db_password: str = field(default_factory=lambda: _env("DB_PASSWORD"), repr=False)
    db_pool_size: int = field(default_factory=lambda: _int("DB_POOL_SIZE", 8))
    nats_url: str = field(default_factory=lambda: _env("NATS_URL", "nats://nats:4222"))
    nats_user: str = field(default_factory=lambda: _env("NATS_USER", "hq"))
    nats_password: str = field(default_factory=lambda: _env("NATS_PASSWORD"), repr=False)
    temporal_address: str = field(default_factory=lambda: _env("TEMPORAL_ADDRESS", "temporal:7233"))
    temporal_namespace: str = field(default_factory=lambda: _env("TEMPORAL_NAMESPACE", "default"))
    task_queue: str = field(default_factory=lambda: _env("HQ_TASK_QUEUE", "hq-core"))
    opa_url: str = field(default_factory=lambda: _env("OPA_URL", "http://opa:8181"))
    openbao_addr: str = field(default_factory=lambda: _env("OPENBAO_ADDR", "http://openbao:8200"))
    approle_file: str = field(
        default_factory=lambda: _env("OPENBAO_APPROLE_FILE", "/run/secrets/hq/approle.json")
    )
    # Public origin (https://<domain>) and WebAuthn RP id (<domain>). Empty
    # while the hub has no domain: login is then off (503 origin_not_configured).
    public_origin: str = field(default_factory=lambda: _env("HQ_PUBLIC_ORIGIN").rstrip("/"))
    rp_id: str = field(default_factory=lambda: _env("HQ_WEBAUTHN_RP_ID"))
    rp_name: str = field(default_factory=lambda: _env("HQ_WEBAUTHN_RP_NAME", "CoinePro HQ"))
    files_root: str = field(default_factory=lambda: _env("HQ_FILES_ROOT", "/data/files"))
    # Append-only anchors of the audit chain head, outside Postgres (backup set).
    audit_anchor_file: str = field(default_factory=lambda: _env("HQ_AUDIT_ANCHOR_FILE"))
    # Extra WebAuthn origins for the Android app ("android:apk-key-hash:..."), comma-separated.
    android_origins: str = field(default_factory=lambda: _env("HQ_ANDROID_ORIGINS"))
    listen_port: int = field(default_factory=lambda: _int("PORT", 8000))
    log_level: str = field(default_factory=lambda: _env("LOG_LEVEL", "info"))
    max_body_bytes: int = field(default_factory=lambda: _int("HQ_MAX_BODY_BYTES", 1024 * 1024))
    max_file_bytes: int = field(default_factory=lambda: _int("HQ_MAX_FILE_BYTES", 25 * 1024 * 1024))
    # Speech to text (prompt 6 §3): the self-hosted Whisper service, reached by the
    # worker only (empty: the stt profile is off); the light model's punctuation pass.
    stt_url: str = field(default_factory=lambda: _env("STT_URL"))
    stt_punctuation: bool = field(default_factory=lambda: _env("STT_PUNCTUATION", "on") == "on")
    stt_punctuation_model: str = field(
        default_factory=lambda: _env("STT_PUNCTUATION_MODEL", "gpt-6.2-sol")
    )
    # ⟨1.9⟩ stt runs on demand (prompt 18): the worker touches `want` in this
    # directory (a host bind mount, /run/hq/stt) and the host's
    # coinepro-hq-stt.path starts the container; empty: stt is always up (tests).
    stt_demand_dir: str = field(default_factory=lambda: _env("HQ_STT_DEMAND_DIR"))
    # How long a transcription waits for a cold stt (the start, the one-shot lock).
    stt_cold_start_s: int = field(default_factory=lambda: _int("HQ_STT_COLD_START_S", 120))
    # How long POST /transcribe waits for the worker (a 15-minute recording on CPU).
    transcribe_wait_s: int = field(default_factory=lambda: _int("HQ_TRANSCRIBE_WAIT_S", 600))
    # ⟨1.11⟩ contract §29.5: one long voice sent in chunks (≤ 90 s each) holds at
    # most this many seconds in all (20 minutes)
    stt_session_max_s: int = field(default_factory=lambda: _int("STT_SESSION_MAX_S", 1200))
    # Prompt 14 §4: OCR on the hub (Tesseract 5, the opt-in `ocr` profile), reached
    # by the worker only on the internal hq-ocr network (empty: the profile is
    # off; scans stay text_state "none"); how long an archive intake waits for an
    # image's OCR through the worker before the queue takes it.
    ocr_url: str = field(default_factory=lambda: _env("HQ_OCR_URL"))
    archive_ocr_wait_s: int = field(default_factory=lambda: _int("HQ_ARCHIVE_OCR_WAIT_S", 60))
    # The academy (prompt 08 §7): the judge of eval answers (a lighter model;
    # QC's for a case marked sensitive) and the monthly cap, a share of the
    # holding's budget (every company's monthly envelope), else a fixed default.
    academy_judge_model: str = field(
        default_factory=lambda: _env("ACADEMY_JUDGE_MODEL", "gpt-6.2-sol")
    )
    academy_qc_model: str = field(
        default_factory=lambda: _env("ACADEMY_QC_MODEL", "gpt-6.2-sol")
    )
    academy_budget_share: float = field(
        default_factory=lambda: float(_env("ACADEMY_BUDGET_SHARE", "0.05"))
    )
    academy_monthly_tokens: int = field(
        default_factory=lambda: _int("ACADEMY_MONTHLY_TOKENS", 1_000_000)
    )
    # MCP calls (prompt 07 §3): per run and per company per owner day.
    mcp_calls_per_run: int = field(default_factory=lambda: _int("HQ_MCP_CALLS_PER_RUN", 20))
    mcp_calls_per_company_day: int = field(
        default_factory=lambda: _int("HQ_MCP_CALLS_PER_COMPANY_DAY", 300)
    )
    # The agents' internet (prompt 07 §2.8): caps per run and per company per day
    # (requests = egress log rows; browser seconds = web.browse sessions).
    egress_run_requests: int = field(default_factory=lambda: _int("EGRESS_RUN_REQUESTS", 150))
    egress_run_bytes: int = field(
        default_factory=lambda: _int("EGRESS_RUN_BYTES", 64 * 1024 * 1024)
    )
    egress_run_browser_s: int = field(default_factory=lambda: _int("EGRESS_RUN_BROWSER_S", 300))
    egress_day_requests: int = field(default_factory=lambda: _int("EGRESS_DAY_REQUESTS", 5000))
    egress_day_bytes: int = field(
        default_factory=lambda: _int("EGRESS_DAY_BYTES", 2 * 1024 * 1024 * 1024)
    )
    egress_call_bytes: int = field(
        default_factory=lambda: _int("EGRESS_CALL_BYTES", 20 * 1024 * 1024)
    )
    # Sessions (contract §2): sliding 30 days, absolute 90 days.
    session_sliding_days: int = 30
    session_absolute_days: int = 90
    step_up_ttl_s: int = 120
    challenge_ttl_s: int = 300
    enrolment_ttl_s: int = 900
    # Rate limits (per minute)
    auth_rate_per_ip: int = field(default_factory=lambda: _int("HQ_AUTH_RATE_PER_IP", 30))
    rate_per_principal: int = field(default_factory=lambda: _int("HQ_RATE_PER_PRINCIPAL", 1200))
    # Background loops in the api process
    outbox_relay: bool = field(default_factory=lambda: _env("HQ_OUTBOX_RELAY", "1") == "1")
    # The agent runtime (worker, prompt 05)
    llm_router_url: str = field(
        default_factory=lambda: _env("LLM_ROUTER_URL", "http://llm-router:8000")
    )
    gateway_url: str = field(default_factory=lambda: _env("GATEWAY_URL", "http://gateway:8080"))
    api_internal_url: str = field(
        default_factory=lambda: _env("HQ_API_INTERNAL_URL", "http://api:8000")
    )
    prometheus_url: str = field(
        default_factory=lambda: _env("PROMETHEUS_URL", "http://prometheus:9090")
    )
    hub_status_dir: str = field(default_factory=lambda: _env("HQ_HUB_STATUS_DIR", "/hub-status"))
    # The Chief Overseer (prompt 08 §2): protocol runs handed to a model per
    # owner day (the rest are code, skipped or deferred), and each run's token
    # budget, never above the assignee's charter (overseer v2: 200K a run).
    # ⟨21⟩ the management review §5.1: one a day (a critical protocol always runs).
    oversight_model_runs_per_day: int = field(
        default_factory=lambda: _int("HQ_OVERSIGHT_MODEL_RUNS_PER_DAY", 1)
    )
    # ⟨21⟩ contract §29.2: every order is answered. More than this many agent
    # runs on one order without a deliverable stop the order's open runs
    # (`talk_loop`); the acknowledgement is due within ORDER_ACK_MINUTES; a step
    # within ORDER_PROGRESS_HOURS (the CEO must report), and after
    # ORDER_OWNER_HOURS the owner hears why.
    order_talk_limit: int = field(default_factory=lambda: _int("ORDER_TALK_LIMIT", 12))
    order_ack_minutes: int = field(default_factory=lambda: _int("ORDER_ACK_MINUTES", 10))
    order_progress_hours: int = field(default_factory=lambda: _int("ORDER_PROGRESS_HOURS", 2))
    order_owner_hours: int = field(default_factory=lambda: _int("ORDER_OWNER_HOURS", 6))
    # ⟨1.23⟩ contract §41.3: a session with no queued or running run for this many minutes
    # (and not waiting on the owner) wakes its holder once; as long again → `stuck`, the
    # owner told why.
    session_idle_minutes: int = field(default_factory=lambda: _int("SESSION_IDLE_MINUTES", 10))
    oversight_run_tokens: int = field(
        default_factory=lambda: _int("HQ_OVERSIGHT_RUN_TOKENS", 60_000)
    )
    # The oversight share (prompt 08 §2.3, contract §18.1 v1.4.4): the overseer
    # and QC together use at most this share of AGENT_DAILY_TOKEN_CAP (llm-router
    # enforces it; once spent, only critical protocols run, the rest are deferred).
    oversight_daily_share: float = field(
        default_factory=lambda: oversight_share.parse_share(_env("OVERSIGHT_DAILY_SHARE"))
    )
    # The meetings' share (prompt 11 §1.2, contract §20.1): all meeting
    # reservations of one UTC day together use at most this share of
    # AGENT_DAILY_TOKEN_CAP (a meeting that does not fit runs `written`; the war
    # room is outside it). llm-router enforces it on every meeting turn too.
    meetings_daily_share: float = field(
        default_factory=lambda: meetings_share.parse_share(_env("MEETINGS_DAILY_SHARE"))
    )
    # Off: the meeting room's schedules (hq-meetings, hq-knowledge-daily) exist
    # but stay paused (tests: a test drives the meeting room by hand).
    meetings_schedules: bool = field(
        default_factory=lambda: _env("HQ_MEETINGS_SCHEDULES", "on") == "on"
    )
    # Off: hq-order-tick exists but stays paused (tests: its sweep of every open order ran in the
    # test process every 2 minutes, between a test's own steps; the tests run OrderTick by hand).
    order_tick_schedule: bool = field(
        default_factory=lambda: _env("HQ_ORDER_TICK_SCHEDULE", "on") == "on"
    )
    # Prompt 12 §15 (contract §21.0): the owner zone's automatic runs together
    # stop at this share of AGENT_DAILY_TOKEN_CAP (llm-router enforces it; the
    # api defers automatic memos and proactive notes once it is spent).
    owner_zone_daily_share: float = field(
        default_factory=lambda: owner_zone.parse_share(_env("OWNER_ZONE_DAILY_SHARE"))
    )
    # Prompt 12 §9 (contract §21.7): "api" (the app's write-only secret route and
    # the terminal) or "terminal" (`make connection-secret` only).
    connection_secret_route: str = field(
        default_factory=lambda: (
            "terminal" if _env("CONNECTION_SECRET_ROUTE", "api") == "terminal" else "api"
        )
    )
    # Prompt 12 §9.1: the substitutes' CLI runner (opt-in profile "substitutes";
    # hq.sh sets on only while it is on and fits the memory budget). Off: the
    # app's CLI sign-in answers 409 not_ready (the owner's terminal still works).
    substitutes_runner: bool = field(
        default_factory=lambda: _env("SUBSTITUTES_RUNNER", "off") == "on"
    )
    # The Persian overlay of a creative: IRANYekanX (design/fonts, read-only).
    fonts_dir: str = field(default_factory=lambda: _env("HQ_FONTS_DIR", "/app/fonts"))
    # How long substitute.call waits for an answer before it says `queued` (kept
    # under the gateway's 10-s api timeout); a later answer goes back to the
    # calling agent as a work item.
    substitute_wait_s: int = field(default_factory=lambda: _int("SUBSTITUTE_WAIT_S", 6))
    # Off: the protocols' schedules exist but stay paused (tests).
    oversight_schedules: bool = field(
        default_factory=lambda: _env("HQ_OVERSIGHT_SCHEDULES", "on") == "on"
    )
    # Real-model spend of all agent runs per UTC day (input + output + cache
    # tokens); a run is refused once the day's total reaches it. 0 means nothing:
    # every run is refused (prompt 08.1; never "no cap").
    agent_daily_token_cap: int = field(
        default_factory=lambda: _int("AGENT_DAILY_TOKEN_CAP", 2_000_000)
    )
    agent_max_run_s: int = field(default_factory=lambda: _int("AGENT_MAX_RUN_S", 3000))
    # ⟨20.1⟩ contract §28.6: one catalogue run of a company spends at most this
    # many tokens on its servers' Claude Code (every server and section
    # together, a second try included); each job gets its share as its cap.
    catalogue_run_tokens: int = field(
        default_factory=lambda: _int("HQ_CATALOGUE_RUN_TOKENS", 1_500_000)
    )
    # ⟨20.1⟩ a company's own agent runs per UTC day (input + output + cache
    # tokens) when its row sets no cap of its own (core.companies.
    # daily_token_cap); 0 = only the hub's cap applies.
    company_daily_token_cap: int = field(
        default_factory=lambda: _int("AGENT_COMPANY_DAILY_TOKEN_CAP", 400_000)
    )
    # The token budget of an incident's work (site checks): the responder's run stops at it.
    incident_budget_tokens: int = field(
        default_factory=lambda: _int("AGENT_INCIDENT_BUDGET_TOKENS", 60_000)
    )
    # An agent's work request (work.request, prompt 5.1 §2.6): the new root work's
    # token budget is the requester's budget left, at most this; and a request
    # made from requested work may go this many hops deep, no further.
    agent_request_budget_tokens: int = field(
        default_factory=lambda: _int("AGENT_REQUEST_BUDGET_TOKENS", 60_000)
    )
    agent_request_chain_max: int = field(default_factory=lambda: _int("AGENT_REQUEST_CHAIN_MAX", 2))
    agent_step_timeout_s: int = field(default_factory=lambda: _int("AGENT_STEP_TIMEOUT_S", 300))
    agent_actions_per_step: int = field(default_factory=lambda: _int("AGENT_ACTIONS_PER_STEP", 8))
    agent_tool_calls_per_run: int = field(
        default_factory=lambda: _int("AGENT_TOOL_CALLS_PER_RUN", 48)
    )
    agent_dispatch_interval_s: float = field(
        default_factory=lambda: float(_env("AGENT_DISPATCH_INTERVAL_S", "3"))
    )
    # The CEOs' daily report runs (prompt 05 §6): built, off until the owner says so.
    ceo_daily_reports: bool = field(
        default_factory=lambda: _env("HQ_CEO_DAILY_REPORTS", "off") == "on"
    )
    # The morning report rewritten by a model (prompt 05 §6); off = rule-based only
    # (the default since 2026-11-06: the report is the technical team's, not the owner's).
    morning_report_llm: bool = field(
        default_factory=lambda: _env("HQ_MORNING_REPORT_LLM", "off") == "on"
    )
    # The Code Workshop's runtime (contract §17.3): "" until the owner chooses
    # (managed | self_hosted); the model and effort a session gets by default.
    workshop_runtime: str = field(default_factory=lambda: _env("WORKSHOP_RUNTIME", ""))
    # Prompt 09: the provisioner's small API (pricing, the project's servers,
    # wake); empty while its opt-in profile is off (hq.sh sets it).
    provisioner_url: str = field(default_factory=lambda: _env("PROVISIONER_URL", ""))
    # Prompt 12 §14: the MCP servers in containers run only while the opt-in
    # profile `mcp` is on and fits the memory budget (hq.sh exports
    # MCP_CONTAINERS=on then); off, a container server is not runnable here.
    mcp_containers: bool = field(default_factory=lambda: _env("MCP_CONTAINERS", "off") == "on")
    # Review 9.2 §2.3: a running build the provisioner said nothing about for
    # this long is failed (its callback wait of 60 minutes plus a margin).
    provision_quiet_s: float = field(
        default_factory=lambda: float(_env("HQ_PROVISION_QUIET_S", "4500"))
    )
    # ⟨2026-12-17⟩ the owner's engine switch (hq_api.engine)
    workshop_model: str = field(default_factory=lambda: _env("WORKSHOP_MODEL", _engine_model()))
    workshop_effort: str = field(default_factory=lambda: _env("WORKSHOP_EFFORT", "high"))
    # Prompt 10 (contract §19): revenue, support, lifecycle, intake. Per-company
    # values that differ live in support.settings; these are the defaults.
    # Conversation texts older than this are purged by the daily retention job
    # (rows, times, states and tags stay; owner decision §0.1 #4: 180 days).
    support_retention_days: int = field(default_factory=lambda: _int("SUPPORT_RETENTION_DAYS", 180))
    # Model drafts of one company per UTC day (the router's scope
    # support_draft:<company>); spent -> the day's other messages are handed off.
    support_draft_daily_tokens: int = field(
        default_factory=lambda: _int("SUPPORT_DRAFT_DAILY_TOKENS", 60_000)
    )
    # Automatic outbound messages of one company per day (429 send_limit), and
    # automatic replies in one conversation per hour (the loop guard).
    support_daily_outbound_cap: int = field(
        default_factory=lambda: _int("SUPPORT_DAILY_OUTBOUND_CAP", 300)
    )
    support_auto_replies_per_hour: int = field(
        default_factory=lambda: _int("SUPPORT_AUTO_REPLIES_PER_HOUR", 20)
    )
    # The owner's digest line for handoffs, batched (minutes).
    support_handoff_digest_min: int = field(
        default_factory=lambda: _int("SUPPORT_HANDOFF_DIGEST_MIN", 30)
    )
    # referral.check: per company per hour, and how long an answer is reused.
    referral_checks_per_hour: int = field(
        default_factory=lambda: _int("REFERRAL_CHECKS_PER_HOUR", 30)
    )
    referral_check_cache_s: int = field(default_factory=lambda: _int("REFERRAL_CHECK_CACHE_S", 600))
    # The revenue radar: the first pull's backfill and a manual pull's range (days).
    revenue_backfill_days: int = field(default_factory=lambda: _int("REVENUE_BACKFILL_DAYS", 90))
    revenue_pull_max_days: int = field(default_factory=lambda: _int("REVENUE_PULL_MAX_DAYS", 31))
    # Signed intake (Chatwoot, products): the timestamp window (seconds).
    intake_max_skew_s: int = field(default_factory=lambda: _int("INTAKE_MAX_SKEW_S", 300))
    # The support desk's sends leave through egress (POST /v1/support/send; the
    # worker on hq-egress-api); intake bodies are capped like Caddy's 1 MB.
    support_egress_url: str = field(
        default_factory=lambda: _env("SUPPORT_EGRESS_URL", "http://egress:8090")
    )
    intake_max_body: int = field(default_factory=lambda: _int("INTAKE_MAX_BODY", 1024 * 1024))
    # Intake calls per source and minute before 429 (Caddy's stock image has no
    # rate limiter: the api counts them, before any row is written).
    intake_rate_per_min: int = field(default_factory=lambda: _int("INTAKE_RATE_PER_MIN", 120))
    # ⟨1.5⟩ prompt 12 part B. The Persian voice (§21.4) is an opt-in profile:
    # while HQ_TTS is not `on` no audio job is queued (audio_state "off").
    tts: bool = field(default_factory=lambda: _env("HQ_TTS", "off") == "on")
    # ⟨1.6⟩ prompt 13 §2.3: the sandboxed render worker is the opt-in profile
    # "media": while it is off a render waits in its queue (the item says so)
    # and an agent's preview answers channel_not_configured.
    media: bool = field(default_factory=lambda: _env("HQ_MEDIA", "off") == "on")
    # ⟨21⟩ §29.11 the working groups' routines run (the worker's tick) only once
    # the deploy switches them on, a step of its own after the checks (prompt 21)
    groups: bool = field(default_factory=lambda: _env("HQ_GROUPS", "off") == "on")
    # ⟨1.32⟩ §54 sessions are direct by default (the owner's decision): the holder's run of an
    # order is a turn on the workshop whenever the workshop can take it. `off`: every run stays
    # the classic one (a switch for the deploy, never a setting of the owner's)
    direct_sessions: bool = field(default_factory=lambda: _env("HQ_DIRECT_SESSIONS", "on") != "off")
    # ⟨1.13⟩ prompt 22 part 3 (§31.3): Listmonk is the opt-in profile "newsletter"
    # (hq.sh sets HQ_NEWSLETTER_ACTIVE on only while it fits the memory budget); its
    # API on the internal network hq-newsletter; a list over `newsletter_size_limit`
    # subscribers needs the owner's seal (newsletter.send) before a scheduled send.
    newsletter: bool = field(default_factory=lambda: _env("HQ_NEWSLETTER", "off") == "on")
    newsletter_url: str = field(
        default_factory=lambda: _env("NEWSLETTER_URL", "http://listmonk:9000")
    )
    newsletter_size_limit: int = field(default_factory=lambda: _int("NEWSLETTER_SIZE_LIMIT", 500))
    # ⟨1.13⟩ §31.5: two posts on one channel closer than this are a conflict (minutes);
    # §31.4: a competitor's jump (new pages in a day / a follower move in percent).
    campaign_post_spacing_min: int = field(
        default_factory=lambda: _int("CAMPAIGN_POST_SPACING_MIN", 120)
    )
    competitor_jump_pages: int = field(default_factory=lambda: _int("COMPETITOR_JUMP_PAGES", 5))
    competitor_jump_pct: int = field(default_factory=lambda: _int("COMPETITOR_JUMP_PCT", 10))
    # ⟨1.12⟩ §30.3 the production lines' tick (a run for each schedule due, the
    # 24h / 7d reads) runs only once the deploy switches it on (prompt 22); the
    # owner's own runs from the app go on either way
    lines: bool = field(default_factory=lambda: _env("HQ_LINES", "off") == "on")
    tts_voice: str = field(default_factory=lambda: _env("HQ_TTS_VOICE", "fa_IR-amir-medium"))
    # The deploy card's diff (§21.6): fetched with the hub's existing git access
    # (a workspace's token in OpenBao) into mirrors under this directory; the
    # remote of a repository `owner/name` (tests use file:// bare repositories).
    git_mirrors: str = field(default_factory=lambda: _env("HQ_GIT_MIRRORS", "/var/lib/hq-git"))
    git_remote: str = field(
        default_factory=lambda: _env("HQ_GIT_REMOTE", "https://github.com/{repo}.git")
    )
    git_timeout_s: int = field(default_factory=lambda: _int("HQ_GIT_TIMEOUT_S", 120))
    # Prompt 12 §2.1: the hub's own repository for the corpus of «از هاب بپرس»,
    # a read-only mount of its git directory (the worker; committed files only,
    # never the working tree's ignored ones). Empty or missing: `not_indexed`.
    hub_repo: str = field(default_factory=lambda: _env("HQ_HUB_REPO", "/hub-repo.git"))

    @property
    def login_configured(self) -> bool:
        """Passkeys need a real domain over HTTPS (contract §2)."""
        parts = urlsplit(self.public_origin)
        return bool(
            self.rp_id
            and parts.scheme == "https"
            and parts.hostname is not None
            and (parts.hostname == self.rp_id or parts.hostname.endswith("." + self.rp_id))
        )
