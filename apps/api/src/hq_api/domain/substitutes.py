"""The substitute players (prompt 12 §9.1, contract §21.13): ChatGPT and
Gemini on the owner's subscriptions, and DeepSeek's free chat, called onto
the pitch for one bounded task at a time. Still images always use ChatGPT Chat.

The bench's rules, in code:
  - A substitute answers one bounded question (a seat call): no thread, no
    memory, no write path; its output is labelled `source` and is never
    evidence (nothing here raises, closes or disputes a finding, or confirms
    or refutes a claim).
  - Its input is masked (§16.6) and passes the data guard: personal data or a
    secret -> `policy_denied`; for `quick_search` (a public web search) the
    whole egress guard of web.search (no internal name, ref or code).
  - Nothing falls back silently: a player that is off, signed out, expired,
    `limited`, or over its seat's daily cap makes the call `skipped` (counted
    in `month.skipped`); the caller carries on with its own model. A Claude
    run never goes to a substitute and a seat never goes to Claude.
  - Substitute calls count against no daily cap or share; the ledger records
    them (llm.calls, caller 'substitutes') at their equivalent cost.
The runs:
  - CLI seats (`via: "cli"`): the host dispatcher claims queued calls one at a
    time for both players (POST /internal/v1/substitutes/jobs/claim), runs the
    official CLI one-shot in the runner and posts the result (.../done).
  - Web seats (`via: "web"`, every `creative`, every DeepSeek seat): the
    worker runs them through egress's signed-in browser profiles, one browser
    job at a time for every player, a player's jobs at least 60 s apart.
The launch gate: while the holding's kill switch is engaged a seat call is
`skipped` (holding_locked), the claim answers no job and the worker runs no
web job: no model and no outside service is reached.
Every sign-in is the owner's (the app's headless sign-in or the terminal);
nothing here signs in by itself, and no credential ever passes through it
(only the owner's one-time pasted code, handed to the runner once).
"""

from __future__ import annotations

import base64
import hashlib
import json
import logging
import re
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal
from uuid import UUID
from zoneinfo import ZoneInfo

import yaml
from pydantic import BaseModel, Field, field_validator, model_validator

from hq_api import audit, events
from hq_api.db import Tx
from hq_api.domain import gate, humanize, notify, routing
from hq_api.errors import ApiError
from hq_api.principal import Principal
from hq_api.schemas import Model
from hq_api.worker.jalali import to_jalali
from hq_common.redact import scrub

log = logging.getLogger("hq_api.domain.substitutes")

Player = Literal["gpt", "gemini", "deepseek"]
PLAYERS: tuple[str, ...] = ("gpt", "gemini", "deepseek")
SEATS = (
    "advisor_second_opinion",
    "code_review",
    "overseer_cross_check",
    "assistant_errand",
    "content_draft",
    "long_read",
    "quick_search",
    "third_opinion",
    "creative",
)
Seat = Literal[
    "advisor_second_opinion",
    "code_review",
    "overseer_cross_check",
    "assistant_errand",
    "content_draft",
    "long_read",
    "quick_search",
    "third_opinion",
    "creative",
]
# The ledger's task class of each seat (contract §21.13). DeepSeek's two
# seats (added 2026-10-22) have none of their own: the nearest ones.
TASK_CLASS = {
    "advisor_second_opinion": "sub_second_opinion",
    "third_opinion": "sub_second_opinion",
    "code_review": "sub_code_review",
    "overseer_cross_check": "sub_cross_check",
    "assistant_errand": "sub_errand",
    "quick_search": "sub_errand",
    "content_draft": "sub_draft",
    "long_read": "sub_long_read",
    "creative": "sub_creative",
}
# Players, as seeded (contract §21.13; the owner's choices). Model ids are
# data: checked against what each CLI offers under the subscription.
DEFAULT_PLAYERS: dict[str, dict[str, Any]] = {
    "gpt": {
        "connection": "chatgpt-plus",
        "runner": "codex_cli",
        "web": "chatgpt-web",
        "plan_fa": "ChatGPT Plus (اشتراک مالک)",
        "price_usd": Decimal("20"),
        "models": [
            {"id": "gpt-5.5", "label": "GPT 5.5", "tier": "strong", "available": True},
            {"id": "gpt-5.3", "label": "GPT 5.3", "tier": "light", "available": True},
        ],
        # ⟨20.1⟩ the owner (2026-11-02): GPT's text goes through ChatGPT's web
        # chat (the Plus plan, practically unlimited), not Codex, whose quota is
        # the work's and runs out; Codex stays for code review, on the owner's wish
        "capabilities": {"text": "web", "image": "web", "video": "off"},
    },
    "gemini": {
        "connection": "gemini-pro",
        "runner": "gemini_cli",
        "web": "gemini-web",
        "plan_fa": "Google AI Pro (اشتراک مالک)",
        "price_usd": Decimal("20"),
        "models": [
            {"id": "gemini-3.8", "label": "Gemini 3.8", "tier": "strong", "available": True}
        ],
        # ⟨1.7.2⟩: Google ended the Gemini CLI for individuals; text runs on the web.
        "capabilities": {"text": "web", "image": "off", "video": "web"},
    },
    "deepseek": {
        "connection": "deepseek-free",
        "runner": None,
        "web": "deepseek-web",
        "plan_fa": "DeepSeek (رایگان)",
        "price_usd": Decimal("0"),
        "models": [
            {"id": "deepseek-chat", "label": "DeepSeek (وب)", "tier": "strong", "available": True}
        ],
        "capabilities": {"text": "web", "image": "off", "video": "off"},
    },
}
# Seats (contract §21.13 table; owner decision §0.8 #10: all on).
DEFAULT_SEATS: dict[str, list[dict[str, Any]]] = {
    "gpt": [
        # ⟨20.1⟩ text on the web; Codex (cli) only for code review, off until the owner asks
        {"seat": "advisor_second_opinion", "via": "web", "model": "gpt-5.5", "enabled": True, "per_day": 3},
        {"seat": "code_review", "via": "cli", "model": "gpt-5.5", "enabled": False, "per_day": 10},
        {"seat": "overseer_cross_check", "via": "web", "model": "gpt-5.5", "enabled": True, "per_day": 20},
        {"seat": "assistant_errand", "via": "web", "model": "gpt-5.3", "enabled": True, "per_day": 30},
        # ⟨2026-11-11⟩ the owner's reels order: «ChatGPT متن ... آماده کند» (migration 0062)
        {"seat": "content_draft", "via": "web", "model": "gpt-5.5", "enabled": True, "per_day": 30},
        {"seat": "creative", "via": "web", "model": "gpt-5.5", "enabled": True, "per_day": 20,
         "per_day_video": 0},
    ],
    "gemini": [
        # ⟨1.7.2⟩: every Gemini seat runs via the signed-in web profile.
        {"seat": "code_review", "via": "web", "model": "gemini-3.8", "enabled": False, "per_day": 10},
        {"seat": "content_draft", "via": "web", "model": "gemini-3.8", "enabled": True, "per_day": 30},
        {"seat": "long_read", "via": "web", "model": "gemini-3.8", "enabled": True, "per_day": 10},
        {"seat": "creative", "via": "web", "model": "gemini-3.8", "enabled": True, "per_day": 20,
         "per_day_video": 3},
    ],
    "deepseek": [
        {"seat": "quick_search", "via": "web", "model": "deepseek-chat", "enabled": True, "per_day": 60},
        {"seat": "third_opinion", "via": "web", "model": "deepseek-chat", "enabled": True, "per_day": 5},
    ],
}  # fmt: skip
SEAT_ORDER = {s: i for i, s in enumerate(SEATS)}
WEB_PACE = timedelta(seconds=60)
# A web call still 'running' this long past its own timeout has lost its pass (the worker
# restarted or the activity was cut off mid-job): it fails, or that player's queue never
# moves again. Room for two other players' jobs ahead of it in the same pass.
WEB_STALE_GRACE_S = 2400
LOGIN_MINUTES = 10
CALL_TIMEOUT_S = {"code_review": 900, "creative": 900, "long_read": 600}
# ⟨2026-11-17⟩ a set of slides in one ChatGPT chat (the owner: 10-15 story slides at once): its
# recipe waits up to 25 minutes for the pictures; the call a little longer (calls_timeout_s <= 1800)
SLIDES_MAX = 15
SLIDES_TIMEOUT_S = 1620
TEXT_LIMIT = 200_000  # a question's characters
# ⟨2026-11-11⟩ the stall of 2026-11-10: every call has a deadline, and its end (done, failed,
# skipped) always reaches whoever asked. A call nobody took by its deadline ends `not_claimed`;
# a running one its runner never answered ends `timeout` (expire_stale, every minute).
QUEUE_DEADLINE = timedelta(minutes=15)  # a text call
QUEUE_DEADLINE_MEDIA = timedelta(minutes=30)  # an image or a video (seat creative)
RUN_GRACE_S = 120  # past claimed_at + timeout_s + this, a running call is lost
# egress takes no longer prompt (hq_egress.substitutes_web.PROMPT_CHARS: 200 000 since the audit
# of 2026-11-11, the hub's own TEXT_LIMIT; it was 20 000)
WEB_PROMPT_LIMIT = 200_000
# The deadline of a call row `c` in SQL (constants only), the same rule as deadline_at(). A queued
# call's clock runs from when it joined its queue (queued_at: asked again; else created_at), or
# from when its lane was free for it again, whichever is later: a call waiting its turn behind a
# long job is not "nobody took it". Each path (`via`) is one lane, one job at a time: the web
# pass takes one browser job at a time for every player, the CLI one job at a time for both.
# What holds it:
#   - the jobs ahead of it in the pick order (made no later than it, a retried one too: both
#     lanes take the oldest call first), whenever they were claimed;
#   - any job claimed while it waited for those or for its player's 60-second pace (claimed at or
#     before two minutes after the later of when it joined and when the last job ahead of it
#     ended, or would end at its own deadline): a younger call of another player may go first
#     while its own player rests.
# A job made after it and run later than that does not hold it (something else is wrong: it is
# reaped on time). A job's end is when it finished, else its own deadline (a lost job holds no
# longer); only jobs claimed within the hour before it joined are read.
_END_SQL = (
    f"COALESCE(o.finished_at, o.claimed_at + make_interval(secs => o.timeout_s + {RUN_GRACE_S}))"
)
_JOINED_SQL = "COALESCE(c.queued_at, c.created_at)"
_LANE_SQL = (
    "o.via = c.via AND o.id <> c.id AND o.claimed_at IS NOT NULL"
    f" AND o.claimed_at >= {_JOINED_SQL} - interval '1 hour' AND {_END_SQL} > {_JOINED_SQL}"
)
_AHEAD_SQL = "o.created_at <= c.created_at"
_TURN_SQL = (
    f"GREATEST({_JOINED_SQL}, (SELECT max({_END_SQL})"  # noqa: S608 - constants only
    f" FROM substitutes.calls o WHERE {_LANE_SQL} AND {_AHEAD_SQL})) + interval '2 minutes'"
)
BUSY_UNTIL_SQL = (
    f"(SELECT max({_END_SQL}) FROM substitutes.calls o"  # noqa: S608 - constants only
    f" WHERE {_LANE_SQL} AND (({_AHEAD_SQL}) OR o.claimed_at <= {_TURN_SQL}))"
)
DEADLINE_SQL = (
    "(CASE WHEN c.state = 'running' THEN COALESCE(c.claimed_at, c.created_at)"
    f" + make_interval(secs => c.timeout_s + {RUN_GRACE_S})"
    f" ELSE GREATEST({_JOINED_SQL}, {BUSY_UNTIL_SQL})"
    " + CASE WHEN c.seat = 'creative' OR c.task IN ('image', 'video')"
    f" THEN make_interval(mins => {int(QUEUE_DEADLINE_MEDIA.total_seconds()) // 60})"
    f" ELSE make_interval(mins => {int(QUEUE_DEADLINE.total_seconds()) // 60}) END END)"
)
# ⟨1.10.1⟩ an answer comes back whole (the runner reads a CLI's output in full,
# up to its 20 MB stop); beyond INLINE_TEXT it lives in the file store and the
# call keeps a reference (full_text() reads it back), never cut
ANSWER_LIMIT = 20_000_000
# a new model of a CLI listing is light when its name says so, else strong
LIGHT_WORDS = ("luna", "mini", "nano", "flash", "lite", "haiku", "small")
INLINE_TEXT = 256_000
SERVICE = Principal(kind="service", code="substitutes", role="service")
OWNER_TZ = "Asia/Tehran"
RESIDUE_FILE = Path(__file__).resolve().parents[3] / "seed" / "web_residue.yaml"
# Tests set it (the CLI runner on or off for every hub of the process); production leaves it None.
RUNNER_OVERRIDE: bool | None = None


# ------------------------------------------------------------------ shapes --
class ModelRow(BaseModel):
    id: str
    label: str
    tier: Literal["strong", "light"]
    available: bool


class Login(BaseModel):
    state: Literal["signed_out", "signing_in", "signed_in", "expired"]
    plan_fa: str
    since: datetime | None
    last_ok_at: datetime | None


class Web(BaseModel):
    account: str
    # ⟨1.10⟩ §28.4 `error`: a recipe failed twice; councils skip it until error_until
    state: Literal["signed_in", "expired", "signed_out", "error"]
    last_ok_at: datetime | None
    recipe_version: str
    last_failure: str | None
    error_until: datetime | None = None


class SeatOut(BaseModel):
    seat: str
    via: Literal["cli", "web"]
    model: str
    enabled: bool
    per_day: int
    used_today: int
    per_day_video: int | None = None
    used_today_video: int | None = None


class Month(BaseModel):
    key: str
    calls: int
    skipped: int
    input_tokens: int
    output_tokens: int
    estimated: bool
    equiv_usd: str
    price_usd: str
    value_ratio: float | None


class Substitute(BaseModel):
    player: Player
    connection: str
    connection_id: UUID | None
    runner: Literal["codex_cli", "gemini_cli"] | None
    login: Login
    status: Literal["ready", "limited", "off", "error"]
    limited_until: datetime | None
    status_reason: str | None
    models: list[ModelRow]
    capabilities: dict[str, str]
    web: Web
    seats: list[SeatOut]
    month: Month
    version: int


class SeatIn(Model):
    seat: Seat
    via: Literal["cli", "web"]
    model: str = Field(min_length=1, max_length=80)
    enabled: bool
    per_day: int = Field(ge=0, le=1000)
    per_day_video: int | None = Field(default=None, ge=0, le=100)


class Overlay(Model):
    title_fa: str = Field(min_length=1, max_length=80)
    body_fa: str | None = Field(default=None, max_length=200)
    cta_fa: str | None = Field(default=None, max_length=60)
    mark: bool = True
    # ⟨1.18⟩ §36.3 the title in the owner's font (a font of the work's order or company; for the
    # owner any of the owner's fonts); IRANYekanX otherwise and for every glyph it lacks
    font_file_id: UUID | None = None


Placement = Literal[
    "telegram_post", "telegram_story", "instagram_post", "instagram_story", "banner", "other"
]
ASPECT = {
    "telegram_post": "16:9",
    "telegram_story": "9:16",
    "instagram_post": "4:5",
    "instagram_story": "9:16",
    "banner": "16:9",
    "other": "1:1",
}


class CallIn(Model):
    """substitute.call (agents/tools.md, contract §21.13)."""

    seat: Seat
    player: Player | None = None
    input_md: str = Field(min_length=1, max_length=TEXT_LIMIT)
    file_ids: list[UUID] = Field(default_factory=list, max_length=10)
    repo: str | None = Field(default=None, pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,99}$")
    head_sha: str | None = Field(default=None, pattern=r"^[0-9a-f]{7,40}$")
    kind: Literal["text", "image", "video"] = "text"
    placement: Placement | None = None
    overlay: Overlay | None = None
    duration_s: int | None = Field(default=None, ge=1, le=10)
    # ⟨2026-11-17⟩ how many pictures ONE ChatGPT chat makes (a set of story slides, each a picture
    # of its own; the owner: «۱۰ الی ۱۵ عکس رو یکجا … در اسلاید های مجزا»)
    images: int = Field(default=1, ge=1, le=SLIDES_MAX)

    @model_validator(mode="after")
    def _shape(self) -> CallIn:
        if self.seat == "code_review" and not (self.repo and self.head_sha):
            raise ValueError("code_review needs repo and head_sha")
        if self.seat != "code_review" and (self.repo or self.head_sha):
            raise ValueError("repository code goes to code_review only")
        if self.seat == "creative":
            if self.kind == "text":
                raise ValueError("creative is kind image or video")
            if self.placement is None:
                raise ValueError("creative needs its placement")
        elif self.kind != "text":
            raise ValueError("image and video only in the creative seat")
        if self.duration_s is not None and self.kind != "video":
            raise ValueError("duration_s is for a video")
        if self.kind == "image":
            self.player = "gpt"
        if self.images > 1 and self.kind != "image":
            raise ValueError("a set of pictures is a ChatGPT image")
        return self


class CreativeIn(Model):
    company: str = Field(pattern=r"^[A-Z][A-Z0-9]{1,9}$")
    kind: Literal["image", "video"]
    brief_md: str = Field(min_length=1, max_length=4000)
    placement: Placement
    overlay: Overlay | None = None
    duration_s: int | None = Field(default=None, ge=1, le=10)
    player: Literal["gpt", "gemini"] | None = None

    @field_validator("duration_s")
    @classmethod
    def _video(cls, v: int | None) -> int | None:
        return v


class NoteIn(Model):
    note: str | None = Field(default=None, max_length=2000)


class DoneIn(Model):
    """The dispatcher's result of one CLI job (the interface file)."""

    ok: bool
    text_md: str | None = Field(default=None, max_length=ANSWER_LIMIT)
    findings: list[dict[str, Any]] | None = Field(default=None, max_length=200)
    usage: dict[str, Any] | None = None
    error: (
        Literal[
            "limited", "signed_out", "timeout", "failed", "no_access", "not_ready", "unavailable"
        ]
        | None
    ) = None
    limited_until: datetime | None = None
    status_reason: str | None = Field(default=None, max_length=300)
    models: list[str] | None = Field(default=None, max_length=50)


class LoginStarted(Model):
    method: Literal["device_code", "auth_code"]
    verification_url: str = Field(pattern=r"^https://", max_length=2000)
    user_code: str | None = Field(default=None, max_length=64)


class LoginCode(Model):
    code: str = Field(min_length=1, max_length=512, repr=False)


class SubstituteLogin(BaseModel):
    id: UUID
    connection: str
    method: Literal["device_code", "auth_code"] | None
    verification_url: str | None
    user_code: str | None
    expires_at: datetime
    state: Literal["waiting", "done", "expired", "failed"]
    status_reason: str | None


class Creative(BaseModel):
    id: UUID
    ref: str
    company: str
    kind: Literal["image", "video"]
    brief_md: str
    prompt_md: str
    placement: str
    aspect: str
    duration_s: int | None
    overlay: dict[str, Any] | None
    composed: Any | None
    player: Literal["gpt", "gemini"]
    model: str
    path: Literal["web", "cli", "api"]
    state: Literal["queued", "generating", "review", "accepted", "rejected", "failed"]
    requested_by: Any
    work_ref: str | None
    errand_ref: str | None
    files: list[Any]
    review_md: str | None
    source: dict[str, Any] | None
    ai_generated: bool
    # ⟨1.9⟩ §27.2: the owner's pick among a council's versions; the image a
    # video was animated from
    picked_at: datetime | None = None
    source_creative: str | None = None
    created_at: datetime
    updated_at: datetime
    version: int


# ------------------------------------------------------------------- dates --
def owner_day(now: datetime | None = None, tz: str = OWNER_TZ) -> date:
    return (now or datetime.now(UTC)).astimezone(ZoneInfo(tz)).date()


def month_key(day: date) -> str:
    y, m, _ = to_jalali(day)
    return f"{y:04d}-{m:02d}"


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


# -------------------------------------------------------------------- seed --
async def seed(tx: Tx, holding_id: UUID) -> int:
    """The three players and their default seats, once (never overwritten)."""
    added = 0
    for player, p in DEFAULT_PLAYERS.items():
        row = await tx.first(
            """INSERT INTO substitutes.players (company_id, player, connection_key, runner, web_account,
                   plan_fa, models, capabilities, price_usd)
               VALUES (:co, :p, :conn, :runner, :web, :plan, CAST(:models AS jsonb),
                       CAST(:caps AS jsonb), :price)
               ON CONFLICT (player) DO NOTHING RETURNING id""",
            co=holding_id,
            p=player,
            conn=p["connection"],
            runner=p["runner"],
            web=p["web"],
            plan=p["plan_fa"],
            models=json.dumps(p["models"]),
            caps=json.dumps(p["capabilities"]),
            price=p["price_usd"],
        )
        if row is None:
            continue
        added += 1
        for i, s in enumerate(DEFAULT_SEATS[player]):
            await tx.exec(
                """INSERT INTO substitutes.seats (company_id, player, seat, via, model, enabled, per_day,
                       per_day_video, position)
                   VALUES (:co, :p, :seat, :via, :model, :en, :pd, :pdv, :pos)
                   ON CONFLICT (player, seat) DO NOTHING""",
                co=holding_id,
                p=player,
                seat=s["seat"],
                via=s["via"],
                model=s["model"],
                en=s["enabled"],
                pd=s["per_day"],
                pdv=s.get("per_day_video"),
                pos=i,
            )
    return added


# ------------------------------------------------------------------ render --
async def _settings(tx: Tx) -> dict[str, Any]:
    raw = await tx.scalar("SELECT substitutes FROM owner.settings WHERE id = 1")
    return {"behind_ratio": 0.4, **(raw or {}), "creative_default_image": "gpt"}


async def render_all(tx: Tx, only: str | None = None) -> list[Substitute]:
    today = owner_day()
    mkey = month_key(today)
    players = await tx.all(
        """SELECT p.*, c.id AS connection_id, c.pricing FROM substitutes.players p
           LEFT JOIN llm.connections c ON c.key = p.connection_key
           WHERE CAST(:only AS text) IS NULL OR p.player = :only
           ORDER BY array_position(ARRAY['gpt', 'gemini', 'deepseek'], p.player)""",
        only=only,
    )
    seats = await tx.all("SELECT * FROM substitutes.seats ORDER BY position, seat")
    used = await tx.all(
        """SELECT player, seat, task, count(*) AS n FROM substitutes.calls
           WHERE day = :d AND kind = 'call' AND state IN ('queued', 'running', 'done')
           GROUP BY player, seat, task""",
        d=today,
    )
    used_map = {(u["player"], u["seat"], u["task"]): int(u["n"]) for u in used}
    month = await tx.all(
        """SELECT player, count(*) FILTER (WHERE state <> 'skipped') AS calls,
                  count(*) FILTER (WHERE state = 'skipped') AS skipped,
                  COALESCE(sum(input_tokens), 0) AS inp, COALESCE(sum(output_tokens), 0) AS outp,
                  bool_or(estimated) AS est, COALESCE(sum(equiv_usd), 0) AS usd
           FROM substitutes.calls WHERE month_key = :m AND kind = 'call' GROUP BY player""",
        m=mkey,
    )
    month_map = {m["player"]: m for m in month}
    out: list[Substitute] = []
    for p in players:
        m = month_map.get(p["player"])
        price = Decimal(p["price_usd"])
        equiv = Decimal(m["usd"]) if m else Decimal(0)
        ratio = float(equiv / price) if price > 0 else None
        out.append(
            Substitute(
                player=p["player"],
                connection=p["connection_key"],
                connection_id=p["connection_id"],
                runner=p["runner"],
                login=Login(
                    state=p["login_state"],
                    plan_fa=p["plan_fa"],
                    since=p["login_since"],
                    last_ok_at=p["login_last_ok_at"],
                ),
                status=p["status"],
                limited_until=p["limited_until"],
                status_reason=p["status_reason"],
                models=[ModelRow.model_validate(x) for x in p["models"] or []],
                capabilities={**(p["capabilities"] or {}), "image": "web" if p["player"] == "gpt" else "off"},
                web=Web(
                    account=p["web_account"],
                    state="error" if web_error(p) else p["web_state"],
                    last_ok_at=p["web_last_ok_at"],
                    recipe_version=p["recipe_version"],
                    last_failure=p["web_last_failure"],
                    error_until=p["web_error_until"] if web_error(p) else None,
                ),
                seats=[
                    SeatOut(
                        seat=s["seat"],
                        via=s["via"],
                        model=s["model"],
                        enabled=s["enabled"],
                        per_day=s["per_day"],
                        used_today=used_map.get((p["player"], s["seat"], "image"), 0)
                        + used_map.get((p["player"], s["seat"], "text"), 0),
                        per_day_video=s["per_day_video"] if s["seat"] == "creative" else None,
                        used_today_video=used_map.get((p["player"], s["seat"], "video"), 0)
                        if s["seat"] == "creative"
                        else None,
                    )
                    for s in seats
                    if s["player"] == p["player"]
                ],
                month=Month(
                    key=mkey,
                    calls=int(m["calls"]) if m else 0,
                    skipped=int(m["skipped"]) if m else 0,
                    input_tokens=int(m["inp"]) if m else 0,
                    output_tokens=int(m["outp"]) if m else 0,
                    estimated=bool(m["est"]) if m else False,
                    equiv_usd=str(equiv.quantize(Decimal("0.01"))),
                    price_usd=str(price.quantize(Decimal("0.01"))),
                    value_ratio=round(ratio, 3) if ratio is not None else None,
                ),
                version=p["version"],
            )
        )
    return out


# ----------------------------------------------------------------- the guard --
async def guard(tx: Tx, hub: Any, seat: str, text: str) -> str | None:
    """Why this input may not reach a substitute, or None (contract §21.13:
    masked, through the data guard; a public search: nothing internal)."""
    from hq_api.domain import egress as G

    if seat == "quick_search":
        codes = {c.code for c in await hub.companies.all()}
        employees = frozenset(r["code"] for r in await tx.all("SELECT code FROM core.employees"))
        return G.internal_data([text], codes, employees)
    if scrub(text) != text:
        return "personal_or_secret_data"
    for hidden in G._hidden(G.decoded(text)):
        if scrub(hidden) != hidden:
            return "personal_or_secret_data"
    return None


# ------------------------------------------------------------- seat calls --
class SignedInIn(Model):
    """The owner finished a sign-in in their own terminal (prompt 14.1): the
    browser profile (`make <x>-web-login`) or the CLI (`make chatgpt-login`).
    Optimistic: the first job that meets a login page marks it `expired`."""

    player: Player
    via: Literal["cli", "web"]


async def signed_in(tx: Tx, body: SignedInIn) -> dict[str, Any]:
    p = await _player(tx, body.player, lock=True)
    if body.via == "web":
        if p["web_account"] is None:
            raise ApiError(
                422, "validation_failed", fields={"via": "this player has no web profile"}
            )
        # A player whose text runs on the web (DeepSeek; Gemini since ⟨1.7.2⟩;
        # ⟨20.1⟩ GPT too) is ready once its profile is signed in; its CLI, if
        # any (GPT's Codex, for code review), keeps its own sign-in.
        web_only = text_via(p) == "web"
        await tx.exec(
            """UPDATE substitutes.players SET web_state = 'signed_in', web_last_ok_at = now(),
                   web_error_until = CASE WHEN web_last_failure LIKE 'off%' THEN NULL
                                          ELSE web_error_until END,
                   web_last_failure = NULL,
                   status = CASE WHEN :w AND status = 'off' THEN 'ready' ELSE status END,
                   status_reason = CASE WHEN :w AND status = 'off' THEN NULL ELSE status_reason END,
                   updated_at = now()
               WHERE player = :p""",
            p=body.player,
            w=web_only,
        )
    else:
        if p["runner"] != "codex_cli":  # ⟨1.7.2⟩ the Gemini CLI is gone; DeepSeek has none
            raise ApiError(409, "not_ready", "no CLI sign-in for this player")
        await tx.exec(
            """UPDATE substitutes.players SET login_state = 'signed_in', login_since = now(),
                   login_last_ok_at = now(), status = 'ready', status_reason = NULL, updated_at = now()
               WHERE player = :p""",
            p=body.player,
        )
    row = await _player(tx, body.player)
    return {"player": row["player"], "login": row["login_state"], "web": row["web_state"]}


async def _player(tx: Tx, player: str, *, lock: bool = False) -> dict[str, Any]:
    row = await tx.first(
        "SELECT * FROM substitutes.players WHERE player = :p"  # noqa: S608 - constant
        + (" FOR UPDATE" if lock else ""),
        p=player,
    )
    if row is None:
        raise ApiError(409, "not_ready", "the substitute players are not seeded")
    return row


async def holder(
    tx: Tx, seat: str, player: str | None, kind: str = "text"
) -> tuple[dict[str, Any], dict[str, Any]] | None:
    """Images are exclusively ChatGPT Chat, including explicit legacy requests."""
    if kind == "image":
        player = "gpt"
    rows = await tx.all(
        """SELECT s.*, p.player AS p FROM substitutes.seats s JOIN substitutes.players p ON p.player = s.player
           WHERE s.seat = :seat ORDER BY s.enabled DESC,
                 array_position(ARRAY['gpt', 'gemini', 'deepseek'], s.player)""",
        seat=seat,
    )
    if player is not None:
        rows = [r for r in rows if r["player"] == player]
    elif seat == "creative" and kind == "video":
        rows = sorted(rows, key=lambda r: r["player"] != "gemini")
    elif len(rows) > 1:
        now = datetime.now(UTC)
        ready = {}
        for r in rows:
            ready[r["player"]] = _skip_reason(await _player(tx, r["player"]), r, now) is None
        rows = sorted(rows, key=lambda r: (not r["enabled"], not ready[r["player"]]))  # stable
    if not rows:
        return None
    s = rows[0]
    return await _player(tx, s["player"]), s


# ⟨1.10⟩ §28.4 the council's robustness
# ⟨2026-12-08⟩ 6 h → 45 min: ONE failed text answer (a new «نگارش» card layout) held every ChatGPT picture for
# 6 h; the owner wants ChatGPT never idle. A recipe that stays broken is held again on its next failure, and the
# automations watchman reports any held player
WEB_ERROR_HOLD = timedelta(minutes=45)
# ⟨2026-11-27⟩ a failed SET of slides (images > 1: its own recipe task, `slides`) held ChatGPT for 6 h on every
# page, so DotCoin's stories could not ask again before their first hour (CR-1064 failed 00:34Z, ChatGPT
# refused until 06:34Z) and fell to an improvised set. A set's failure holds the player this long only
SET_ERROR_HOLD = timedelta(minutes=20)
# ⟨2026-11-11⟩ the hub's browser was not available (egress `off`): the player's web seats are
# refused (`browser_unavailable`) for this long, not queued to fail one by one
BROWSER_HOLD = timedelta(minutes=10)
# ⟨2026-12-05⟩ the site's OWN usage limit (egress `quota`: ChatGPT's daily image limit of 12-04, which the
# recipe took for a broken page): the player is held (`limited`) until the end the page said, a little after
# it (its words are approximate: «in about 7 hours»), never less than QUOTA_MIN; QUOTA_HOLD when it said no
# time (or one past or further than QUOTA_MAX). Its call is not failed: it waits in its queue, with every
# other web call of the player, until the hold ends (web_jobs takes none of them before).
QUOTA_HOLD = timedelta(hours=6)
QUOTA_GRACE = timedelta(minutes=3)
QUOTA_MIN = timedelta(minutes=5)
QUOTA_MAX = timedelta(hours=48)
MODEL_REFUSED = re.compile(
    r"(model\W[^\n]{0,120}?(not supported|unsupported|not available|does not exist|not found|"
    r"no access|not allowed))|(unsupported[_ ]model)|(model[_ ]not[_ ]found)",
    re.I,
)


def quota_until(retry_at: Any, now: datetime) -> datetime:
    """⟨2026-12-05⟩ Until when a usage limit holds its player: egress's `retry_at` (an ISO time with its
    zone) + QUOTA_GRACE, at least QUOTA_MIN away; QUOTA_HOLD when there is none, or it is past or more
    than QUOTA_MAX away."""
    at: datetime | None = None
    if isinstance(retry_at, str) and len(retry_at) <= 40:
        try:
            at = datetime.fromisoformat(retry_at)
        except ValueError:
            at = None
    if at is None or at.tzinfo is None or at <= now or at - now > QUOTA_MAX:
        return now + QUOTA_HOLD
    return max(at + QUOTA_GRACE, now + QUOTA_MIN)


def quota_held(p: dict[str, Any], now: datetime | None = None) -> bool:
    """⟨2026-12-05⟩ The player's web path is held by a usage limit of its own (`limited`, the site's or
    its CLI's): its queued web calls wait for the hold's end, none is taken before."""
    return web_error(p, now) and str(p.get("web_last_failure") or "") == "limited"


def web_error(p: dict[str, Any], now: datetime | None = None) -> bool:
    until = p.get("web_error_until")
    return until is not None and until > (now or datetime.now(UTC))


def refused_model(text: str | None) -> bool:
    """The provider refused the model id (Codex with a ChatGPT login refusing
    a model, an unknown model): not the player's fault, another model may do."""
    return bool(text and MODEL_REFUSED.search(text))


def provider_text(raw: str | None) -> str | None:
    """A provider's error as one plain line for the run log (never the JSON
    the CLI printed): its `message` when it is JSON, masked, ≤ 300."""
    if not raw:
        return raw
    text = raw.strip()
    start = text.find("{")
    if start != -1:
        try:
            obj = json.loads(text[start:])
        except ValueError:
            obj = None
        if isinstance(obj, dict):
            inner = obj.get("error")
            err: dict[str, Any] = inner if isinstance(inner, dict) else obj
            msg = err.get("message") or err.get("type") or obj.get("type")
            if msg:
                text = f"provider: {msg}"
    return scrub(text)[:300]


def text_via(p: dict[str, Any]) -> str:
    """⟨20.1⟩ where the player's text runs: `web` or `cli` (its capabilities)."""
    caps = p.get("capabilities") or {}
    if isinstance(caps, str):
        caps = json.loads(caps)
    return "web" if caps.get("text") == "web" else "cli"


def _skip_reason(p: dict[str, Any], s: dict[str, Any], now: datetime) -> str | None:
    if not s["enabled"]:
        return "off"
    limited = p["status"] == "limited" and (p["limited_until"] is None or p["limited_until"] > now)
    if s["via"] == "web":
        # ⟨20.1⟩ a player with a CLI of its own (GPT's Codex) is `limited` by that
        # CLI: its web chat goes on; a web limit of its own is a web hold
        if limited and p["runner"] != "codex_cli":
            return "limited"
        if p["web_state"] != "signed_in":
            return "expired" if p["web_state"] == "expired" else "signed_out"
        if web_error(p, now):  # ⟨1.10⟩ §28.4 its recipe failed twice: skipped up front
            failure = str(p.get("web_last_failure") or "")
            if failure.startswith("off"):  # ⟨2026-11-11⟩ the hub's browser was not available
                return "browser_unavailable"
            return "limited" if failure == "limited" else "error"
        return None
    if limited:
        return "limited"
    if p["login_state"] != "signed_in":
        return "expired" if p["login_state"] == "expired" else "signed_out"
    if p["status"] in ("off", "error"):
        return "off"
    return None


async def seat_call(
    tx: Tx,
    hub: Any,
    who: Principal,
    *,
    seat: str,
    input_md: str,
    company_id: UUID,
    purpose: tuple[str, str] | None = None,
    player: str | None = None,
    task: str = "text",
    checkout: dict[str, Any] | None = None,
    file_ids: list[UUID] | None = None,
    now: datetime | None = None,
    images: int = 1,
) -> dict[str, Any]:
    """One seat call: `queued` for its runner, or `skipped` with its reason
    (holding_locked, off, signed_out, expired, limited, per_day, too_long, no_files). The
    input is checked by `guard` first (the caller decides what a refusal means).
    ⟨2026-11-11⟩ nothing is queued that could never run: a CLI seat while the
    substitutes runner is off (or its player has no CLI) is `off`, a web seat's
    question longer than egress takes is `too_long`, and files for a seat whose
    player takes text only are `no_files`."""
    now = now or datetime.now(UTC)
    day = owner_day(now)
    if task == "image":
        player = "gpt"
    found = await holder(tx, seat, player, task)
    lock = await gate.automation_lock(tx)
    masked = scrub(input_md)
    reason: str | None
    s_row: dict[str, Any] | None
    if found is None:
        p_name, s_row, reason = player or "gpt", None, "off"
    else:
        p, s_row = found
        p_name = p["player"]
        reason = _skip_reason(p, s_row, now)
        if task == "image":
            if s_row["via"] != "web" or p_name != "gpt" or p["web_account"] != "chatgpt-web":
                reason = "off"
            elif reason in {"limited", "error", "browser_unavailable"} and web_error(p, now):
                # Store incoming orders during a temporary hold. Dispatch only after its reset.
                reason = None
        if reason is None and s_row["via"] == "cli" and (p["runner"] is None or not runner_on(hub)):
            reason = "off"  # nothing would ever claim it (infra/substitutes/dispatch.sh is off)
        if reason is None and s_row["via"] == "web" and len(masked) > WEB_PROMPT_LIMIT:
            reason = "too_long"
    if lock is not None:  # the launch gate first: nothing is called while locked
        reason = gate.REASONS.get(lock, lock)
    if reason is None and s_row is not None:
        cap = s_row["per_day_video"] if task == "video" else s_row["per_day"]
        n = int(
            await tx.scalar(
                """SELECT count(*) FROM substitutes.calls
                   WHERE player = :p AND seat = :s AND day = :d AND kind = 'call' AND task = :t
                     AND state IN ('queued', 'running', 'done')""",
                p=p_name,
                s=seat,
                d=day,
                t=task if task == "video" else ("image" if task == "image" else "text"),
            )
            or 0
        )
        if cap is None or n >= int(cap):
            reason = "per_day"
    via = s_row["via"] if s_row is not None else "cli"
    if reason is None and file_ids and via != "web":
        # the CLI runner takes the question's text only: its files would be dropped unseen
        reason = "no_files"
    model = s_row["model"] if s_row is not None else None
    row = await tx.one(
        """INSERT INTO substitutes.calls (company_id, player, seat, via, task, model, state, state_reason,
               caller_kind, caller_code, purpose_kind, purpose_ref, input_md, input_sha256, checkout,
               file_ids, timeout_s, day, month_key, finished_at, images)
           VALUES (:co, :p, :seat, :via, :task, :model, :st, :reason, :ck, :cc, :pk, :pr, :inp, :sha,
                   CAST(:checkout AS jsonb), CAST(:files AS uuid[]), :timeout, :day, :mkey,
                   CASE WHEN :st = 'skipped' THEN now() END, :images)
           RETURNING *""",
        co=company_id,
        p=p_name,
        seat=seat,
        via=via,
        task=task,
        model=model,
        st="skipped" if reason else "queued",
        reason=reason,
        ck=who.kind,
        cc=who.code,
        pk=purpose[0] if purpose else None,
        pr=purpose[1] if purpose else None,
        inp=None if reason else masked,
        sha=_sha(masked),
        checkout=json.dumps(checkout) if checkout else None,
        files=[str(f) for f in file_ids or []],
        timeout=SLIDES_TIMEOUT_S if images > 1 else CALL_TIMEOUT_S.get(seat, 300),
        day=day,
        mkey=month_key(day),
        images=images,
    )
    if task == "image" and reason is None and web_error(p, now):
        row = await tx.one(
            "UPDATE substitutes.calls SET queued_at=:until WHERE id=:id RETURNING *",
            until=p["web_error_until"], id=row["id"],
        )
    holding = await hub.companies.holding()
    await events.emit(
        tx,
        holding.code,
        "substitute.updated",
        p_name,
        {"seat": seat, "call": str(row["id"]), "state": row["state"], "reason": reason},
    )
    return row


def runner_on(hub: Any) -> bool:
    """⟨2026-11-11⟩ The substitutes' CLI runner is on (SUBSTITUTES_RUNNER: hq.sh sets it while the
    profile `substitutes` runs, the one infra/substitutes/dispatch.sh needs): else nothing would
    ever claim a CLI job."""
    if RUNNER_OVERRIDE is not None:
        return RUNNER_OVERRIDE
    return bool(getattr(getattr(hub, "settings", None), "substitutes_runner", False))


def refusal(reason: str) -> ApiError:
    """A skipped call as the tool's refusal (contract §21.13)."""
    if reason == "too_long":  # ⟨2026-11-11⟩ the caller shortens it and asks again
        return ApiError(
            422,
            "validation_failed",
            f"a web seat takes at most {WEB_PROMPT_LIMIT} characters: shorten the question and "
            "ask again, or carry on with your own model",
            fields={"input_md": f"at most {WEB_PROMPT_LIMIT} characters for this player"},
            message_fa="متن برای این بازیکن بلندتر از حد است؛ کوتاهش کن و دوباره بپرس.",
        )
    if reason == "no_files":
        return ApiError(
            422,
            "validation_failed",
            "this seat takes no files",
            fields={"file_ids": "this seat's player takes the question's text only"},
        )
    if reason in ("limited", "per_day"):
        return ApiError(429, "rate_limited", f"the substitute seat is {reason}")
    if reason in ("holding_locked", "company_locked", "deploy_freeze"):
        return ApiError(423, "company_locked", f"locked: {reason}")
    return ApiError(503, "channel_not_configured", f"the substitute player is {reason}")


def source(call: dict[str, Any]) -> dict[str, Any]:
    at = call["finished_at"] or call["created_at"]
    return {
        "player": call["player"],
        "model": call["model"],
        "connection": DEFAULT_PLAYERS[call["player"]]["connection"],
        "at": at.isoformat(),
    }


# ---------------------------------------------------------- the CLI queue --
async def claim(tx: Tx) -> dict[str, Any]:
    """The dispatcher's next CLI job (one at a time for both players), or none
    (always none while the holding's kill switch is engaged). ⟨2026-11-11⟩ a job
    the dispatcher lost (claimed, never answered) is ended by the reaper, which
    the claim route runs after its answer (reap_after_claim), never before it."""
    lock = await gate.holding_lock(tx)
    if lock is not None:
        return {"job": None, "skipped": gate.REASONS.get(lock, lock)}
    if await tx.scalar(
        "SELECT 1 FROM substitutes.calls WHERE via = 'cli' AND state = 'running' LIMIT 1"
    ):
        return {"job": None}
    c = await tx.first(
        """SELECT c.*, p.runner FROM substitutes.calls c JOIN substitutes.players p ON p.player = c.player
           WHERE c.via = 'cli' AND c.state = 'queued' AND p.runner IS NOT NULL
           ORDER BY c.created_at LIMIT 1 FOR UPDATE OF c SKIP LOCKED"""
    )
    if c is None:
        return {"job": None}
    await tx.exec(
        "UPDATE substitutes.calls SET state = 'running', claimed_at = now() WHERE id = :id",
        id=c["id"],
    )
    login = None
    if c["kind"] == "login" and c["login_id"] is not None:
        method = await tx.scalar(
            "SELECT method FROM substitutes.logins WHERE id = :id", id=c["login_id"]
        )
        login = {"id": str(c["login_id"]), "method": method or "device_code"}
    return {
        "job": {
            "id": str(c["id"]),
            "kind": c["kind"],
            "player": c["player"],
            "runner": c["runner"],
            "seat": c["seat"],
            "model": c["model"],
            "input_md": c["input_md"],
            "checkout": c["checkout"],
            "login": login,
            "timeout_s": c["timeout_s"],
        }
    }


def equiv_usd(pricing: dict[str, Any] | None, model: str | None, inp: int, out: int) -> Decimal:
    """The API-price equivalent (contract §10 price table); 0 when the
    connection's pricing has no row for the model (the owner fills it)."""
    row = (pricing or {}).get(model or "")
    if not isinstance(row, dict):
        return Decimal(0)
    try:
        i = Decimal(str(row.get("input_per_mtok", row.get("input", 0))))
        o = Decimal(str(row.get("output_per_mtok", row.get("output", 0))))
    except (ArithmeticError, ValueError):
        return Decimal(0)
    return (i * inp + o * out) / Decimal(1_000_000)


async def _ledger(
    tx: Tx, call: dict[str, Any], inp: int, out: int, usd: Decimal, est: bool
) -> None:
    """The ledger row of a finished call (caller 'substitutes'): equivalent
    cost only; it counts against no daily cap or share."""
    conn = await tx.first(
        "SELECT id, provider FROM llm.connections WHERE key = :k",
        k=DEFAULT_PLAYERS[call["player"]]["connection"],
    )
    await tx.exec(
        """INSERT INTO llm.calls (id, started_at, finished_at, company_id, actor_ref, task_class, priority,
               caller, connection_id, provider, model, input_tokens, output_tokens, cost_usd,
               equiv_cost_usd, status, meta)
           VALUES (gen_random_uuid(), COALESCE(:start, now()), now(), :co, :actor, :tc, 3, 'substitutes',
                   :conn, :prov, :model, :inp, :out, 0, :usd, 'ok', CAST(:meta AS jsonb))""",
        start=call["claimed_at"],
        co=call["company_id"],
        actor=call["caller_code"],
        tc=TASK_CLASS.get(call["seat"] or "", "sub_errand"),
        conn=conn["id"] if conn else None,
        prov=conn["provider"] if conn else None,
        model=call["model"],
        inp=inp,
        out=out,
        usd=usd,
        meta=json.dumps(
            {"seat": call["seat"], "substitute_call": str(call["id"]), "estimated": est}
        ),
    )


async def finish(
    tx: Tx, hub: Any, call_id: UUID, body: DoneIn, *, via: str = "cli"
) -> dict[str, Any]:
    """A job's result (idempotent): the call, the player's state, the ledger
    and whatever waits on it (a memo's opinion, a creative)."""
    c = await tx.first(
        "SELECT * FROM substitutes.calls WHERE id = :id AND via = :via FOR UPDATE",
        id=call_id,
        via=via,
    )
    if c is None:
        raise ApiError(404, "not_found")
    if c["state"] in ("done", "failed", "skipped"):
        return c
    p = await _player(tx, c["player"], lock=True)
    raw = " ".join(x for x in (body.error, body.status_reason) if x)
    if (
        not body.ok
        and c["kind"] == "call"
        and int(c.get("attempt") or 1) < 2
        and refused_model(raw)
    ):
        return await _retry_other_model(tx, hub, c, raw)
    if needs_persian(c, body) and not humanize.is_persian_answer(body.text_md or ""):
        # ⟨1.11⟩ §29.7 every player answers in Persian: asked once more with the
        # instruction repeated; a second answer that is not Persian ends the call
        if not c.get("lang_retried"):
            return await _retry_language(tx, hub, c)
        log.info("substitute answer not Persian twice", extra={"call": str(c["id"])})
        body = DoneIn(
            ok=False,
            status_reason="not_persian: the answer was not Persian twice",
            usage=body.usage,
        )
    if raw and not body.ok:
        log.info(
            "substitute call failed",
            extra={"call": str(c["id"]), "player": c["player"], "raw": scrub(raw)[:2000]},
        )
    reason = provider_text(body.status_reason or body.error or "") or None
    detail = reason
    if not body.ok and refused_model(raw):
        reason = f"model_refused: {c['model']}"
    elif not body.ok and body.error and reason and not reason.startswith(body.error):
        # the machine's word first (the member's Persian reason reads it), then the detail
        reason = f"{body.error}: {reason}"[:300]
    usage = body.usage or {}
    inp = max(int(usage.get("input_tokens") or 0), 0)
    out = max(int(usage.get("output_tokens") or 0), 0)
    est = bool(usage.get("estimated", not usage))
    state = "done" if body.ok else "failed"
    result: dict[str, Any] | None = None
    if body.ok and c["kind"] == "call":
        result = {}
        if body.text_md is not None:
            result.update(await _answer_text(tx, hub, c, scrub(body.text_md)))
        if body.findings is not None:
            result["findings"] = [_finding(f) for f in body.findings[:200]]
        result["source"] = {**source({**c, "finished_at": datetime.now(UTC)})}
    if not body.ok and body.error == "limited" and c["via"] == "web" and p["runner"] == "codex_cli":
        # ⟨20.1⟩ GPT's web chat hit its own limit: a hold on the web path only
        # (Codex, for code review, keeps its own state)
        state = "skipped"
        await tx.exec(
            """UPDATE substitutes.players SET web_error_until = :u, web_last_failure = 'limited',
                   updated_at = now()
               WHERE player = :p""",
            u=body.limited_until or datetime.now(UTC) + timedelta(hours=3),
            p=c["player"],
        )
    elif not body.ok and body.error == "limited":
        state = "skipped"  # the seat is skipped, never moved to Claude
        await tx.exec(
            """UPDATE substitutes.players SET status = 'limited', limited_until = :u,
                   status_reason = 'the subscription quota is used up', updated_at = now()
               WHERE player = :p""",
            u=body.limited_until or datetime.now(UTC) + timedelta(hours=5),
            p=c["player"],
        )
    elif not body.ok and body.error == "unavailable":  # ⟨1.7.2⟩ the Gemini CLI player
        state = "skipped"
        await tx.exec(
            """UPDATE substitutes.players SET status = 'off', status_reason = :r, updated_at = now()
               WHERE player = :p""",
            r=detail,
            p=c["player"],
        )
    elif not body.ok and body.error == "signed_out":
        state = "skipped"
        await tx.exec(
            """UPDATE substitutes.players SET login_state = 'expired', status = 'off',
                   status_reason = 'signed out: the owner signs in again', updated_at = now()
               WHERE player = :p""",
            p=c["player"],
        )
    equiv = equiv_usd(
        await tx.scalar(
            "SELECT pricing FROM llm.connections WHERE key = :k", k=p["connection_key"]
        ),
        c["model"],
        inp,
        out,
    )
    row = await tx.one(
        """UPDATE substitutes.calls SET state = :st, state_reason = :r, result = CAST(:res AS jsonb),
               input_tokens = :inp, output_tokens = :out, estimated = :est, equiv_usd = :usd,
               finished_at = now(), input_md = NULL
           WHERE id = :id RETURNING *""",
        st=state,
        r=reason if state != "done" else None,
        res=json.dumps(result, ensure_ascii=False) if result is not None else None,
        inp=inp,
        out=out,
        est=est,
        usd=equiv,
        id=c["id"],
    )
    if c["kind"] == "call" and state == "done":
        await tx.exec(
            """UPDATE substitutes.players SET login_last_ok_at = now(),
                   status = CASE WHEN status = 'limited' THEN 'ready' ELSE status END,
                   limited_until = NULL, updated_at = now()
               WHERE player = :p""",
            p=c["player"],
        )
        await _ledger(tx, row, inp, out, equiv, est)
    elif c["kind"] == "login":
        await _login_done(tx, c, body)
    elif c["kind"] == "logout" and body.ok:
        await tx.exec(
            """UPDATE substitutes.players SET login_state = 'signed_out', status = 'off', updated_at = now()
               WHERE player = :p""",
            p=c["player"],
        )
    elif c["kind"] == "models" and body.ok and body.models is not None:
        await apply_models(tx, c["player"], body.models, c["model"])
    await _applied(tx, hub, row)
    holding = await hub.companies.holding()
    await events.emit(
        tx,
        holding.code,
        "substitute.updated",
        c["player"],
        {"call": str(c["id"]), "state": state, "reason": reason if state != "done" else None},
    )
    return row


async def _retry_other_model(tx: Tx, hub: Any, c: dict[str, Any], raw: str) -> dict[str, Any]:
    """⟨1.10⟩ §28.4 the provider refused the call's model: that model is no
    longer offered (its seats move to the nearest available one), the model
    list is checked again against what the CLI reports, and the call is tried
    once more with the seat's model now (else the player's default)."""
    log.info(
        "substitute model refused; retrying once",
        extra={"call": str(c["id"]), "model": c["model"], "raw": scrub(raw)[:2000]},
    )
    p = await _player(tx, c["player"], lock=True)
    offered = [
        str(m["id"]) for m in p["models"] or [] if m.get("available") and m["id"] != c["model"]
    ]
    await apply_models(tx, c["player"], offered)
    p = await _player(tx, c["player"])
    seat_model = await tx.scalar(
        "SELECT model FROM substitutes.seats WHERE player = :p AND seat = :s",
        p=c["player"],
        s=c["seat"],
    )
    alt = next(
        (
            str(m["id"])
            for m in p["models"] or []
            if m.get("available") and m["id"] != c["model"] and m["id"] == seat_model
        ),
        None,
    ) or next(
        (str(m["id"]) for m in p["models"] or [] if m.get("available") and m["id"] != c["model"]),
        None,
    )
    row: dict[str, Any] = await tx.one(
        """UPDATE substitutes.calls SET state = 'queued', model = :m, attempt = attempt + 1,
               claimed_at = NULL, queued_at = now(), state_reason = :r
           WHERE id = :id RETURNING *""",
        m=alt,
        r=f"model_refused: {c['model']}; retried with {alt or 'the CLI default'}"[:300],
        id=c["id"],
    )
    if not await tx.scalar(
        """SELECT 1 FROM substitutes.calls WHERE player = :p AND kind = 'models'
             AND state IN ('queued', 'running')""",
        p=c["player"],
    ):
        holding = await hub.companies.holding()
        day = owner_day()
        await tx.exec(
            """INSERT INTO substitutes.calls (company_id, player, kind, via, state, caller_kind,
                   caller_code, timeout_s, day, month_key)
               VALUES (:co, :p, 'models', 'cli', 'queued', 'service', 'substitutes', 120, :day, :mkey)""",
            co=holding.id,
            p=c["player"],
            day=day,
            mkey=month_key(day),
        )
    holding = await hub.companies.holding()
    await events.emit(
        tx,
        holding.code,
        "substitute.updated",
        c["player"],
        {"call": str(c["id"]), "state": "queued", "reason": "model_refused"},
    )
    if c["purpose_kind"] == "council":  # the member shows the retry
        from hq_api.domain import players

        await players.on_call(tx, hub, row)
    return row


# ⟨1.11⟩ §29.7 the answers that must be Persian: a work's or a council's
# (what reaches the owner); a code review, a cross-check's JSON verdict and an
# agent's own errand keep the language their task asks for
PERSIAN_PURPOSES = ("work", "council")
PERSIAN_AGAIN = (
    "\n\n---\nپاسخ قبلی تو فارسی نبود. همین کار را دوباره انجام بده و فقط به زبان فارسی جواب بده "
    "(نام برندها، پیوندها و کد به همان شکل). هیچ جمله‌ای به زبان دیگر ننویس."
)


def needs_persian(c: dict[str, Any], body: DoneIn) -> bool:
    return (
        body.ok
        and c["kind"] == "call"
        and c["purpose_kind"] in PERSIAN_PURPOSES
        and (c.get("task") or "text") == "text"
        and body.text_md is not None
    )


async def _retry_language(tx: Tx, hub: Any, c: dict[str, Any]) -> dict[str, Any]:
    """The answer was not Persian: the same call once more, its question with
    the Persian instruction repeated (the first answer stays in the run log)."""
    # ⟨2026-11-11⟩ the instruction always fits: a web question stays within egress's limit
    room = (WEB_PROMPT_LIMIT if c["via"] == "web" else TEXT_LIMIT) - len(PERSIAN_AGAIN)
    row: dict[str, Any] = await tx.one(
        """UPDATE substitutes.calls SET state = 'queued', lang_retried = true, claimed_at = NULL,
               queued_at = now(), state_reason = 'not_persian: asked again in Persian',
               input_md = left(COALESCE(input_md, ''), :room) || :again
           WHERE id = :id RETURNING *""",
        again=PERSIAN_AGAIN,
        room=room,
        id=c["id"],
    )
    holding = await hub.companies.holding()
    await events.emit(
        tx,
        holding.code,
        "substitute.updated",
        c["player"],
        {"call": str(c["id"]), "state": "queued", "reason": "not_persian"},
    )
    if c["purpose_kind"] == "council":  # the member shows the second try
        from hq_api.domain import players

        await players.on_call(tx, hub, row)
    return row


@lru_cache(maxsize=1)
def _residue() -> tuple[re.Pattern[str], re.Pattern[str], re.Pattern[str]]:
    data: dict[str, Any] = yaml.safe_load(RESIDUE_FILE.read_text(encoding="utf-8")) or {}

    def alt(key: str) -> str:
        words = sorted({str(x) for x in data.get(key) or []}, key=len, reverse=True)
        return "|".join(re.escape(x) for x in words) or "(?!)"

    b, r, st = alt("buttons"), alt("replies"), alt("offer_starts")
    button_line = re.compile(rf"^\s*(?:{b})\s*[.!،,]?\s*$", re.I)
    reply_line = re.compile(rf"^\s*(?:{r})\s*[.!،,]?\s*$", re.I)
    # An offer starts a line or a sentence (after . ! ? ؟), never mid-sentence
    # («… مشتری واقعاً چه می‌خواهید؟» is the answer's own question).
    offer = re.compile(
        rf"(?:^|(?<=[.!؟?]))\s*(?:{st})[^?؟\n]*[?؟](?:\s*(?:{b}|{r})\s*[.!،,]?)*\s*$", re.I
    )
    return button_line, reply_line, offer


def cut_residue(text: str | None) -> str | None:
    """⟨1.11⟩ §29.7 a web player's page residue cut from the end of its answer:
    trailing button labels and a trailing offer («مایلید … ؟ بله», «Would you
    like …?»); the patterns are data (seed/web_residue.yaml). A reply chip
    («بله», «Yes») is cut only after such an offer: on its own it is the
    answer's verdict and stays. An answer that is nothing but residue is kept
    as it is."""
    if not text:
        return text
    button_line, reply_line, offer = _residue()
    lines = text.rstrip().split("\n")
    for _ in range(12):
        before = list(lines)
        while lines and not lines[-1].strip():
            lines.pop()
        while lines and button_line.match(lines[-1]):
            lines.pop()
            while lines and not lines[-1].strip():
                lines.pop()
        k = len(lines)  # reply chips (and buttons) under the page's offer
        while k and (
            not (ln := lines[k - 1]).strip() or reply_line.match(ln) or button_line.match(ln)
        ):
            k -= 1
        if 0 < k < len(lines) and offer.search(lines[k - 1]):
            del lines[k:]
        if lines and (m := offer.search(lines[-1])):
            lines[-1] = lines[-1][: m.start()].rstrip()
        if lines == before:
            break
    out = "\n".join(lines).rstrip()
    return out if out.strip() else text


async def _answer_text(tx: Tx, hub: Any, c: dict[str, Any], text: str) -> dict[str, Any]:
    """The answer inline, or (beyond INLINE_TEXT) in the file store with its
    head inline and a reference: nothing of it is dropped."""
    if len(text) <= INLINE_TEXT:
        return {"text_md": text}
    data = text.encode("utf-8")
    key, sha = await hub.storage.put(data)
    holding = await hub.companies.holding()
    fid = await tx.scalar(
        """INSERT INTO files.files (company_id, name, mime, size, sha256, storage_key,
               created_by_kind, created_by_code)
           VALUES (:co, :name, 'text/markdown', :size, :sha, :key, 'service', 'substitutes')
           RETURNING id""",
        co=holding.id,
        name=f"answer-{c['player']}-{str(c['id'])[:8]}.md",
        size=len(data),
        sha=sha,
        key=key,
    )
    return {"text_md": text[:INLINE_TEXT], "text_file": str(fid), "text_chars": len(text)}


async def full_text(tx: Tx, hub: Any, result: dict[str, Any] | None) -> str:
    """A call's whole answer (from the file store when it was too long to keep inline)."""
    res = result or {}
    if res.get("text_file"):
        key = await tx.scalar(
            "SELECT storage_key FROM files.files WHERE id = CAST(:id AS uuid)", id=res["text_file"]
        )
        if key:
            data: bytes = await hub.storage.get(str(key))
            return data.decode("utf-8", "replace")
    return str(res.get("text_md") or "")


def _finding(f: dict[str, Any]) -> dict[str, Any]:
    sev = str(f.get("severity") or "low")
    return {
        "path": str(f.get("path") or "")[:500],
        "line": int(f["line"]) if str(f.get("line") or "").isdigit() else None,
        "severity": sev if sev in ("low", "medium", "high", "critical") else "low",
        "title_fa": scrub(str(f.get("title_fa") or ""))[:300],
        "detail_md": scrub(str(f.get("detail_md") or ""))[:4000],
        # Verified by the CTO or QC before it reaches a card's risk note.
        "verified": None,
    }


async def _applied(tx: Tx, hub: Any, call: dict[str, Any]) -> None:
    """What waits on a finished call."""
    if call["purpose_kind"] == "memo" and call["seat"] in (
        "advisor_second_opinion",
        "third_opinion",
    ):
        from hq_api.domain import advisor

        await advisor.apply_opinion(tx, str(call["purpose_ref"]), str(call["seat"]), call)
    elif call["purpose_kind"] == "claim" and call["seat"] == "overseer_cross_check":
        await apply_cross_check(tx, hub, call)
    elif (
        call["caller_kind"] == "agent"
        and call["purpose_kind"] in (None, CALLER_WORK)
        and call["kind"] == "call"
    ):
        await deliver_to_agent(tx, hub, call)
    elif call["purpose_kind"] in ("work", "council"):  # ⟨1.9⟩ §27.1-§27.2
        from hq_api.domain import players

        await players.on_call(tx, hub, call)
    elif call["purpose_kind"] == "talk":  # ⟨1.17⟩ §35.4 a player's turn in a session
        from hq_api.talk import player

        await player.on_call(tx, hub, call)
    elif call["purpose_kind"] == "creative" and call["kind"] == "call":
        # ⟨2026-11-11⟩ an agent's image or video came back (or did not): its work wakes
        name = PLAYER_NAMES.get(call["player"], call["player"])
        what = seat_fa("creative", call.get("task") or "image")
        said = (
            f"{what} {name} آماده شد."
            if call["state"] == "done"
            else f"{what} {name} ساخته نشد ({reason_fa(call['state_reason'])})."
        )
        await wake_for_creative(tx, str(call["purpose_ref"]), said_fa=said)


# ⟨2026-11-11⟩ an agent's call that ends this long after it was asked gets no reply work (the
# stuck calls a deploy finds: nobody waits for them any more)
STALE_REPLY = timedelta(hours=24)
REPLY_TOKENS = 60_000  # ⟨2026-11-11⟩ a holder's whole brief and the answer (was 20 000: too small)
REPLY_BRIEF = 48_000  # a work brief holds 50 000; a longer answer goes whole into a file
REPLY_HEAD = 6_000
# ⟨2026-11-06⟩ an agent's substitute.call names the work of the run that made it (purpose_ref: the
# work's id): the answer's reply work is requested by that work, so it belongs to the same order
CALLER_WORK = "caller_work"
TALK_SNIPPET = 280
# substitute.call waits SUBSTITUTE_WAIT_S for an answer and gives it inline; a call that ends
# inside that wait (and this margin) is left to the route, and deliver_late() sends a reply
# work only when the route did not take it (delivered_at still empty after the wait)
INLINE_MARGIN_S = 4
PLAYER_NAMES = {"gpt": "ChatGPT", "gemini": "Gemini", "deepseek": "DeepSeek"}
CREATIVE_DONE = "creative_done:"  # ⟨2026-11-11⟩ the reason of the run an ended creative wakes
# ⟨2026-11-11⟩ why a call ended without an answer: the owner's words (the session's line) and
# the agent's (its reply work). The machine's word is the reason's first part ("timeout: …").
REASON_FA = {
    "not_claimed": "نوبتش نرسید",
    "timeout": "جوابش طول کشید",
    "browser_unavailable": "مرورگرش در دسترس نبود",
    "expired": "از حسابش بیرون افتاده بود",
    "signed_out": "از حسابش بیرون افتاده بود",
    "limited": "سهم امروزش تمام شده بود",
    "per_day": "سهم امروزش تمام شده بود",
    "worker_error": "خطای داخلی",
    "too_long": "متن بلندتر از حد بود",
    "holding_locked": "کارها قفل بود",
    "company_locked": "کارها قفل بود",
    "deploy_freeze": "هاب در حال به‌روزرسانی بود",
    "off": "خاموش بود",
    "error": "چند بار پشت هم خطا داده بود",
    "busy": "مرورگرش سرگرم کار دیگری بود",
    "recipe_failed": "صفحه‌اش آن‌طور که باید نبود",
    "model_refused": "مدلش در دسترس نبود",
    "not_persian": "جوابش فارسی نبود",
    "abandoned": "دیگر کسی منتظرش نبود",
    "unavailable": "در دسترس نبود",
    "no_access": "به آن دسترسی نداشت",
}
REASON_FA_DEFAULT = "به خطا خورد"
REASON_EN = {
    "not_claimed": "nobody picked it up within its deadline (the player's queue never reached it)",
    "timeout": "it took longer than its time limit",
    "browser_unavailable": "the player's browser on the hub was not available",
    "expired": "the player's account is signed out",
    "signed_out": "the player's account is signed out",
    "limited": "the player's quota is used up for now",
    "per_day": "the seat's daily cap is used up",
    "worker_error": "an internal error of the hub's worker",
    "too_long": f"the question is longer than a web seat takes ({WEB_PROMPT_LIMIT} characters)",
    "holding_locked": "the holding is locked (the kill switch)",
    "company_locked": "the company is locked",
    "deploy_freeze": "the hub is in a deploy freeze",
    "off": "the seat or the player is off",
    "error": "the player failed several times in a row",
    "busy": "the player's browser was busy with another job",
    "recipe_failed": "the player's page was not as expected",
    "model_refused": "the player refused the model",
    "not_persian": "its answer was not in Persian, twice",
    "abandoned": "its asker stopped waiting",
}
SEAT_FA = {
    "advisor_second_opinion": "نظر دوم",
    "third_opinion": "نظر سوم",
    "code_review": "بازبینی کد",
    "overseer_cross_check": "بررسی دوباره‌ی یک ادعا",
    "assistant_errand": "کار کوتاه",
    "content_draft": "پیش‌نویس متن",
    "long_read": "خواندن متن بلند",
    "quick_search": "جستجوی کوتاه",
    "creative": "تصویر",
}


def reason_key(reason: str | None) -> str:
    """The machine's word of a call's state_reason ("recipe_failed: paste" -> recipe_failed)."""
    return str(reason or "").split(":", 1)[0].strip()


def reason_fa(reason: str | None) -> str:
    """Why a call ended without an answer, as a short Persian phrase for the owner."""
    return REASON_FA.get(reason_key(reason), REASON_FA_DEFAULT)


def seat_fa(seat: str | None, task: str | None = "text") -> str:
    """What the seat makes, as a short Persian noun phrase («پیش‌نویس متن», «تصویر»)."""
    if seat == "creative" and task == "video":
        return "ویدیو"
    return SEAT_FA.get(str(seat or ""), "کار")


async def run_work(tx: Tx, who: Principal) -> UUID | None:
    """The work of the run behind an agent's token (of its own company), or None."""
    if not who.is_agent or not who.run_id:
        return None
    found: UUID | None = await tx.scalar(
        """SELECT r.work_id FROM agents.runs r JOIN work.work w ON w.id = r.work_id
           WHERE r.id = CAST(:run AS uuid) AND w.company_id = :co""",
        run=who.run_id,
        co=who.company_id,
    )
    return found


async def _caller_work(tx: Tx, call: dict[str, Any], company_id: UUID) -> dict[str, Any] | None:
    if call["purpose_kind"] != CALLER_WORK or not call["purpose_ref"]:
        return None
    try:
        wid = UUID(str(call["purpose_ref"]))
    except ValueError:
        return None
    return await tx.first(
        "SELECT id, ref, status FROM work.work WHERE id = :id AND company_id = :co",
        id=wid,
        co=company_id,
    )


async def _say_in_session(tx: Tx, work_id: UUID, code: str, text: str) -> bool:
    """One line in the live session of the order `work_id` belongs to (if it has an open one),
    said by `code`. Never fails its caller: a savepoint of its own, a warning in the log."""
    from hq_api.domain import order_report as OR
    from hq_api.domain import order_turns as OT

    try:
        async with tx.conn.begin_nested():
            ref = await OR.order_of_work(tx, work_id)
            rep = await OR.ensure(tx, ref) if ref is not None else None
            if rep is None or rep.get("closed_at") is not None or rep.get("ended_at") is not None:
                return False
            return await OT.to_talk(tx, rep, code, text)
    except Exception:  # noqa: BLE001 - the session's line never fails the delivery
        log.warning("a substitute line did not reach the session", extra={"work": str(work_id)})
        return False


async def _answer_to_talk(
    tx: Tx, work_id: UUID, caller_code: str, player: str, answer: str
) -> None:
    """The order the caller's work belongs to hears one line in its live session (if open)."""
    flat = " ".join(scrub(answer).split())
    head = flat[:TALK_SNIPPET] + ("…" if len(flat) > TALK_SNIPPET else "")
    name = PLAYER_NAMES.get(player, player)
    await _say_in_session(tx, work_id, caller_code, f"جواب {name} رسید: {head}")


async def deliver_to_agent(tx: Tx, hub: Any, call: dict[str, Any]) -> bool:
    """An agent's call that ended after substitute.call said `queued`: the
    labelled answer (or why there is none) goes back to the caller as a work
    item (work is a record; the caller sleeps until it arrives). ⟨2026-11-06⟩ The
    reply work is requested by the caller's own work (the same order sees it), and
    the order's live session hears that the answer came. ⟨2026-11-11⟩ every end
    reaches both: a call with no answer tells the caller plainly why and to carry
    on with its own model now, and the session hears it in one line; a caller no
    longer active is logged and the session still hears it; a caller whose work
    is closed or gone, or a call that ended more than STALE_REPLY after it was
    asked (the stuck calls a deploy finds), gets nothing (logged): nobody waits
    for it any more. True when a reply work was made."""
    from hq_api.domain import order_report as OR
    from hq_api.domain import work as W

    # an end inside substitute.call's own wait is answered inline by the route (deliver_late
    # sends the reply work when the route did not take it)
    if call["delivered_at"] is not None or _inline_window(hub, call):
        return False
    ended_at = call.get("finished_at") or datetime.now(UTC)
    if ended_at - call["created_at"] > STALE_REPLY:
        return await _no_reply(tx, call, "it ended long after it was asked")
    name = PLAYER_NAMES.get(call["player"], call["player"])
    done = call["state"] == "done"
    emp = await tx.first(
        """SELECT e.code, e.company_id, e.title_fa, c.code AS company, c.name_fa AS company_fa
           FROM core.employees e JOIN core.companies c ON c.id = e.company_id
           WHERE e.code = :c AND e.status = 'active'""",
        c=call["caller_code"],
    )
    if emp is None:
        log.warning(
            "a substitute call ended for a caller that is not active",
            extra={"call": str(call["id"]), "caller": call["caller_code"], "state": call["state"]},
        )
        gone = await _caller_work(tx, call, call["company_id"])
        if gone is not None:
            heard = "جواب داد" if done else f"جواب نداد ({reason_fa(call['state_reason'])})"
            await _say_in_session(
                tx, gone["id"], call["caller_code"],
                f"{name} {heard}، ولی کسی که پرسیده بود دیگر فعال نیست و جواب به او نمیرسد.",
            )  # fmt: skip
        await tx.exec(
            "UPDATE substitutes.calls SET delivered_at = now() WHERE id = :id", id=call["id"]
        )
        return False
    mine = await _caller_work(tx, call, emp["company_id"])
    if call["purpose_kind"] == CALLER_WORK and mine is None:
        return await _no_reply(tx, call, "its caller's work is gone")
    if mine is not None and mine["status"] in W.CLOSED:
        return await _no_reply(tx, call, f"its caller's work {mine['ref']} is closed")
    for_work = f" Asked for your work {mine['ref']}." if mine is not None else ""
    res = call["result"] or {}
    answer = ""
    title = f"پاسخ بازیکن ذخیره ({call['seat']})"
    if done:
        answer = await full_text(tx, hub, res) or json.dumps(
            res.get("findings") or [], ensure_ascii=False
        )
        head = (
            f"The substitute player's answer to your substitute.call ({call['seat']}, call "
            f"{call['id']}).{for_work} Source: {json.dumps(source(call))}. It is never evidence: "
            "check it, use it or drop it; you answer for the result.\n\n"
        )
        body = head + str(answer)
        if len(body) > REPLY_BRIEF:
            # ⟨1.10.1⟩ the whole answer in a file of the caller's company (files.read)
            from hq_api.domain import players

            fid = await players.store_text(
                tx, hub, emp["company_id"], f"answer-{str(call['id'])[:8]}.md", str(answer)
            )
            body = (
                head + f"The answer is {len(str(answer))} characters, whole in files.read {fid}. "
                "Its beginning:\n\n" + str(answer)[:REPLY_HEAD]
            )
    else:
        key = reason_key(call["state_reason"])
        why = REASON_EN.get(key, "the player gave no answer")
        body = (
            f"Your substitute.call to {name} ({call['seat']}, call {call['id']}) ended "
            f"{call['state']} with no answer: {why} [{call['state_reason'] or 'no reason given'}]."
            f"{for_work} Do not wait for it: carry on with the task now with your own model."
            + (
                f" To ask {name} again, shorten the question to at most {WEB_PROMPT_LIMIT} "
                "characters."
                if key == "too_long"
                else ""
            )
        )
        title = f"{name} جواب نداد ({seat_fa(call['seat'], call.get('task'))})"
    w = await W.create(
        tx,
        SERVICE,
        company_id=emp["company_id"],
        company_code=emp["company"],
        title=title[:300],
        brief=body,
        kind="one_off",
        priority="P3",
        assignee_code=emp["code"],
        budget=W.BudgetIn(tokens=REPLY_TOKENS),
        requested_by_work_id=mine["id"] if mine is not None else None,
    )
    if mine is not None and done and answer:
        await _answer_to_talk(tx, mine["id"], emp["code"], call["player"], str(answer))
    elif mine is not None and not done:
        who = OR.who_fa(emp["title_fa"], emp["company_fa"])
        await _say_in_session(
            tx, mine["id"], emp["code"],
            f"{name} جواب نداد ({reason_fa(call['state_reason'])})؛ {who} با مدل خودش ادامه میدهد.",
        )  # fmt: skip
    await tx.exec(
        "UPDATE substitutes.calls SET delivered_at = now(), reply_work_id = :w WHERE id = :id",
        w=w["id"],
        id=call["id"],
    )
    return True


async def _no_reply(tx: Tx, call: dict[str, Any], why: str) -> bool:
    """A call's end that nobody waits for: marked delivered, logged, no reply work."""
    log.info(
        "a substitute call ended with nobody waiting for it: no reply work",
        extra={"call": str(call["id"]), "why": why, "state": call["state"]},
    )
    await tx.exec("UPDATE substitutes.calls SET delivered_at = now() WHERE id = :id", id=call["id"])
    return False


async def wake_for_creative(tx: Tx, ref: str, *, said_fa: str | None = None) -> None:
    """⟨2026-11-11⟩ An agent's creative ended (made, not made, accepted, rejected): the work it
    was made for wakes, its assignee gets one run (`creative_done:<ref>`), as a workshop turn's
    end wakes its work (work.wake_assignee). When nobody can be woken (a lock, the work closed),
    the order's session hears `said_fa`. Never fails its caller."""
    try:
        async with tx.conn.begin_nested():
            cr = await tx.first(
                """SELECT work_id, requested_by_kind, requested_by_code FROM substitutes.creatives
                   WHERE ref = :ref""",
                ref=ref,
            )
            if cr is None or cr["work_id"] is None or cr["requested_by_kind"] != "agent":
                return
            woke = await tx.scalar(
                "SELECT work.wake_assignee(:w, :r)", w=cr["work_id"], r=f"{CREATIVE_DONE}{ref}"
            )
            if woke is None and said_fa:
                await _say_in_session(tx, cr["work_id"], cr["requested_by_code"], said_fa)
    except Exception:  # noqa: BLE001 - the wake never fails the creative's end
        log.warning("a creative's end did not wake its work", extra={"creative": ref})


def _inline_wait_s(hub: Any) -> float:
    return float(getattr(getattr(hub, "settings", None), "substitute_wait_s", 0) or 0)


def _inline_window(hub: Any, call: dict[str, Any]) -> bool:
    """True while substitute.call may still be polling this call to answer it inline."""
    wait = _inline_wait_s(hub)
    created = call.get("created_at")
    if wait <= 0 or created is None:
        return False
    return bool(datetime.now(UTC) < created + timedelta(seconds=wait + INLINE_MARGIN_S))


async def deliver_late(tx: Tx, hub: Any) -> int:
    """An agent's call that ended inside substitute.call's wait, which the route did not
    answer inline (the client went away first): its reply work now, once."""
    wait = _inline_wait_s(hub)
    if wait <= 0:
        return 0
    rows = await tx.all(
        """SELECT * FROM substitutes.calls
           WHERE caller_kind = 'agent' AND kind = 'call' AND delivered_at IS NULL
             AND (purpose_kind IS NULL OR purpose_kind = :cw)
             AND state IN ('done', 'failed', 'skipped') AND claimed_at IS NOT NULL
             AND finished_at <= created_at + make_interval(secs => :w)
             AND created_at < now() - make_interval(secs => :w)
             AND created_at > now() - interval '1 day'
           ORDER BY created_at LIMIT 50 FOR UPDATE SKIP LOCKED""",
        cw=CALLER_WORK,
        w=wait + INLINE_MARGIN_S,
    )
    for c in rows:
        await deliver_to_agent(tx, hub, c)
    return len(rows)


async def ask_models(tx: Tx, hub: Any) -> int:
    """Once a day: one `models` job per signed-in CLI player (what its CLI
    offers under the subscription), unless one waits already."""
    holding = await hub.companies.holding()
    day = owner_day()
    n = 0
    for p in await tx.all(
        """SELECT player, runner, models FROM substitutes.players
           WHERE runner IS NOT NULL AND login_state = 'signed_in'"""
    ):
        if await tx.scalar(
            """SELECT 1 FROM substitutes.calls WHERE player = :p AND kind = 'models'
               AND state IN ('queued', 'running')""",
            p=p["player"],
        ):
            continue
        # Codex lists what the account offers; Gemini CLI has no listing, so
        # each of its models is probed by a job of its own (`model` named).
        probes: list[str | None] = (
            [str(m["id"]) for m in p["models"] or []] if p["runner"] == "gemini_cli" else [None]
        )
        for model in probes:
            await tx.exec(
                """INSERT INTO substitutes.calls (company_id, player, kind, via, state, caller_kind,
                       caller_code, model, timeout_s, day, month_key)
                   VALUES (:co, :p, 'models', 'cli', 'queued', 'service', 'substitutes', :m, 120, :day,
                           :mkey)""",
                co=holding.id,
                p=p["player"],
                m=model,
                day=day,
                mkey=month_key(day),
            )
            n += 1
    return n


async def apply_models(tx: Tx, player: str, offered: list[str], probed: str | None = None) -> None:
    """What the CLI offers under the subscription: a model it does not offer
    is `available: false`, and a seat on it moves to the nearest available
    model of the same tier (the morning report says so). A probe of one
    model (`probed`, Gemini CLI) decides that model only."""
    p = await _player(tx, player, lock=True)
    models = [
        dict(m, available=m["id"] in offered) if probed is None or m["id"] == probed else dict(m)
        for m in p["models"] or []
    ]
    if probed is None:
        # ⟨1.10.1⟩ a model the CLI offers that the hub did not know yet joins the
        # list, so a seat whose model went has somewhere to move (report 19 §10)
        known = {m["id"] for m in models}
        for mid in offered:
            if mid not in known and re.fullmatch(r"[A-Za-z0-9._:-]{1,80}", mid):
                light = any(w in mid.lower() for w in LIGHT_WORDS)
                models.append({"id": mid, "label": mid, "tier": "light" if light else "strong",
                               "available": True})  # fmt: skip
    await tx.exec(
        """UPDATE substitutes.players SET models = CAST(:m AS jsonb), models_checked_at = now(),
               updated_at = now() WHERE player = :p""",
        m=json.dumps(models),
        p=player,
    )
    by_id = {m["id"]: m for m in models}
    for s in await tx.all("SELECT * FROM substitutes.seats WHERE player = :p", p=player):
        cur = by_id.get(s["model"])
        if cur is None or cur["available"]:
            continue
        alt = next(
            (m["id"] for m in models if m["available"] and m["tier"] == cur["tier"]),
            None,
        )
        if alt is not None:
            await tx.exec(
                "UPDATE substitutes.seats SET model = :m, updated_at = now() WHERE id = :id",
                m=alt,
                id=s["id"],
            )


# --------------------------------------------------------------- sign-ins --
async def start_login(
    tx: Tx, hub: Any, who: Principal, connection: dict[str, Any]
) -> dict[str, Any]:
    """A CLI's own headless sign-in, started from the app (after its seal)."""
    p = await tx.first(
        "SELECT * FROM substitutes.players WHERE connection_key = :k FOR UPDATE",
        k=connection["key"],
    )
    if p is None or p["runner"] is None:
        raise ApiError(409, "not_ready", "this connection has no CLI to sign in (web only)")
    if not hub.settings.substitutes_runner:
        raise ApiError(
            409,
            "not_ready",
            f"the substitutes runner is off: sign in from the terminal (make {_make(p['player'])})",
        )
    lock = await gate.holding_lock(tx)
    if lock is not None:
        raise ApiError(423, "company_locked", "the holding's kill switch is engaged")
    holding = await hub.companies.holding()
    login = await tx.one(
        """INSERT INTO substitutes.logins (company_id, player, connection_key, expires_at)
           VALUES (:co, :p, :k, now() + make_interval(mins => :m)) RETURNING *""",
        co=holding.id,
        p=p["player"],
        k=connection["key"],
        m=LOGIN_MINUTES,
    )
    day = owner_day()
    call = await tx.one(
        """INSERT INTO substitutes.calls (company_id, player, kind, via, state, caller_kind, caller_code,
               login_id, timeout_s, day, month_key)
           VALUES (:co, :p, 'login', 'cli', 'queued', :ck, :cc, :login, :t, :day, :mkey) RETURNING *""",
        co=holding.id,
        p=p["player"],
        ck=who.kind,
        cc=who.code,
        login=login["id"],
        t=LOGIN_MINUTES * 60,
        day=day,
        mkey=month_key(day),
    )
    login = await tx.one(
        "UPDATE substitutes.logins SET call_id = :c WHERE id = :id RETURNING *",
        c=call["id"],
        id=login["id"],
    )
    await tx.exec(
        "UPDATE substitutes.players SET login_state = 'signing_in', updated_at = now() WHERE id = :id",
        id=p["id"],
    )
    return login


def _make(player: str) -> str:
    return {"gpt": "chatgpt-login", "gemini": "gemini-web-login"}.get(player, "deepseek-web-login")


def render_login(r: dict[str, Any]) -> SubstituteLogin:
    state = r["state"]
    if state == "waiting" and r["expires_at"] <= datetime.now(UTC):
        state = "expired"
    return SubstituteLogin(
        id=r["id"],
        connection=r["connection_key"],
        method=r["method"],
        verification_url=r["verification_url"],
        user_code=r["user_code"],
        expires_at=r["expires_at"],
        state=state,
        status_reason=r["status_reason"],
    )


async def login_started(tx: Tx, login_id: UUID, body: LoginStarted) -> dict[str, Any]:
    row = await tx.first(
        """UPDATE substitutes.logins SET method = :m, verification_url = :u, user_code = :c, updated_at = now()
           WHERE id = :id AND state = 'waiting' RETURNING *""",
        m=body.method,
        u=body.verification_url,
        c=body.user_code,
        id=login_id,
    )
    if row is None:
        raise ApiError(409, "not_ready", "the sign-in is not waiting")
    return row


async def give_code(tx: Tx, login: dict[str, Any], code: str) -> dict[str, Any]:
    """The owner's pasted code (write-only), auth_code sign-ins only, while
    waiting and inside its 10 minutes."""
    if login["method"] != "auth_code":
        raise ApiError(409, "not_ready", "this sign-in takes no code")
    if login["state"] != "waiting" or login["expires_at"] <= datetime.now(UTC):
        raise ApiError(409, "not_ready", "the sign-in is over (at most 10 minutes)")
    row: dict[str, Any] = await tx.one(
        """UPDATE substitutes.logins SET code = :c, code_given_at = now(), updated_at = now()
           WHERE id = :id RETURNING *""",
        c=code,
        id=login["id"],
    )
    return row


async def take_code(tx: Tx, login_id: UUID) -> dict[str, Any]:
    """The runner's one read of the owner's code; it is gone afterwards."""
    row = await tx.first("SELECT * FROM substitutes.logins WHERE id = :id FOR UPDATE", id=login_id)
    if row is None:
        raise ApiError(404, "not_found")
    if row["state"] != "waiting" or row["expires_at"] <= datetime.now(UTC):
        return {"code": None, "state": "expired" if row["state"] == "waiting" else row["state"]}
    code = row["code"]
    if code is not None:
        await tx.exec(
            "UPDATE substitutes.logins SET code = NULL, updated_at = now() WHERE id = :id",
            id=login_id,
        )
    return {"code": code, "state": "waiting"}


async def _login_done(tx: Tx, call: dict[str, Any], body: DoneIn) -> None:
    ok = body.ok
    await tx.exec(
        """UPDATE substitutes.logins SET state = :st, status_reason = :r, code = NULL, updated_at = now()
           WHERE id = :id""",
        st="done" if ok else "failed",
        r=None if ok else (body.status_reason or body.error or "failed")[:300],
        id=call["login_id"],
    )
    if ok:
        await tx.exec(
            """UPDATE substitutes.players SET login_state = 'signed_in', login_since = now(),
                   login_last_ok_at = now(), status = 'ready', status_reason = NULL, updated_at = now()
               WHERE player = :p""",
            p=call["player"],
        )
    else:
        await tx.exec(
            """UPDATE substitutes.players SET login_state = 'signed_out', status = 'off',
                   status_reason = :r, updated_at = now() WHERE player = :p""",
            r=(body.status_reason or "the sign-in did not finish")[:300],
            p=call["player"],
        )


async def logout(tx: Tx, hub: Any, who: Principal, connection: dict[str, Any]) -> dict[str, Any]:
    p = await tx.first(
        "SELECT * FROM substitutes.players WHERE connection_key = :k FOR UPDATE",
        k=connection["key"],
    )
    if p is None or p["runner"] is None:
        raise ApiError(409, "not_ready", "this connection has no CLI sign-in")
    day = owner_day()
    holding = await hub.companies.holding()
    # The runner removes the stored sign-in on its next pass (nothing else
    # ever reads it); the player is signed out at once.
    await tx.exec(
        """INSERT INTO substitutes.calls (company_id, player, kind, via, state, caller_kind, caller_code,
               timeout_s, day, month_key)
           VALUES (:co, :p, 'logout', 'cli', 'queued', :ck, :cc, 120, :day, :mkey)""",
        co=holding.id,
        p=p["player"],
        ck=who.kind,
        cc=who.code,
        day=day,
        mkey=month_key(day),
    )
    row: dict[str, Any] = await tx.one(
        """UPDATE substitutes.players SET login_state = 'signed_out', status = 'off',
               status_reason = 'signed out by the owner', updated_at = now()
           WHERE id = :id RETURNING *""",
        id=p["id"],
    )
    return row


async def web_logout(tx: Tx, player: str) -> dict[str, Any]:
    """The signed-in browser profile is wiped (by egress, on the worker's next
    pass); the player's web seats are skipped from now on."""
    row: dict[str, Any] = await tx.one(
        """UPDATE substitutes.players SET web_state = 'signed_out', web_last_failure = 'wipe requested',
               updated_at = now() WHERE player = :p RETURNING *""",
        p=player,
    )
    return row


# -------------------------------------------------------------------- seats --
async def put_seats(tx: Tx, player: str, seats: list[SeatIn], version: int) -> None:
    p = await _player(tx, player, lock=True)
    if p["version"] != version:
        raise ApiError(409, "version_conflict")
    names = [s.seat for s in seats]
    if len(set(names)) != len(names):
        raise ApiError(422, "validation_failed", fields={"seats": "each seat once"})
    models = {m["id"] for m in p["models"] or []}
    for s in seats:
        if s.model not in models:
            raise ApiError(
                422, "validation_failed", fields={s.seat: f"{s.model} is not one of its models"}
            )
        if (s.seat == "creative" or player == "deepseek") and s.via != "web":
            raise ApiError(422, "validation_failed", fields={s.seat: "this seat runs via web"})
        if s.via == "cli" and p["runner"] is None:
            raise ApiError(422, "validation_failed", fields={s.seat: "this player has no CLI"})
    holding_id = p["company_id"]
    for i, s in enumerate(seats):
        await tx.exec(
            """INSERT INTO substitutes.seats (company_id, player, seat, via, model, enabled, per_day,
                   per_day_video, position)
               VALUES (:co, :p, :seat, :via, :model, :en, :pd, :pdv, :pos)
               ON CONFLICT (player, seat) DO UPDATE SET via = EXCLUDED.via, model = EXCLUDED.model,
                   enabled = EXCLUDED.enabled, per_day = EXCLUDED.per_day,
                   per_day_video = EXCLUDED.per_day_video, position = EXCLUDED.position, updated_at = now()""",
            co=holding_id,
            p=player,
            seat=s.seat,
            via=s.via,
            model=s.model,
            en=s.enabled,
            pd=s.per_day,
            pdv=s.per_day_video if s.seat == "creative" else None,
            pos=i,
        )
    # A seat left out of the list is switched off (rows are never deleted).
    await tx.exec(
        """UPDATE substitutes.seats SET enabled = false, updated_at = now()
           WHERE player = :p AND NOT (seat = ANY(:names))""",
        p=player,
        names=names,
    )
    await tx.exec("UPDATE substitutes.players SET updated_at = now() WHERE id = :id", id=p["id"])


# ---------------------------------------------------------------- creatives --
CREATIVE_SQL = """
    SELECT r.*, c.code AS company, w.ref AS work_ref, src.ref AS source_creative_ref
    FROM substitutes.creatives r
    JOIN core.companies c ON c.id = r.company_id
    LEFT JOIN work.work w ON w.id = r.work_id
    LEFT JOIN substitutes.creatives src ON src.id = r.source_creative_id
"""
NO_TEXT = (
    "Do not put any text, letters, numbers, logos or watermarks in the image; leave clean space "
    "for text the hub adds later."
)


def template_prompt(brief: str, placement: str, kind: str, duration: int | None) -> str:
    """The owner's own creative: the hub's prompt from the brief (rules
    first); an agent's creative carries the prompt its Claude agent wrote."""
    aspect = ASPECT[placement]
    what = f"A short video of at most {duration or 10} seconds" if kind == "video" else "An image"
    return f"{what} for an ad ({placement}, aspect {aspect}): {scrub(brief)[:3000]}\n{NO_TEXT}"


# ⟨2026-11-15⟩ a creative's reference pictures (a cover pack); ⟨2026-11-17⟩ 10, as many as a
# browser job carries: at 4, DotCoin.me's cover lost the owner's own two sample covers unseen
REFERENCE_MAX = 10
# ⟨2026-11-17⟩ what every set of slides asks ChatGPT, whatever its brief says. ⟨2026-11-27⟩ GPT-6.2 Sol
# answered CR-1064 (DotCoin, 12 slides) by typesetting the slides with Python («Ran command», PNG files in
# its outputs panel), not with its image tool, and the recipe waits for drawn pictures: the tool is named
# ⟨2026-11-27.2⟩ several pictures in ONE answer show as a gallery (one big picture, thumbnails) whose
# hidden editor blocked the next message and whose other pictures are not in the page: ONE picture per
# answer, slide 1 now; the recipe's more_images asks for each next slide in the same chat
SLIDES_NOTE = (
    "IMPORTANT: this is a set of {n} slides made one by one in this chat. Now make ONLY slide 1, as ONE "
    "image; I will then ask for slide 2, slide 3 … up to slide {n}, one image per answer, all in the same "
    "series. Each slide its own full picture, never a grid, a collage, a contact sheet or a sheet of "
    "objects. Draw every slide with your built-in image generation tool: do not write or run code, do "
    "not use Python, do not make files. Do not ask anything first."
)


async def create_creative(
    tx: Tx,
    hub: Any,
    who: Principal,
    *,
    company_id: UUID,
    kind: str,
    brief_md: str,
    prompt_md: str,
    placement: str,
    overlay: Overlay | None,
    duration_s: int | None,
    player: str | None,
    work_id: UUID | None = None,
    source_creative: dict[str, Any] | None = None,
    reference_files: list[UUID] | None = None,
    images: int = 1,
) -> dict[str, Any]:
    """⟨1.9⟩ `source_creative`: a picked image this video is made from
    (contract §27.2 animate): its file goes with the call. ⟨2026-11-15⟩ `reference_files`: an
    image's reference pictures, attached to the signed-in Chat through the cover recipe."""
    if kind == "image":
        player = "gpt"
    if kind == "video" and player == "gpt":
        raise ApiError(422, "validation_failed", fields={"player": "videos are Gemini's"})
    refs = list(reference_files or [])[:REFERENCE_MAX]
    images = max(1, min(int(images or 1), SLIDES_MAX))
    if images > 1:
        # ⟨2026-11-17⟩ a set of slides is ChatGPT's (Gemini's page makes one picture a chat)
        if kind != "image" or player not in (None, "gpt"):
            raise ApiError(422, "validation_failed",
                           fields={"images": "a set of pictures is a ChatGPT image"},
                           message_fa="چند عکس در یک گفتگو فقط با ChatGPT ساخته می‌شود.")  # fmt: skip
        player = "gpt"
    if refs:
        if kind != "image":
            raise ApiError(422, "validation_failed",
                           fields={"file_ids": "reference pictures go with an image only"},
                           message_fa="عکس راهنما فقط همراه ساخت تصویر می‌رود.")  # fmt: skip
        player = player or "gpt"
    # a cover from a pack: its brief names the one title ChatGPT sets (the owner's order,
    # 2026-11-15); every other picture is made without text, the hub's or the session's own type
    # goes on it later
    # ⟨2026-11-17⟩ a set of slides is designed whole, its words by ChatGPT as the brief asks (the
    # session checks every letter)
    if images > 1:
        # ⟨2026-11-17⟩ first, then again last: CR-0142 (the note only at the end) came back as one
        # sheet of objects for twelve slides
        note = SLIDES_NOTE.format(n=images)
        prompt = f"{note}\n\n{prompt_md.rstrip()}\n\n{note}"
    else:
        prompt = prompt_md if refs or NO_TEXT in prompt_md else f"{prompt_md.rstrip()}\n{NO_TEXT}"
    found = await holder(tx, "creative", player, kind)
    p_name = found[0]["player"] if found else (player or "gpt")
    model = found[1]["model"] if found else DEFAULT_PLAYERS[p_name]["models"][0]["id"]
    row = await tx.one(
        """INSERT INTO substitutes.creatives (company_id, kind, brief_md, prompt_md, placement, aspect,
               duration_s, overlay, player, model, path, requested_by_kind, requested_by_code, work_id,
               source_creative_id)
           VALUES (:co, :kind, :brief, :prompt, :pl, :asp, :dur, CAST(:ov AS jsonb), :p, :m, 'web',
                   :rk, :rc, :w, :src)
           RETURNING *""",
        src=source_creative["id"] if source_creative else None,
        co=company_id,
        kind=kind,
        brief=scrub(brief_md),
        prompt=scrub(prompt)[:8000],
        pl=placement,
        asp=ASPECT[placement],
        dur=duration_s if kind == "video" else None,
        ov=overlay.model_dump_json() if overlay else None,
        p=p_name,
        m=model,
        rk=who.kind,
        rc=who.code,
        w=work_id,
    )
    holding = await hub.companies.holding()
    call = await seat_call(
        tx,
        hub,
        who,
        seat="creative",
        input_md=prompt,
        company_id=company_id,
        purpose=("creative", row["ref"]),
        player=p_name,
        task=kind,
        file_ids=refs or _source_files(source_creative),
        images=images,
    )
    state = "queued" if call["state"] == "queued" else "failed"
    row = await tx.one(
        """UPDATE substitutes.creatives SET call_id = :c, state = :st,
               review_md = CASE WHEN :st = 'failed' THEN :why ELSE review_md END, updated_at = now()
           WHERE id = :id RETURNING *""",
        c=call["id"],
        st=state,
        why=f"not made: the player is {call['state_reason']}",
        id=row["id"],
    )
    await events.emit(
        tx,
        holding.code,
        "creative.updated",
        row["ref"],
        {"state": row["state"], "company": await hub.companies.code_of(company_id)},
    )
    return row


def _source_files(c: dict[str, Any] | None) -> list[UUID] | None:
    if c is None:
        return None
    files = list(c.get("file_ids") or [])
    return files[:1] or ([c["composed_file_id"]] if c.get("composed_file_id") else None)


async def pick_creative(tx: Tx, hub: Any, who: Principal, ref: str) -> dict[str, Any]:
    """⟨1.9⟩ §27.2: the owner's pick among a council's versions (or any one
    made): this one is picked (and accepted), its siblings of the same work
    are not. Picking is not publishing."""
    r = await tx.first(CREATIVE_SQL + " WHERE r.ref = :ref FOR UPDATE OF r", ref=ref)
    if r is None:
        raise ApiError(404, "not_found")
    if r["state"] not in ("review", "accepted"):
        raise ApiError(409, "version_conflict", f"{ref} is {r['state']}")
    if r["work_id"] is not None:
        await tx.exec(
            """UPDATE substitutes.creatives SET picked_at = NULL, updated_at = now()
               WHERE work_id = :w AND id <> :id AND picked_at IS NOT NULL""",
            w=r["work_id"],
            id=r["id"],
        )
    row: dict[str, Any] = await tx.one(
        """UPDATE substitutes.creatives SET picked_at = now(), state = 'accepted', updated_at = now()
           WHERE id = :id RETURNING *""",
        id=r["id"],
    )
    await audit.record(
        tx,
        who,
        company_id=r["company_id"],
        action="creative.pick",
        action_class="A1",
        target_kind="creative",
        target_ref=ref,
        summary=f"{r['player']} {r['kind']}" + (f" of {r['work_ref']}" if r["work_ref"] else ""),
    )
    holding = await hub.companies.holding()
    await events.emit(
        tx,
        holding.code,
        "creative.updated",
        ref,
        {"state": "accepted", "picked": True, "company": r["company"]},
    )
    await wake_for_creative(tx, ref)  # ⟨2026-11-11⟩ the agent that asked for it goes on
    return row


async def animate_creative(tx: Tx, hub: Any, who: Principal, ref: str) -> dict[str, Any]:
    """⟨1.9⟩ §27.2: a video made from a picked image (the player that makes
    video; the image's file goes with the call)."""
    r = await tx.first(CREATIVE_SQL + " WHERE r.ref = :ref FOR UPDATE OF r", ref=ref)
    if r is None:
        raise ApiError(404, "not_found")
    if r["kind"] != "image" or r["picked_at"] is None:
        raise ApiError(409, "validation_failed", fields={"creative": "a picked image is animated"})
    if not _source_files(r):
        raise ApiError(409, "validation_failed", fields={"creative": "the image has no file yet"})
    placement = (
        "instagram_story"
        if r["placement"] in ("instagram_story", "telegram_story")
        else "telegram_post"
    )
    return await create_creative(
        tx,
        hub,
        who,
        company_id=r["company_id"],
        kind="video",
        brief_md=r["brief_md"],
        prompt_md=(
            "Animate the attached image into a short video of at most 6 seconds: gentle camera "
            "movement, keep its composition and colours. " + (r["prompt_md"] or "")
        )[:7000],
        placement=placement,
        overlay=None,
        duration_s=6,
        player=None,
        work_id=r["work_id"],
        source_creative=r,
    )


async def decide_creative(
    tx: Tx, hub: Any, who: Principal, ref: str, accept: bool, note: str | None
) -> dict[str, Any]:
    r = await tx.first(CREATIVE_SQL + " WHERE r.ref = :ref FOR UPDATE OF r", ref=ref)
    if r is None:
        raise ApiError(404, "not_found")
    if r["state"] != "review":
        raise ApiError(409, "version_conflict", f"{ref} is {r['state']}")
    row: dict[str, Any] = await tx.one(
        """UPDATE substitutes.creatives SET state = :st, owner_note = :n, updated_at = now()
           WHERE id = :id RETURNING *""",
        st="accepted" if accept else "rejected",
        n=note,
        id=r["id"],
    )
    # Accepting is not publishing: a post or a story anywhere is an external
    # act and needs its own decision card (A3), as always.
    await audit.record(
        tx,
        who,
        company_id=r["company_id"],
        action="creative.accept" if accept else "creative.reject",
        action_class="A1",
        target_kind="creative",
        target_ref=ref,
        summary=(note or "")[:200],
    )
    holding = await hub.companies.holding()
    await events.emit(
        tx, holding.code, "creative.updated", ref, {"state": row["state"], "company": r["company"]}
    )
    await wake_for_creative(tx, ref)  # ⟨2026-11-11⟩ the agent that asked for it goes on
    return row


# ---------------------------------------------------------- morning report --
async def report_lines(tx: Tx) -> list[str]:
    """One line per player for the morning report («ChatGPT: معادل $X از $20
    این ماه»), and a seat that moved to another model."""
    names = {"gpt": "ChatGPT", "gemini": "Gemini", "deepseek": "DeepSeek"}
    lines = []
    for s in await render_all(tx):
        if s.player == "deepseek":
            lines.append(f"{names[s.player]}: {s.month.calls} فراخوانی این ماه (رایگان)")
        else:
            lines.append(
                f"{names[s.player]}: معادل ${s.month.equiv_usd} از ${s.month.price_usd} این ماه"
            )
        gone = [m.label for m in s.models if not m.available]
        if gone:
            lines.append(f"{names[s.player]}: مدل‌های در دسترس نیست: {'، '.join(gone)}")
    return lines


async def behind_check(tx: Tx, hub: Any, now: datetime | None = None) -> int:
    """On the 15th of the Jalali month, a signed-in paid player under
    owner_settings.substitutes.behind_ratio gets one `report` notification
    suggesting seats to widen; nothing widens by itself."""
    day = owner_day(now)
    if to_jalali(day)[2] != 15:
        return 0
    ratio = float((await _settings(tx)).get("behind_ratio", 0.4))
    holding = await hub.companies.holding()
    sent = 0
    for s in await render_all(tx):
        if (
            s.login.state != "signed_in"
            or s.month.value_ratio is None
            or Decimal(s.month.price_usd) <= 0
        ):
            continue
        # Without the price table (§10) the equivalent is unknown, not zero.
        if not await tx.scalar(
            "SELECT pricing <> '{}'::jsonb FROM llm.connections WHERE key = :k", k=s.connection
        ):
            continue
        if s.month.value_ratio >= ratio:
            continue
        key = f"substitute-behind:{s.player}:{s.month.key}"
        if await tx.scalar(
            "SELECT 1 FROM notify.notifications WHERE link_kind = 'substitute' AND link_ref = :k",
            k=key,
        ):
            continue
        closed = [x.seat for x in s.seats if not x.enabled]
        await notify.raise_notification(
            tx,
            company_id=holding.id,
            company_code=holding.code,
            level="report",
            title_fa=f"بازیکن ذخیره {s.player}: مصرف این ماه عقب است",
            body_fa=(
                f"معادل ${s.month.equiv_usd} از ${s.month.price_usd} (نسبت {s.month.value_ratio}). "
                + (f"جایگاه‌هایی که میشود باز کرد: {', '.join(closed)}" if closed else "")
            )[:500],
            link_kind="substitute",
            link_ref=key,
            domain="infra",  # the head of AI operations' (2026-11-06)
            routed_to=await routing.aiops_head(tx),
        )
        sent += 1
    return sent


# -------------------------------------------------------------- the web path --
def queue_deadline(seat: str | None, task: str | None) -> timedelta:
    """How long a call may wait in its queue: longer for an image or a video."""
    return (
        QUEUE_DEADLINE_MEDIA if seat == "creative" or task in ("image", "video") else QUEUE_DEADLINE
    )


def deadline_at(c: dict[str, Any], busy_until: datetime | None = None) -> datetime:
    """When a queued or running call is past saving (the same rule as DEADLINE_SQL; `busy_until`:
    when its lane was free again, read from the database by deadline_of)."""
    if c["state"] == "running":
        start: datetime = c.get("claimed_at") or c["created_at"]
        return start + timedelta(seconds=int(c["timeout_s"]) + RUN_GRACE_S)
    joined: datetime = c.get("queued_at") or c["created_at"]
    if busy_until is not None and busy_until > joined:
        joined = busy_until
    return joined + queue_deadline(c.get("seat"), c.get("task"))


async def deadline_of(tx: Tx, call_id: UUID) -> datetime | None:
    """A call's deadline as the reaper reads it (DEADLINE_SQL), or None when there is no call."""
    found: datetime | None = await tx.scalar(
        f"SELECT {DEADLINE_SQL} FROM substitutes.calls c WHERE c.id = :id",  # noqa: S608 - constants
        id=call_id,
    )
    return found


OWED_SQL = (
    "caller_kind = 'agent' AND kind = 'call' AND (purpose_kind IS NULL OR purpose_kind = "
    f"'{CALLER_WORK}')"
)


def owed_to_agent(c: dict[str, Any]) -> bool:
    """A call whose end goes back to its agent as a reply work (deliver_to_agent): OWED_SQL."""
    return (
        c.get("caller_kind") == "agent"
        and c.get("kind") == "call"
        and c.get("purpose_kind") in (None, CALLER_WORK)
    )


async def end_call(
    tx: Tx,
    hub: Any,
    call_id: UUID,
    state: str,
    reason: str,
    *,
    why: str | None = None,
    deliver: bool = True,
) -> dict[str, Any] | None:
    """⟨2026-11-11⟩ A queued or running call ends `failed` or `skipped` with its reason, and
    whatever waits on it hears it (`_applied`: the agent's reply work and its session's line, a
    memo, a council, a creative). `deliver=False` (the reaper's cap on reply works per pass): an
    agent's call ends now and its reply is owed (`delivery_owed`), made by a later pass. None
    when the call had ended already."""
    row = await tx.first(
        """UPDATE substitutes.calls SET state = :st, state_reason = :r, finished_at = now(),
               input_md = NULL
           WHERE id = :id AND state IN ('queued', 'running') RETURNING *""",
        st=state,
        r=reason[:300],
        id=call_id,
    )
    if row is None:
        return None
    if row["purpose_kind"] == "creative":
        await tx.exec(
            """UPDATE substitutes.creatives SET state = 'failed', review_md = :why, updated_at = now()
               WHERE ref = :ref AND state IN ('queued', 'generating')""",
            why=(why or f"not made: {reason}")[:500],
            ref=row["purpose_ref"],
        )
    if deliver or not owed_to_agent(row):
        await _applied(tx, hub, row)
    else:
        await tx.exec(
            "UPDATE substitutes.calls SET delivery_owed = true WHERE id = :id", id=row["id"]
        )
    holding = await hub.companies.holding()
    await events.emit(
        tx,
        holding.code,
        "substitute.updated",
        row["player"],
        {"call": str(row["id"]), "state": state, "reason": reason},
    )
    return row


async def _end_safely(
    tx: Tx,
    hub: Any,
    call_id: UUID,
    state: str,
    reason: str,
    *,
    why: str | None = None,
    deliver: bool = True,
) -> bool:
    """end_call in a savepoint of its own: if what waits on the call fails, the call still ends
    (an agent's reply owed to a later pass, logged) and the next one goes on."""
    try:
        async with tx.conn.begin_nested():
            ended = await end_call(tx, hub, call_id, state, reason, why=why, deliver=deliver)
            return ended is not None
    except Exception:
        log.exception(
            "a substitute call's end could not be delivered", extra={"call": str(call_id)}
        )
    try:
        async with tx.conn.begin_nested():
            n = await tx.exec(
                f"""UPDATE substitutes.calls SET state = :st, state_reason = :r, finished_at = now(),
                       input_md = NULL, delivery_owed = ({OWED_SQL})
                   WHERE id = :id AND state IN ('queued', 'running')""",  # noqa: S608 - constants
                st=state,
                r=reason[:300],
                id=call_id,
            )
        return n > 0
    except Exception:
        log.exception("a substitute call could not be ended", extra={"call": str(call_id)})
        return False


REPLIES_PER_PASS = 25  # reply works one reaper pass makes; the rest wait for the next minute
REDELIVER_SCAN = 200  # owed ends one pass looks at (a closed caller's costs no reply work)


async def expire_stale(tx: Tx, hub: Any, now: datetime | None = None) -> int:
    """⟨2026-11-11⟩ The reaper (every minute from the web pass, and at every CLI claim; also
    while the holding is locked): a queued call past its deadline ends `failed` `not_claimed`
    (QUEUE_DEADLINE after it joined its queue or its lane was free, QUEUE_DEADLINE_MEDIA for an
    image or a video); a running one (web or CLI) past claimed_at + timeout_s + RUN_GRACE_S ends
    `failed` `timeout`; while the holding's kill switch is engaged an agent's queued call ends
    `skipped` (holding_locked): it would not run. Every one through `_applied`, so its caller
    hears it. One pass makes at most REPLIES_PER_PASS reply works: an agent's call past them
    still ends at once, its reply owed (`delivery_owed`) to the next passes, oldest first and
    before any new one, however old it is by then. An agent's call that ended in the last day
    without reaching it (its delivery failed) is delivered once more, a pass later; a second
    failure is logged and given up. How many calls it ended or delivered."""
    now = now or datetime.now(UTC)
    budget = [REPLIES_PER_PASS]
    done = 0
    # 1. what earlier passes still owe (the cap's leftovers, a failed delivery), oldest first
    for c in await tx.all(
        f"""SELECT * FROM substitutes.calls
            WHERE {OWED_SQL} AND delivered_at IS NULL AND state IN ('done', 'failed', 'skipped')
              AND (delivery_owed
                   OR (finished_at > CAST(:now AS timestamptz) - interval '1 day'
                       AND finished_at <= CAST(:now AS timestamptz) - interval '1 minute'))
            ORDER BY finished_at LIMIT :scan FOR UPDATE SKIP LOCKED""",  # noqa: S608 - constants
        now=now,
        scan=REDELIVER_SCAN,
    ):
        if budget[0] <= 0:
            break
        made, delivered = await _deliver_again(tx, hub, c)
        budget[0] -= made
        done += delivered
    # 2. the stale calls: each ends now; an agent's reply within the pass's budget
    stale = await tx.all(
        f"""SELECT c.* FROM substitutes.calls c
            WHERE c.state IN ('queued', 'running') AND (c.kind = 'call' OR c.state = 'running')
              AND {DEADLINE_SQL} <= CAST(:now AS timestamptz)
            ORDER BY c.created_at FOR UPDATE SKIP LOCKED""",  # noqa: S608 - constants only
        now=now,
    )
    for c in stale:
        if _chat_image(c):
            await _wait_for_chat(tx, c, "timeout" if c["state"] == "running" else "not_claimed")
            continue
        reason = "timeout" if c["state"] == "running" else "not_claimed"
        done += await _reap(tx, hub, c, "failed", reason, budget)
    if await gate.holding_lock(tx) == "holding":
        for c in await tx.all(
            """SELECT * FROM substitutes.calls
               WHERE state = 'queued' AND kind = 'call' AND caller_kind = 'agent'
               ORDER BY created_at FOR UPDATE SKIP LOCKED"""
        ):
            done += await _reap(tx, hub, c, "skipped", gate.REASONS["holding"], budget)
    if done:
        log.info(
            "substitute calls ended by the reaper",
            extra={"ended": done, "replies": REPLIES_PER_PASS - budget[0]},
        )
    return done


async def _reap(
    tx: Tx, hub: Any, c: dict[str, Any], state: str, reason: str, budget: list[int]
) -> bool:
    """One call the reaper ends; an agent's reply only while the pass's budget lasts (else owed)."""
    agent = owed_to_agent(c)
    deliver = not agent or budget[0] > 0
    ended = await _end_safely(tx, hub, c["id"], state, reason, deliver=deliver)
    if ended and agent and deliver:
        made = await tx.scalar(
            "SELECT reply_work_id IS NOT NULL FROM substitutes.calls WHERE id = :id", id=c["id"]
        )
        budget[0] -= int(bool(made))
    return ended


async def _deliver_again(tx: Tx, hub: Any, c: dict[str, Any]) -> tuple[int, bool]:
    """An agent's ended call whose reply is owed (the cap) or whose delivery failed, once more;
    a failure is logged and marked delivered (given up), so it is never tried again. (reply works
    made: 0 or 1, delivered)."""
    try:
        async with tx.conn.begin_nested():
            made = await deliver_to_agent(tx, hub, c)
        return int(made), True
    except Exception:
        log.exception(
            "a substitute call's end could not be delivered again; given up",
            extra={"call": str(c["id"])},
        )
    await tx.exec(
        "UPDATE substitutes.calls SET delivered_at = now() WHERE id = :id AND delivered_at IS NULL",
        id=c["id"],
    )
    return 0, False


async def reap_after_claim(hub: Any) -> None:
    """⟨2026-11-11⟩ The reaper in its own transaction, after a CLI claim was answered (the
    dispatcher waits at most 30 s for its job: a long pass must never hold the job it was given)."""
    try:
        async with hub.db.tx(await hub.companies.ids()) as tx:
            await expire_stale(tx, hub)
    except Exception:
        log.exception("the substitutes' reaper failed after a claim")


async def abandon(tx: Tx, hub: Any, call_id: UUID) -> bool:
    """⟨2026-11-11⟩ Its asker stopped waiting (a lines step at its deadline): the call ends
    `failed` `abandoned`, so it neither waits in the queue nor counts against the daily cap.
    False when it had ended already."""
    return await _end_safely(tx, hub, call_id, "failed", "abandoned")


CALLS_OF_WORKS = """
    FROM substitutes.calls c
    LEFT JOIN substitutes.creatives cr ON c.purpose_kind = 'creative' AND cr.ref = c.purpose_ref
    WHERE c.kind = 'call'
      AND ((c.purpose_kind = 'caller_work' AND c.purpose_ref = ANY(CAST(:refs AS text[])))
           OR (c.purpose_kind = 'creative' AND cr.work_id = ANY(CAST(:ids AS uuid[]))))
"""


async def pending_for(
    tx: Tx, work_ids: list[UUID], now: datetime | None = None
) -> list[dict[str, Any]]:
    """Calls made for these works (purpose_kind 'caller_work', purpose_ref = str(work id); and an
    agent's creative made for one of them) that are queued or running: [{id, player, player_fa,
    seat, seat_fa, state, created_at, claimed_at, deadline_at, ending}], oldest first. player_fa:
    ChatGPT / Gemini / DeepSeek. seat_fa: a short Persian noun phrase of what it makes
    (content_draft «پیش‌نویس متن», creative «تصویر», long_read «خواندن متن بلند», …). The
    deadline is the reaper's own (DEADLINE_SQL); ⟨2026-11-11⟩ a call past it stays here with
    `ending: true` until the reaper's next pass ends it (then ended_since has it): a call is
    never neither."""
    if not work_ids:
        return []
    rows = await tx.all(
        f"""SELECT c.id, c.player, c.seat, c.task, c.state, c.created_at, c.claimed_at,
                   {DEADLINE_SQL} AS deadline_at
            {CALLS_OF_WORKS}
              AND c.state IN ('queued', 'running')
            ORDER BY c.created_at, c.id""",
        refs=[str(w) for w in work_ids],
        ids=[str(w) for w in work_ids],
    )
    when = now or datetime.now(UTC)
    return [
        {
            "id": r["id"],
            "player": r["player"],
            "player_fa": PLAYER_NAMES.get(r["player"], r["player"]),
            "seat": r["seat"],
            "seat_fa": seat_fa(r["seat"], r["task"]),
            "state": r["state"],
            "created_at": r["created_at"],
            "claimed_at": r["claimed_at"],
            "deadline_at": r["deadline_at"],
            "ending": r["deadline_at"] <= when,
        }
        for r in rows
    ]


async def ended_since(tx: Tx, work_ids: list[UUID], since: datetime) -> list[dict[str, Any]]:
    """Such calls that ended failed or skipped at or after `since`: [{id, player_fa, seat_fa,
    state, state_reason, reason_fa, finished_at}], newest first (reason_fa: REASON_FA's phrase)."""
    if not work_ids:
        return []
    rows = await tx.all(
        f"""SELECT c.id, c.player, c.seat, c.task, c.state, c.state_reason, c.finished_at
            {CALLS_OF_WORKS}
              AND c.state IN ('failed', 'skipped') AND c.finished_at >= :since
            ORDER BY c.finished_at DESC, c.id""",
        refs=[str(w) for w in work_ids],
        ids=[str(w) for w in work_ids],
        since=since,
    )
    return [
        {
            "id": r["id"],
            "player_fa": PLAYER_NAMES.get(r["player"], r["player"]),
            "seat_fa": seat_fa(r["seat"], r["task"]),
            "state": r["state"],
            "state_reason": r["state_reason"],
            "reason_fa": reason_fa(r["state_reason"]),
            "finished_at": r["finished_at"],
        }
        for r in rows
    ]


def _chat_image(c: dict[str, Any]) -> bool:
    return c.get("task") == "image" and c.get("via") == "web" and c.get("player") == "gpt"


def chat_receipt(account: str, answer: dict[str, Any]) -> dict[str, Any] | None:
    """Only native output with the Chat-only recipe's mode and model evidence."""
    notes = answer.get("notes") or {}
    if account != "chatgpt-web" or answer.get("recipe_version") != "2026-12-13.3":
        return None
    if not isinstance(notes, dict) or str(notes.get("image_mode", "")).strip() not in {"چت", "Chat", "ChatGPT"}:
        return None
    model = notes.get("image_model_slug")
    label = "".join(str(notes.get("image_model", "")).replace("‑", "-").split())
    fallback = notes.get("image_model_fallback")
    if model == "gpt-6-pro":
        if label not in {"6Pro", "GPT-6Pro"} or fallback:
            return None
    elif model == "gpt-6-2-instant":
        if label.lower() not in {"instant", "فوری"} or fallback not in {"pro_message_limit", "pro_model_unavailable"}:
            return None
    else:
        return None
    return {"engine": "chatgpt-web/chat", "model": model, "recipe": answer["recipe_version"],
            "fallback": fallback}


async def _image_inactive(tx: Tx, c: dict[str, Any]) -> bool:
    """Never revive an abandoned flow, or build past a pause or the owner's stop."""
    if c.get("purpose_kind") != "creative":
        return False
    return bool(await tx.scalar(
        """SELECT 1 FROM substitutes.creatives cr
           JOIN work.work w ON w.id=cr.work_id
           LEFT JOIN automations.flows f ON f.key=w.run_meta->'flow'->>'key'
           LEFT JOIN owner.orders o ON o.ref=w.run_meta->'flow'->>'order'
           LEFT JOIN owner.order_reports r ON r.order_id=o.id
           WHERE cr.call_id=:id AND w.run_meta ? 'flow'
             AND (w.status IN ('cancelled','done') OR w.run_meta->'flow'->>'sent' IS NOT NULL
                  OR f.state IS DISTINCT FROM 'on' OR r.closed_at IS NOT NULL
                  OR r.talk_stopped_at IS NOT NULL OR r.ended_at IS NOT NULL
                  OR w.run_meta->'flow'->>'day' = ANY(CAST(f.skips AS text[]))) LIMIT 1""", id=c["id"]
    ))


async def _wait_for_chat(tx: Tx, c: dict[str, Any], error: str) -> None:
    """Retry the same request without losing prompts, references or consent.

    A deferred job leaves room for other orders. The DB limits attempt to three;
    this is the retry delay tier, never a reason to switch the image provider.
    """
    attempt = int(c.get("attempt") or 1)
    delay = 75 if error == "busy" else (120, 420, 1200)[min(3, max(1, attempt))-1]
    await tx.exec(
        """UPDATE substitutes.calls SET state='queued', claimed_at=NULL,
                  queued_at=now()+make_interval(secs => :delay),
                  attempt=least(3,attempt+:step), state_reason=:reason
           WHERE id=:id AND state=:previous AND claimed_at IS NOT DISTINCT FROM :started
             AND player='gpt' AND via='web' AND task='image' AND input_md IS NOT NULL""",
        delay=delay, step=0 if error in {"busy","not_claimed"} else 1,
        reason=f"chat_wait: {error}, retry in {delay}s", previous=c["state"],
        started=c.get("claimed_at"), id=c["id"],
    )


async def web_jobs(hub: Any, egress: Any, now: datetime | None = None) -> dict[str, Any]:
    """The worker's pass over queued web calls: ⟨2026-11-11⟩ ONE browser job at
    a time for every player (browser-web's memory holds one browser), the
    oldest call whose player is not resting (at least 60 s between a player's
    jobs); a signed-out profile's waiting calls end at once. The reaper first,
    every pass, also while locked; otherwise nothing while the holding's kill
    switch is engaged."""
    now = now or datetime.now(UTC)
    # The owner's sealed web sign-out: egress wipes the profile (local, no
    # outside call, so it runs while the holding is locked too).
    async with hub.db.tx(await hub.companies.ids()) as tx:
        wipes = await tx.all(
            """SELECT player, web_account FROM substitutes.players
               WHERE web_state = 'signed_out' AND web_last_failure = 'wipe requested'"""
        )
    wiped = 0
    for w in wipes:
        answer = await egress.web_logout(account=w["web_account"])
        if answer.get("ok"):
            async with hub.db.tx(await hub.companies.ids()) as tx:
                await tx.exec(
                    """UPDATE substitutes.players SET web_last_failure = NULL, updated_at = now()
                       WHERE player = :p AND web_last_failure = 'wipe requested'""",
                    p=w["player"],
                )
            wiped += 1
    expired = 0
    try:
        async with hub.db.tx(await hub.companies.ids()) as tx:
            expired = await expire_stale(tx, hub, now)
    except Exception:
        log.exception("the substitutes' reaper failed")
    async with hub.db.tx(await hub.companies.ids()) as tx:
        lock = await gate.holding_lock(tx)
        if lock is not None:
            return gate.skipped(lock, ran=0, wiped=wiped, expired=expired)
        # the net under the reaper (a call its pass lost, failed at a later deadline)
        await _web_lost(tx, hub)
        if await tx.scalar(
            "SELECT 1 FROM substitutes.calls WHERE via = 'web' AND state = 'running' LIMIT 1"
        ):
            # one browser job at a time: a running one holds the lane (a lost one until the
            # reaper ends it at its own deadline)
            return {"ran": 0, "wiped": wiped, "expired": expired}
        heads = await tx.all(
            """SELECT DISTINCT ON (player) id, player, created_at FROM substitutes.calls
               WHERE via = 'web' AND state = 'queued'
              AND (task <> 'image' OR queued_at IS NULL OR queued_at <= :ready)
            ORDER BY player, created_at""", ready=now
        )
        picked: tuple[dict[str, Any], str] | None = None
        for h in sorted(heads, key=lambda r: r["created_at"]):
            p = await tx.first(
                "SELECT * FROM substitutes.players WHERE player = :p FOR UPDATE SKIP LOCKED",
                p=h["player"],
            )
            if p is None:
                continue
            if p["web_state"] != "signed_in":
                # every waiting call of a signed-out profile ends now, each told to its caller
                why = "expired" if p["web_state"] == "expired" else "signed_out"
                for q in await tx.all(
                    """SELECT * FROM substitutes.calls WHERE player = :p AND via = 'web'
                       AND state = 'queued' ORDER BY created_at FOR UPDATE SKIP LOCKED""",
                    p=h["player"],
                ):
                    await _skip_web(tx, hub, q, why)
                continue
            if p["web_last_job_at"] and now - p["web_last_job_at"] < WEB_PACE:
                continue
            if quota_held(p, now):
                # ⟨2026-12-05⟩ its usage limit: its calls wait in the queue (their clock starts at the
                # hold's end: apply_web), none is sent to fail against the limit
                continue
            c = await tx.first(
                """SELECT * FROM substitutes.calls WHERE id = :id AND state = 'queued'
                   FOR UPDATE SKIP LOCKED""",
                id=h["id"],
            )
            if c is None:
                continue
            if _chat_image(c):
                if web_error(p, now):
                    await tx.exec("UPDATE substitutes.calls SET queued_at=:u WHERE id=:id",
                                  u=p["web_error_until"], id=c["id"])
                    continue
                if await _image_inactive(tx, c):
                    await _skip_web(tx, hub, c, "inactive_order")
                    continue
            # claimed as it really starts: egress is called right after this commit
            c = await tx.one(
                """UPDATE substitutes.calls SET state = 'running', claimed_at = now()
                   WHERE id = :id RETURNING *""",
                id=c["id"],
            )
            await tx.exec(
                "UPDATE substitutes.players SET web_last_job_at = :t WHERE id = :id",
                t=now,
                id=p["id"],
            )
            picked = (dict(c), str(p["web_account"]))
            break
    if picked is None:
        return {"ran": 0, "wiped": wiped, "expired": expired}
    ran = await _web_job(hub, egress, *picked)
    return {"ran": ran, "wiped": wiped, "expired": expired}


# ⟨2026-12-04⟩ the owner: the ChatGPT picture seat never idles. A pass ran one job and ended, and the next one
# waited for the next minute's tick (~25-50 s of an idle browser after EVERY job: 27 pictures an hour with a full
# queue, 45 of its 60 minutes busy). The worker's activity now takes the next job in the same pass while it ran one
# and has run less than WEB_CONTINUE: the pick, the order and the player's 60-second pace are web_jobs' own (a
# job under 60 s still leaves its player resting); WEB_CONTINUE + the longest job (SLIDES_TIMEOUT_S, 27 min) stays
# under the activity's 32 minutes (workflows.SUBSTITUTE_WEB_LIMIT).
WEB_CONTINUE_S = 180.0


async def web_lane(hub: Any, egress: Any, *, clock: Any = None) -> dict[str, Any]:
    """The worker's pass (hq-substitute-web, every minute): web_jobs again and again while it ran a job and
    the pass is younger than WEB_CONTINUE_S. Its answer is the last pass's, with every job it ran counted."""
    import time

    tick = clock or time.monotonic
    t0 = tick()
    out = await web_jobs(hub, egress)
    ran, passes = int(out.get("ran") or 0), 1
    while out.get("ran") and tick() - t0 < WEB_CONTINUE_S:
        out = await web_jobs(hub, egress)
        ran += int(out.get("ran") or 0)
        passes += 1
    return {**out, "ran": ran, "passes": passes}


def web_task(c: dict[str, Any], with_files: bool) -> str:
    """The recipe task a web call runs as."""
    if c["task"] == "image" and c["player"] == "gpt":
        if int(c.get("images") or 1) > 1:
            return "slides"
        if with_files:
            return "cover"
    return str(c["task"])


async def _web_job(hub: Any, egress: Any, c: dict[str, Any], account: str) -> int:
    """⟨2026-11-11⟩ One picked web job: egress (with the call's own files), then its answer.
    Anything that goes wrong here ends the call `failed` `worker_error` (its caller hears it); the
    next pass goes on with the next call. 1 when egress answered and the answer was applied."""
    if c["task"] == "image" and (account != "chatgpt-web" or not _chat_image(c)):
        async with hub.db.tx(await hub.companies.ids()) as tx:
            await _skip_web(tx, hub, c, "chat_only")
        return 0
    try:
        files = await _web_files(hub, c)
        if files is None:
            answer: dict[str, Any] = {
                "ok": False,
                "error": "file_missing",
                "detail": "a file of the call is gone or not a file of its company",
            }
        else:
            extra: dict[str, Any] = {"files": files} if files else {}
            if int(c.get("images") or 1) > 1:
                extra["limit"] = int(c["images"])  # (the slides task asks again until it has them)
            if int(c.get("attempt") or 1) > 1:
                extra["reload"] = True
            answer = await egress.web(
                account=account,
                # ⟨2026-11-15⟩ an image with pictures attached (a cover pack) is ChatGPT's `cover`
                # task, the one whose recipe attaches files; ⟨2026-11-17⟩ a set of pictures in one
                # chat its `slides` task (with or without references)
                task=web_task(c, bool(files)),
                prompt=(c["input_md"] or "")[:WEB_PROMPT_LIMIT],
                timeout_s=c["timeout_s"],
                **extra,
            )
        await apply_web(hub, c, account, answer)
        return 1
    except Exception:
        log.exception(
            "a substitute web job failed in the worker",
            extra={"call": str(c["id"]), "player": c["player"]},
        )
    try:
        async with hub.db.tx(await hub.companies.ids()) as tx:
            if _chat_image(c):
                await _wait_for_chat(tx, c, "worker_error")
            else:
                await _end_safely(tx, hub, c["id"], "failed", "worker_error")
    except Exception:
        log.exception(
            "a failed substitute web job could not be ended", extra={"call": str(c["id"])}
        )
    return 0


async def _web_lost(tx: Tx, hub: Any) -> int:
    """Web calls whose pass died with them (as claim() does for the CLI): failed with
    `timeout`, their creative failed, and whatever waits on them told (_applied)."""
    rows = await tx.all(
        """SELECT * FROM substitutes.calls WHERE via = 'web' AND state = 'running'
             AND claimed_at < now() - make_interval(secs => timeout_s + :g)
           FOR UPDATE SKIP LOCKED""",
        g=WEB_STALE_GRACE_S,
    )
    for c in rows:
        if _chat_image(c):
            await _wait_for_chat(tx, c, "timeout")
            continue
        failed = await tx.one(
            """UPDATE substitutes.calls SET state = 'failed', state_reason = 'timeout',
                   finished_at = now(), input_md = NULL WHERE id = :id RETURNING *""",
            id=c["id"],
        )
        if c["purpose_kind"] == "creative":
            await tx.exec(
                """UPDATE substitutes.creatives SET state = 'failed', review_md = :why, updated_at = now()
                   WHERE ref = :ref""",
                why="not made: timeout",
                ref=c["purpose_ref"],
            )
        log.warning("web call lost its pass", extra={"call": str(c["id"]), "player": c["player"]})
        await _applied(tx, hub, failed)
    return len(rows)


MIME_EXT = {"image/png": "png", "image/jpeg": "jpg", "image/webp": "webp", "image/gif": "gif",
            "video/mp4": "mp4", "text/plain": "txt", "application/pdf": "pdf"}  # fmt: skip


async def _web_files(hub: Any, c: dict[str, Any]) -> list[dict[str, str]] | None:
    """The call's files as egress takes them (named, base64; contract §27.2 animate: the
    picked image goes with its prompt), or None when one is gone or not a file of the call's
    company (never sent without it: an answer "about the attached file" from the text alone)."""
    ids = [str(f) for f in c.get("file_ids") or []]
    if not ids:
        return []
    async with hub.db.tx([c["company_id"]]) as tx:
        rows = await tx.all(
            """SELECT id, name, mime, storage_key FROM files.files
               WHERE id = ANY(CAST(:ids AS uuid[])) AND company_id = :co""",
            ids=ids,
            co=c["company_id"],
        )
    found = {str(r["id"]): r for r in rows}
    out: list[dict[str, str]] = []
    for fid in ids:
        row = found.get(fid)
        if row is None:
            return None
        try:
            data: bytes = await hub.storage.get(str(row["storage_key"]))
        except OSError:  # its bytes are gone (a sealed disposal)
            return None
        name = Path(str(row["name"] or "file")).name[:100] or "file"
        ext = MIME_EXT.get(str(row["mime"] or ""))
        if ext and not name.lower().endswith(f".{ext}"):
            name = f"{name}.{ext}"  # the profile browser types an attached file by its name
        out.append({"name": name, "b64": base64.b64encode(data).decode()})
    return out


async def _skip_web(tx: Tx, hub: Any, c: dict[str, Any], reason: str) -> None:
    """⟨2026-11-11⟩ skipped, and delivered like every other end (`_applied`)."""
    await _end_safely(
        tx, hub, c["id"], "skipped", reason, why=f"not made: the browser profile is {reason}"
    )


async def apply_web(hub: Any, c: dict[str, Any], account: str, answer: dict[str, Any]) -> None:
    """One web job's answer from egress (the interface file)."""
    from hq_api.domain import creative_overlay

    ok = bool(answer.get("ok"))
    error = str(answer.get("error") or "")
    # ⟨2026-11-17⟩ a set of slides brings every picture (`files`, in order); else the one `file`
    got = [f for f in answer.get("files") or [] if isinstance(f, dict)][:SLIDES_MAX]
    if not got and isinstance(answer.get("file"), dict):
        got = [answer["file"]]
    receipt = chat_receipt(account, answer) if _chat_image(c) else None
    if ok and _chat_image(c) and (not receipt or not got or any(
        item.get("mime") not in {"image/png", "image/jpeg", "image/webp"} for item in got
    )):
        ok, error = False, "chat_unverified"
    made: list[tuple[bytes, str]] = []
    stored: list[tuple[UUID, UUID | None]] = []
    if ok:
        try:
            made = [
                (base64.b64decode(str(f.get("b64") or ""), validate=True),
                 str(f.get("name") or "result"))
                for f in got
            ]  # fmt: skip
        except ValueError:
            ok, error = False, "recipe_failed"
    creative = None
    if ok and made and c["purpose_kind"] == "creative":
        async with hub.db.tx(await hub.companies.ids()) as tx:
            creative = await tx.first(CREATIVE_SQL + " WHERE r.ref = :ref", ref=c["purpose_ref"])
        if creative is not None:
            refused = ""
            for data, name in made:
                try:
                    stored.append(await creative_overlay.store_result(hub, creative, data, name))
                except creative_overlay.Refused as exc:
                    # one slide the hub refuses leaves the rest of the set (the session sees
                    # the gap and asks for that one again); the only picture refused fails it
                    refused = refused or f"refused: {exc}"[:120]
                    log.warning(
                        "a made picture was refused", extra={"call": str(c["id"]), "name": name}
                    )
            if not stored:
                ok, error = False, refused or "recipe_failed"
    async with hub.db.tx(await hub.companies.ids()) as tx:
        # ⟨2026-11-11⟩ the call first (the order finish and the reaper lock in): an answer
        # that comes after the reaper ended the call changes nothing
        now_state = await tx.scalar(
            "SELECT state FROM substitutes.calls WHERE id = :id"
            " AND (task <> 'image' OR claimed_at IS NOT DISTINCT FROM :started) FOR UPDATE",
            id=c["id"], started=c.get("claimed_at")
        )
        if now_state != "running":
            log.info(
                "a substitute web answer came after its call ended",
                extra={"call": str(c["id"]), "state": now_state, "ok": ok},
            )
            return
        p = await _player(tx, c["player"], lock=True)
        if ok:
            # ⟨2026-11-24⟩ an answer the recipe made shows the recipe works: a failure's hold ends
            # here (on 11-24 two slow images held ChatGPT 6 hours while the calls queued before the
            # hold all came back made, and no cover could be asked for). A limit's hold stays.
            await tx.exec(
                """UPDATE substitutes.players SET web_last_ok_at = now(), web_last_failure = NULL,
                       web_error_until = CASE WHEN web_last_failure = 'limited'
                                              THEN web_error_until END,
                       recipe_version = COALESCE(:v, recipe_version), updated_at = now() WHERE id = :id""",
                v=str(answer.get("recipe_version") or "")[:40] or None,
                id=p["id"],
            )
            body = DoneIn(
                ok=True,
                text_md=cut_residue(answer.get("text_md")),  # ⟨1.11⟩ §29.7 the page's residue
                usage={
                    "input_tokens": len(c["input_md"] or "") // 4,
                    "output_tokens": len(str(answer.get("text_md") or "")) // 4,
                    "estimated": True,
                },
            )
            await finish(tx, hub, c["id"], body, via="web")
            if stored and creative is not None:
                await tx.exec(
                    """UPDATE substitutes.creatives SET state = 'review', file_ids = CAST(:o AS uuid[]),
                           composed_file_id = :c, source = CAST(:s AS jsonb), updated_at = now()
                       WHERE id = :id""",
                    o=[str(original) for original, _ in stored],
                    c=stored[0][1],
                    s=json.dumps({**source({**c, "finished_at": datetime.now(UTC)}), **(receipt or {})}),
                    id=creative["id"],
                )
                holding = await hub.companies.holding()
                await events.emit(
                    tx, holding.code, "creative.updated", creative["ref"], {"state": "review"}
                )
            return
        if _chat_image(c) and error in {"busy", "timeout", "off", "chat_unverified", "recipe_failed"}:
            await _wait_for_chat(tx, c, error)
            return
        if error == "quota":
            await _quota_wait(tx, hub, c, p, answer)
            return
        await tx.exec(
            "UPDATE substitutes.players SET web_last_failure = :f, updated_at = now() WHERE id = :id",
            f=(f"{error}: {answer.get('step') or ''}".strip(": "))[:300],
            id=p["id"],
        )
        if error == "expired":
            await web_expired(tx, hub, p)
            await _skip_web(tx, hub, c, "expired")
            # Its other waiting web calls are skipped too (never sent elsewhere).
            for other in await tx.all(
                """SELECT * FROM substitutes.calls WHERE player = :p AND via = 'web'
                   AND state = 'queued' FOR UPDATE SKIP LOCKED""",
                p=c["player"],
            ):
                await _skip_web(tx, hub, other, "expired")
            return
        if error == "off":
            # ⟨2026-11-11⟩ the profile browser is not running, or egress did not answer: a
            # failure its caller hears (never a silent skip), and a short hold on the player's web
            # path, so the next calls are refused at once instead of each failing a minute later;
            # its other waiting web calls end now with the same reason
            await tx.exec(
                """UPDATE substitutes.players SET web_error_until = now() + :hold,
                       web_last_failure = :f, updated_at = now() WHERE id = :id""",
                hold=BROWSER_HOLD,
                f=f"off: {scrub(str(answer.get('detail') or 'egress did not answer'))}"[:300],
                id=p["id"],
            )
            why = "not made: the hub's browser was not available"
            await _end_safely(tx, hub, c["id"], "failed", "browser_unavailable", why=why)
            for other in await tx.all(
                """SELECT id FROM substitutes.calls WHERE player = :p AND via = 'web'
                   AND state = 'queued' AND task <> 'image' ORDER BY created_at FOR UPDATE SKIP LOCKED""",
                p=c["player"],
            ):
                await _end_safely(tx, hub, other["id"], "failed", "browser_unavailable", why=why)
            return
        if error == "recipe_failed" and int(c.get("attempt") or 1) < 2:
            # ⟨1.10⟩ §28.4 once more, the profile's page reloaded (the next pass)
            await tx.exec(
                """UPDATE substitutes.calls SET state = 'queued', attempt = attempt + 1,
                       claimed_at = NULL, queued_at = now(), state_reason = :r WHERE id = :id""",
                r=f"recipe_failed: {answer.get('step') or '?'}; retrying with the page reloaded"[
                    :300
                ],
                id=c["id"],
            )
            if c["purpose_kind"] == "council":
                from hq_api.domain import players

                await players.on_call(tx, hub, {**c, "state": "queued", "attempt": 2})
            return
        shot = None
        if error == "recipe_failed":
            shot = await _store_screenshot(tx, hub, c, answer.get("screenshot"))
        # ⟨2026-12-03⟩ the site ANSWERED but sent no picture (Gemini's «I encountered an error … try again»
        # on covers with the owner's photos): that call's own refusal, not a broken recipe; no 6 h hold
        # of the whole player (12-03: two refused covers held every Gemini picture for 12 h)
        no_picture = str(answer.get("step") or "").split(":")[-1] in (
            "download_image",
            "download_images",
        )
        if error == "recipe_failed" and not no_picture:
            # out of the next councils until the recipe is looked at (§28.4)
            await tx.exec(
                """UPDATE substitutes.players SET web_error_until = now() + :hold, updated_at = now()
                   WHERE id = :id""",
                hold=SET_ERROR_HOLD if int(c.get("images") or 1) > 1 else WEB_ERROR_HOLD,
                id=p["id"],
            )
        failed = await tx.one(
            """UPDATE substitutes.calls SET state = 'failed', state_reason = :r, finished_at = now(),
                   input_md = NULL, result = CAST(:res AS jsonb) WHERE id = :id RETURNING *""",
            r=(f"{error}: {answer.get('step') or ''}".strip(": ") if error else "failed")[:300],
            res=json.dumps(
                {
                    "screenshot_file": str(shot),
                    "detail": scrub(str(answer.get("detail") or ""))[:300],
                }
            )
            if shot
            else None,  # SQL NULL, never a JSON null (calls_result_check)
            id=c["id"],
        )
        if c["purpose_kind"] == "creative":
            await tx.exec(
                """UPDATE substitutes.creatives SET state = 'failed', review_md = :why, updated_at = now()
                   WHERE ref = :ref""",
                why=f"not made: {error or 'failed'}",
                ref=c["purpose_ref"],
            )
        if error == "recipe_failed" and c.get("task") != "image":
            await recipe_fallback(tx, hub, c, account, answer, shot)
        await _applied(tx, hub, failed)


async def _quota_wait(
    tx: Tx, hub: Any, c: dict[str, Any], p: dict[str, Any], answer: dict[str, Any]
) -> None:
    """⟨2026-12-05⟩ The site said its OWN usage limit is reached (egress `quota`; ChatGPT's daily image
    limit of 12-04, whose calls failed one by one as `recipe_failed: 7:wait` until the reset): the player
    is held `limited` until the end it said (quota_until), and the call goes back to its queue, not failed
    and not retried (its attempt stays): it runs after the hold, as do the player's other queued web calls.
    Their queue clock (queued_at) starts at the hold's end, so the reaper does not end them `not_claimed`
    while they wait. New calls meanwhile are `limited` (_skip_reason), as for any held player."""
    now = datetime.now(UTC)
    until = quota_until(answer.get("retry_at"), now)
    said = scrub(str(answer.get("detail") or "the site's usage limit"))
    await tx.exec(
        """UPDATE substitutes.players SET web_error_until = :u, web_last_failure = 'limited',
               updated_at = now() WHERE id = :id""",
        u=until,
        id=p["id"],
    )
    reason = f"quota: the site's usage limit, waits until {until.strftime('%Y-%m-%d %H:%M')}Z"
    await tx.exec(
        """UPDATE substitutes.calls SET state = 'queued', claimed_at = NULL, queued_at = :u,
               state_reason = :r WHERE id = :id""",
        u=until,
        r=reason[:300],
        id=c["id"],
    )
    await tx.exec(
        """UPDATE substitutes.calls SET queued_at = :u
           WHERE player = :p AND via = 'web' AND state = 'queued' AND id <> :id
             AND COALESCE(queued_at, created_at) < :u""",
        u=until,
        p=c["player"],
        id=c["id"],
    )
    log.warning(
        "a substitute player's own usage limit: its calls wait",
        extra={"call": str(c["id"]), "player": c["player"], "until": until.isoformat(),
               "said": said[:200]},
    )  # fmt: skip
    if c["purpose_kind"] == "council":
        from hq_api.domain import players

        await players.on_call(tx, hub, {**c, "state": "queued"})
    holding = await hub.companies.holding()
    await events.emit(
        tx,
        holding.code,
        "substitute.updated",
        c["player"],
        {"seat": c["seat"], "call": str(c["id"]), "state": "queued", "reason": "limited"},
    )


async def web_expired(tx: Tx, hub: Any, p: dict[str, Any]) -> None:
    """A signed-out or expired profile: its seats are skipped from now on and
    the head of AI operations gets ONE `report` notice to sign in again (never an
    automatic sign-in)."""
    if p["web_state"] == "expired":
        return
    await tx.exec(
        "UPDATE substitutes.players SET web_state = 'expired', updated_at = now() WHERE id = :id",
        id=p["id"],
    )
    holding = await hub.companies.holding()
    await notify.raise_notification(
        tx,
        company_id=holding.id,
        company_code=holding.code,
        level="report",
        title_fa=f"ورود مرورگر {p['web_account']} منقضی شده",
        body_fa="جایگاه‌های وب این بازیکن رد میشوند تا ورود دوباره انجام شود.",
        link_kind="substitute",
        link_ref=p["player"],
        domain="infra",  # the head of AI operations' (2026-11-06)
        routed_to=await routing.aiops_head(tx),
    )


SCREENSHOT_MIME = ("image/png", "image/jpeg", "image/webp")
SCREENSHOT_BYTES = 2 * 1024 * 1024


async def _store_screenshot(tx: Tx, hub: Any, c: dict[str, Any], shot: Any) -> UUID | None:
    """⟨1.10⟩ §28.4 the page as the failed step left it (egress takes it only
    on recipe_failed), filed on the holding for the overseer and the SRE."""
    if not isinstance(shot, dict) or shot.get("mime") not in SCREENSHOT_MIME:
        return None
    try:
        data = base64.b64decode(str(shot.get("b64") or ""), validate=True)
    except ValueError:
        return None
    if not data or len(data) > SCREENSHOT_BYTES:
        return None
    holding = await hub.companies.holding()
    key, sha = await hub.storage.put(data)
    fid: UUID = await tx.scalar(
        """INSERT INTO files.files (company_id, name, mime, size, sha256, storage_key,
               created_by_kind, created_by_code)
           VALUES (:co, :name, :mime, :size, :sha, :key, 'service', 'substitutes') RETURNING id""",
        co=holding.id,
        name=f"recipe-{c['player']}-{str(c['id'])[:8]}.{str(shot['mime']).split('/')[1]}",
        mime=shot["mime"],
        size=len(data),
        sha=sha,
        key=key,
    )
    return fid


async def recipe_fallback(
    tx: Tx,
    hub: Any,
    c: dict[str, Any],
    account: str,
    answer: dict[str, Any],
    screenshot: UUID | None = None,
) -> dict[str, Any] | None:
    """A recipe broken by a site change: ONE Claude run finishes the same job
    with web.browse on that account (screenshots; never a secret) and writes
    the recipe fix as a reviewed change. It goes to the hub's platform SRE;
    with nobody in that seat there is no fallback (the call stays failed)."""
    from hq_api.domain import work as W

    sre = await tx.first(
        """SELECT e.code, e.company_id FROM core.employees e JOIN core.companies c ON c.id = e.company_id
           WHERE c.kind = 'holding' AND e.role = 'hub_platform_sre' AND e.status = 'active' LIMIT 1"""
    )
    if sre is None:
        return None
    holding = await hub.companies.holding()
    return await W.create(
        tx,
        SERVICE,
        company_id=holding.id,
        company_code=holding.code,
        title=f"دستور مرورگر {account} شکست: کار را تمام کن و اصلاح را پیشنهاد بده"[:300],
        brief=(
            f"The reviewed recipe infra/egress/recipes/{account}.yaml failed at step "
            f"{str(answer.get('step') or '?')[:80]} (the site changed). Finish the same job with "
            f"web.browse on the service account {account} (screenshots only; never read or copy a "
            "cookie or a secret), then propose the recipe fix as a reviewed change (a work note with "
            "the new steps)."
            + (
                f" The page as the failed step left it: files.read {screenshot} (a screenshot)."
                if screenshot
                else ""
            )
            + " The job (masked prompt):\n"
            + (c["input_md"] or "")[:4000]
        ),
        kind="one_off",
        priority="P3",
        assignee_code=sre["code"],
    )


# ------------------------------------------------------------- code review --
async def queue_code_review(
    tx: Tx,
    hub: Any,
    who: Principal,
    *,
    company_id: UUID,
    repo: str,
    head_sha: str,
    diff_md: str,
    purpose: tuple[str, str] | None = None,
) -> dict[str, Any]:
    """A second review of a change (a deploy card's PR, a founding's audit, a
    workshop diff): never approves or blocks; its findings wait for the CTO's
    or QC's check before any of them reaches a card's risk note."""
    prompt = (
        "Review this change as a second reviewer. The repository is your read-only working "
        "directory at the commit under review. Answer with ONE JSON object: "
        '{"findings": [{"path", "line", "severity": "low|medium|high|critical", "title_fa", '
        '"detail_md"}]}.\n\n' + diff_md[:150_000]
    )
    return await seat_call(
        tx,
        hub,
        who,
        seat="code_review",
        input_md=prompt,
        company_id=company_id,
        purpose=purpose,
        checkout={"repo": repo, "head_sha": head_sha},
    )


def parse_findings(text: str) -> list[dict[str, Any]]:
    m = re.search(r"\{.*\}", text or "", re.S)
    if not m:
        return []
    try:
        raw = json.loads(m.group(0))
    except ValueError:
        return []
    rows = raw.get("findings") if isinstance(raw, dict) else None
    return (
        [_finding(f) for f in rows[:200] if isinstance(f, dict)] if isinstance(rows, list) else []
    )


def second_review_of(c: dict[str, Any] | None) -> dict[str, Any] | None:
    """`deploy.second_review` of a card's latest code_review call (pure; the
    card's payload never changes, so the card reads it from the call)."""
    if c is None or c.get("state") != "done":
        return None
    res = c.get("result") or {}
    if isinstance(res, str):
        res = json.loads(res)
    findings = res.get("findings") or parse_findings(str(res.get("text_md") or ""))
    verified = sum(1 for f in findings if f.get("verified") is True)
    return {"player": c["player"], "model": c["model"], "findings": findings, "verified": verified}


async def second_review(tx: Tx, decision_ref: str) -> dict[str, Any] | None:
    """`deploy.second_review` as the card shows it (contract §21.13)."""
    c = await tx.first(
        """SELECT * FROM substitutes.calls WHERE purpose_kind = 'decision' AND purpose_ref = :r
             AND seat = 'code_review' ORDER BY created_at DESC LIMIT 1""",
        r=decision_ref,
    )
    return second_review_of(c)


def deploy_diff_md(diff: dict[str, Any]) -> str:
    """A deploy card's diff (prompt 12 §7, already masked) as the review's text."""
    out = [
        f"base {diff.get('base_sha')} -> head {diff.get('head_sha')}: {diff.get('total_files')} files, "
        f"+{diff.get('total_additions')} -{diff.get('total_deletions')}"
        + (" (truncated)" if diff.get("truncated") else "")
    ]
    for f in diff.get("files") or []:
        out.append(f"diff --git a/{f.get('path')} b/{f.get('path')} ({f.get('status')})")
        if f.get("binary"):
            out.append("(binary file, no patch)")
        elif f.get("patch") is None:
            out.append("(patch left out: the card's size bound)")
        else:
            out.append(str(f["patch"]))
    return "\n".join(out)


async def review_deploy(tx: Tx, hub: Any, d: dict[str, Any]) -> dict[str, Any] | None:
    """Prompt 12 §7 x §9.1: a new deploy card with the real diff gets its
    second code review (seat code_review), by code. It never approves or
    blocks; nothing reaches the card's risk note unverified. None when the
    card has no diff (no_access, too large): there is nothing to review."""
    payload = d.get("payload") or {}
    diff = payload.get("diff")
    if d.get("kind") != "deploy" or not isinstance(diff, dict) or not diff.get("files"):
        return None
    return await queue_code_review(
        tx,
        hub,
        DEPLOY_REVIEW,
        company_id=d["company_id"],
        repo=str(payload["repo"]),
        head_sha=str(payload["head_sha"]),
        diff_md=deploy_diff_md(diff),
        purpose=("decision", str(d["ref"])),
    )


# ------------------------------------------------------------ cross-check --
CROSS_CHECK = Principal(kind="service", code="claims-rules", role="service")
DEPLOY_REVIEW = Principal(kind="service", code="deploy-review", role="service")
CROSS_VERDICTS = ("confirmed", "refuted", "unverifiable")
CROSS_PROMPT = (
    "Check this one claim as a second, independent checker. Decide only from what is given here "
    "and what you know for sure; say unverifiable otherwise. Answer with ONE JSON object: "
    '{{"verdict": "confirmed|refuted|unverifiable", "reason_md": "<= 600 characters"}}.\n\n'
    "Claim: {claim}\nIn the deliverable: {title}\nIts summary: {summary}"
)
RETURN_TOKENS = 40_000


async def queue_cross_check(tx: Tx, hub: Any, claim: dict[str, Any]) -> dict[str, Any] | None:
    """A sampled claim's second check (seat overseer_cross_check, contract
    §21.13), queued by code when the claim is recorded in a sample protocol
    (`protocol` set): the masked claim and its deliverable's title and summary,
    never the checker's verdict or notes. Once per deliverable and claim text,
    so a claim the overseer decides again is not checked again. None when the
    input may not reach a substitute (personal data, a secret)."""
    dl = await tx.first(
        "SELECT title, summary FROM cartable.deliverables WHERE id = :id",
        id=claim["deliverable_id"],
    )
    title = str((dl or {}).get("title") or "")
    summary = str((dl or {}).get("summary") or "")[:4000]
    if summary and await guard(tx, hub, "overseer_cross_check", summary) is not None:
        summary = ""  # the claim alone rather than a deliverable's personal data
    text = CROSS_PROMPT.format(claim=claim["claim_md"], title=title, summary=summary or "-")
    if await guard(tx, hub, "overseer_cross_check", text) is not None:
        return None
    if await tx.scalar(
        """SELECT 1 FROM substitutes.calls s JOIN quality.claims q ON q.ref = s.purpose_ref
           WHERE s.seat = 'overseer_cross_check' AND s.purpose_kind = 'claim'
             AND q.deliverable_id = :dl AND q.claim_md = :claim AND q.id <> :id LIMIT 1""",
        dl=claim["deliverable_id"],
        claim=claim["claim_md"],
        id=claim["id"],
    ):
        return None
    return await seat_call(
        tx,
        hub,
        CROSS_CHECK,
        seat="overseer_cross_check",
        input_md=text,
        company_id=claim["company_id"],
        purpose=("claim", str(claim["ref"])),
    )


def cross_verdict(text: str) -> tuple[str | None, str]:
    """(verdict, reason) of a cross-check's answer; (None, "") when it gave none."""
    m = re.search(r"\{.*\}", text or "", re.S)
    if not m:
        return None, ""
    try:
        raw = json.loads(m.group(0))
    except ValueError:
        return None, ""
    if not isinstance(raw, dict) or raw.get("verdict") not in CROSS_VERDICTS:
        return None, ""
    return str(raw["verdict"]), scrub(str(raw.get("reason_md") or ""))[:600]


async def apply_cross_check(tx: Tx, hub: Any, call: dict[str, Any]) -> None:
    """A finished cross-check. When its verdict differs from the recorded one,
    the claim goes back to the overseer as a work item (look again, decide on
    evidence you can cite). It never decides the claim: no quality.claims row
    and no claim.verdict come from it; an agreeing or empty answer only stays
    on the call."""
    from hq_api.domain import work as W

    if call["state"] != "done" or call["delivered_at"] is not None:
        return
    claim = await tx.first(
        """SELECT q.*, c.code AS company FROM quality.claims q JOIN core.companies c ON c.id = q.company_id
           WHERE q.ref = :r""",
        r=call["purpose_ref"],
    )
    verdict, reason = cross_verdict(str((call["result"] or {}).get("text_md") or ""))
    if claim is None or verdict is None or verdict == claim["verdict"]:
        return
    overseer = await tx.first(
        """SELECT e.code, e.company_id, c.code AS company FROM core.employees e
           JOIN core.companies c ON c.id = e.company_id
           WHERE e.kind = 'overseer' AND e.status = 'active' AND c.kind = 'holding'
           ORDER BY e.created_at LIMIT 1"""
    )
    if overseer is None:
        log.info("cross-check disagrees but no overseer is seated", extra={"claim": claim["ref"]})
        return
    brief = (
        f"A cross-check disagrees with claim {claim['ref']} of deliverable {claim['deliverable_ref']} "
        f"({claim['company']}, by {claim['employee_code'] or '-'}): recorded {claim['verdict']} by "
        f"{claim['checked_by_code']}, the cross-check says {verdict}. Source: {json.dumps(source(call))}. "
        "It is a second pair of eyes, never evidence and never a verdict: look again and decide on "
        "evidence you can cite; record claim.verdict only from your own check.\n\n"
        f"Claim: {claim['claim_md']}\nThe cross-check's reason: {reason or '-'}"
    )
    w = await W.create(
        tx,
        SERVICE,
        company_id=overseer["company_id"],
        company_code=overseer["company"],
        title=f"بازبینی دوباره‌ی ادعای {claim['ref']}"[:300],
        brief=brief,
        kind="one_off",
        priority="P2",
        assignee_code=overseer["code"],
        budget=W.BudgetIn(tokens=RETURN_TOKENS),
    )
    await tx.exec(
        "UPDATE substitutes.calls SET delivered_at = now(), reply_work_id = :w WHERE id = :id",
        w=w["id"],
        id=call["id"],
    )
    await audit.record(
        tx,
        audit.SYSTEM,
        company_id=claim["company_id"],
        action="claim.returned",
        action_class="A1",
        target_kind="claim",
        target_ref=claim["ref"],
        summary=f"cross-check {verdict} vs {claim['verdict']}: back to {overseer['code']}",
    )
