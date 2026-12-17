"""The agent runtime (prompt 05 §2): one run of one employee for one trigger.

A run is a record first (agents.runs, state queued, written by the triggers of
migration 0008). Then:

  claim     queued -> running, at most one running run per employee; refused
            (with an audit row) when there is no charter, the employee is not
            active, the company or the holding is locked, the day's real-model
            cap is spent, or the work's budget is used up. Caps of the run:
            steps from the charter, tokens = min(charter, the work's budget
            left, the recurring escrow's cap). Model and effort: the charter's
            default sits above the holding-wide default; any company,
            department, role or employee assignment overrides it (§1.13).
  execute   step by step, all in one activity, so the conversation never
            leaves memory (Temporal history keeps no prompt, no output, no
            payload): lock and budget checked before every step; one model call
            through llm-router with the step JSON schema; actions through the
            Tool Gateway with the run's own hqa1 token (minted here, never
            stored); the step recorded (Persian summary + tool metadata);
            usage booked on the run and the work. Out of steps or tokens before
            `done`: a partial deliverable (when the role may deliver), else failed.
            The advisor (and every reply to the owner) is streamed live.
  finish    done | failed | refused, the employee back to sleep, run.finished.
"""

from __future__ import annotations

import asyncio
import base64
import contextlib
import dataclasses
import json
import logging
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy.exc import DBAPIError

from hq_api import audit, events
from hq_api.agents import protocol as P
from hq_api.agents.clients import (
    GATEWAY_TIMEOUT_S,
    ROUTER_MARGIN_S,
    Gateway,
    LivePush,
    ModelCall,
    Router,
)
from hq_api.db import Tx
from hq_api.domain import academy as AC
from hq_api.domain import charter as CH
from hq_api.domain import decisions as D
from hq_api.domain import departments as DM
from hq_api.domain import files as F
from hq_api.domain import meeting_flow as MF
from hq_api.domain import order_report as OR
from hq_api.domain import oversight as O
from hq_api.domain import role_drafts as RD
from hq_api.domain import self_work as SW
from hq_api.domain import session_activity as SA
from hq_api.domain import skills as SK
from hq_api.domain import work as W
from hq_api.errors import sqlstate_of
from hq_api.hub import Hub
from hq_api.routes.messages import LINK_TABLES
from hq_api.security import agent_tokens
from hq_api.worker.jalali import jalali_long
from hq_common import oversight_share
from hq_common.charters import Charter
from hq_common.redact import redact_async, scrub, scrub_async

log = logging.getLogger("hq_api.agents.runner")


async def masked_json(value: Any) -> str:
    """A record for the prompt, masked as a value (strings, dict keys, values
    under secret keys) BEFORE it becomes JSON text: dumped first, a secret at
    the start of a line would sit behind a "\\n" escape (prompt 5.1 review)."""
    plain = json.loads(json.dumps(value, ensure_ascii=False, default=str))
    return json.dumps(await redact_async(plain), ensure_ascii=False)


IMAGE_TOKENS = 1_600  # Anthropic's rough figure for one image of up to ~1568 px
MAX_IMAGES = 20  # per request (the router's limit), so per run


def viewed_images(results: list[dict[str, Any]]) -> list[UUID]:
    """The images files.read asked to show (the gateway checked the tenant; the
    runner reads them again under its own scope)."""
    out: list[UUID] = []
    for r in results:
        if r.get("tool") != "files.read" or r.get("outcome") != "ok":
            continue
        view = (r.get("result") or {}).get("view") or {}
        for raw in view.get("image_file_ids") or []:
            with contextlib.suppress(ValueError, TypeError):
                out.append(UUID(str(raw)))
    return out


def prompt_tokens(system: str, messages: list[dict[str, Any]]) -> int:
    """A cautious estimate of a prompt's tokens (about four characters each,
    plus a fixed amount per image block)."""
    chars, images = len(system), 0
    for m in messages:
        content = m["content"]
        if isinstance(content, str):
            chars += len(content)
            continue
        for block in content:
            if block.get("type") == "image":
                images += 1
            else:
                chars += len(block.get("text") or "")
    return chars // 4 + images * IMAGE_TOKENS


def meeting_tools(lib: Any, charter: Charter, tool: str | None) -> tuple[str, ...]:
    """A meeting turn's tools: its slot's meeting tool and the role's A0 reads
    (described in one line each: the turn's tool alone in full)."""
    reads = tuple(
        t for t in charter.tools if lib is not None and t in lib.tools and lib.tools[t].cls == "A0"
    )
    return ((tool,) if tool and tool in charter.tools else ()) + reads


FINAL = ("done", "failed", "refused")
CONTEXT_CHARS = 24_000
WAKE_CHARS = 4_000  # the hub's idle-wake instruction, at the top of the context
CAPS_CHARS = 12_000  # the capability brief and the holding map, never cut by the work's own context
# ⟨2026-11-07⟩ W9 E: the runs that are not work for a person carry the lean brief (`technical`
# and whom to hand things to), never the players, the company profile or the holding map:
# an `alert` (an event work a service made: an ops alert, a watcher's protocol run, the weekly
# review, a digest, a technical summary), a `schedule` (a recurring work's occurrence, the CEO's
# daily report) and any run of a system role (the archivist, the librarian, the secretary).
LEAN_TRIGGERS = ("alert", "schedule")


DECIDE_PREFIX = "تصمیم درباره‌ی "  # hiring.DECIDE_TITLE's start: a card's decide item
# ⟨2026-11-08⟩ audit B5: a call's tokens as every cap counts them (work.effective_tokens in SQL)
EFFECTIVE_SQL = (
    "COALESCE(input_tokens, 0) + COALESCE(output_tokens, 0) + COALESCE(cache_write_tokens, 0)"
    f" + round(COALESCE(cache_read_tokens, 0) * {W.CACHE_READ_SHARE})"
)


def caps_scope(trigger: str, charter_kind: str) -> str:
    """`full` for a person's work, a message or a talk; `lean` for a watcher's run."""
    return "lean" if trigger in LEAN_TRIGGERS or charter_kind == "system" else "full"


THREAD_MESSAGES = 12
# The router's task class of a run comes from the charter's KIND (data in
# agents/roles), never from a role name (contract hard rule 1).
TASK_CLASS_OF_KIND = {"advisor": "advisor"}
ALERT_TASK = "ops_alert"
# ⟨1.5⟩ the classes work.run_meta may name (prompt 12 §15, contract §21.0).
RUN_TASK_CLASSES = frozenset(
    {
        "advisor_memo",
        "advisor_proactive",
        "advisor_review",
        "ask_hub",
        "ceo_letter",
        "hr_eval",
        "dceo_predict",
        "dceo_principles",
        # ⟨1.6⟩ the media studio's steps (prompt 13 §2)
        "media_script",
        "media_direction",
        "media_motion",
        "media_review",
        "ui_design",
        # ⟨1.6⟩ prompt 13 §3: a case's work, a reply's reading (legal.wake)
        "legal_case",
        "legal_email",
        # ⟨1.7⟩ prompt 14: the archivist's work
        "archive",
    }
)
# ⟨1.6⟩ a role's own class when nothing more specific names one.
TASK_CLASS_OF_ROLE = {"legal_counsel": "legal_case", "archivist": "archive"}
HEARTBEAT_EVERY_S = 20.0  # the run activity's heartbeat_timeout is 3 minutes
MIN_OUTPUT_TOKENS = 256  # a step needs at least this much room to answer at all
LIVE_SCRUB_CHARS = 6_000  # a live delta shows 4,000; a little more is masked for context
# ⟨2026-11-11⟩ audit E(b): an agent never claims what a refused action did not do. Within a step,
# once an action came back not ok, what tells the owner a thing is done (ticking the plan, a
# message, a deliverable) is not run; the run gets one more step that lists what did not happen.
SKIPPED = "skipped_after_failure"
CLAIM_TOOLS = ("order.progress", "deliver", "errand.finish")
MAX_STEPS = 50  # agents.steps.n and agents.runs.steps_cap stop at 50
# ⟨2026-11-13⟩ F-0018 P5: a part of an open session (a colleague's or another company's work under
# an owner's order) that reached its per-run cap goes on in its own next run, which reads what this
# one did (LAST_RUN_FA); the session's holder is not woken to issue it again from scratch (IG's
# W-000413 → 414 and W-000415 → 416 each began again from nothing). At most CAPPED_RUNS_MAX such
# runs in a row; after that the holder is woken and decides, as before.
CAPPED_REASON = "capped:"
CAPPED_RUNS_MAX = 2
LAST_RUN_CHARS = 3_000
CAPPED_IN_A_ROW_SQL = """
SELECT count(*) FROM agents.runs r
WHERE r.work_id = :w AND r.id <> :run AND r.trigger = 'work' AND r.state = 'done' AND r.partial
  AND r.queued_at > COALESCE(
      (SELECT max(x.queued_at) FROM agents.runs x
        WHERE x.work_id = :w AND x.id <> :run AND x.trigger = 'work' AND x.state = 'done'
          AND NOT x.partial AND x.steps > 0),
      '-infinity')
"""
GOES_ON_FA = (
    "\n\nاجرای بعدی همین کار در صف است و از همین‌جا ادامه میدهد؛ کار تازه‌ای برایش لازم نیست."
)
LAST_RUN_FA = (
    "# Your last run of this work stopped at its cap ({code}); go on from where it stopped\n"
    "What it did is below. Do not do it again: check only what you need, then do what is left."
)
# The gateway's answers when an action waits for the owner: an A3 action (with a ref, the card it
# raised), and a server job or a hub op that waits for his seal (`awaiting_seal`, the card's ref).
# Not a refusal, and never to be called again: a second call is a second card, and sealing both
# would run a destructive command twice.
DECISION = "a3_requires_decision"
AWAITING_SEAL = "awaiting_seal"
WAITS_FOR_OWNER = (DECISION, AWAITING_SEAL)


def claims(tool: str) -> bool:
    """A tool whose call tells the owner (or the requester) that something is done."""
    return tool in CLAIM_TOOLS or tool.startswith("message.")


def waits_for_owner(r: dict[str, Any]) -> bool:
    return r.get("code") in WAITS_FOR_OWNER


def did_not_happen(r: dict[str, Any]) -> bool:
    """An action that came back neither ok nor waiting for the owner's decision."""
    return r.get("outcome") != "ok" and not waits_for_owner(r)


def not_done_text(
    failed: list[dict[str, Any]], said_done: bool, waiting: list[dict[str, Any]] | None = None
) -> str:
    """The next step's first lines: what of the last one did not happen, and what waits for the
    owner's decision (a card was raised; calling it again would raise another)."""
    lines: list[str] = []
    for r in waiting or []:
        ref = f" {r['ref']}" if r.get("ref") else ""
        card = "; a card was raised" if r.get("ref") else ""
        lines.append(
            f"- {r.get('tool')}: waits for the owner's decision{ref}{card}; it is not refused "
            "and not done yet; do not call it again"
        )
    if lines:
        lines.insert(0, "These actions of your last step wait for the owner:")
    if failed:
        lines.append(
            "These actions of your last step did NOT happen (refused, failed, or not run after "
            "an earlier failure); nothing they would have done is done:"
        )
    for r in failed:
        code = f" ({r['code']})" if r.get("code") and r.get("code") != r.get("outcome") else ""
        lines.append(f"- {r.get('tool')}: {r.get('outcome')}{code}")
    if said_done and failed:
        lines.append(
            "Your step said done, but the run is not finished. Do not report these as done: fix "
            "and retry what you can, tell the owner plainly what did not happen, or ask what "
            "blocks you; then finish."
        )
    return "\n".join(lines) + "\n\n" if lines else ""


def done_lines(summary: str, results: list[dict[str, Any]]) -> list[str]:
    """What a step really did, for «آنچه انجام شد»: its own summary when none of its actions
    failed (a card waiting for the owner is not a failure); else only its actions that came back
    ok, in the owner's words (never the summary, which the model wrote before it knew)."""
    if not any(did_not_happen(r) for r in results):
        return [summary] if summary else []
    ok = [r for r in results if r.get("outcome") == "ok"]
    return [SA.tools_text(ok)] if ok else []


# The run_execute activity's start_to_close (worker/workflows.py RUN_LIMIT, which imports nothing
# but temporalio, so the figure is kept here too; a test holds the two equal).
RUN_LIMIT_S = 58 * 60


def step_reserve_s(step_timeout_s: int, actions_per_step: int) -> int:
    """How long one step may still take once it has passed the deadline check: its model call
    (the router's timeout plus the HTTP margin), its actions and a partial deliverable after it,
    each at the gateway's timeout."""
    return int(step_timeout_s + ROUTER_MARGIN_S + (actions_per_step + 1) * GATEWAY_TIMEOUT_S)


def run_window_s(max_run_s: int, reserve_s: int, token_left_s: float) -> float:
    """How long after its start a run may begin a new step: its own cap, but never so late that
    the step (and the partial deliverable after it) outlives the run's token or the activity."""
    return max(0.0, min(float(max_run_s), token_left_s - reserve_s, RUN_LIMIT_S - reserve_s))


@dataclass
class Claim:
    state: str  # running | busy | final
    final: str | None = None
    code: str | None = None


@dataclass
class RunCtx:
    """Everything one run needs, loaded at the start of execute."""

    run: dict[str, Any]
    emp: dict[str, Any]
    charter: Charter
    token: str
    messages: list[dict[str, Any]] = field(default_factory=list)
    images: int = 0  # image blocks sent in this run (at most MAX_IMAGES)
    used_tokens: int = 0
    delivered: bool = False
    replied: str | None = None  # the message ref of a reply in the trigger thread
    summaries: list[str] = field(default_factory=list)
    skills: list[str] = field(default_factory=list)  # "SK-001@3": in the system prompt
    addenda: list[str] = field(default_factory=list)  # sealed teachings ("TE-0001")
    # An oversight protocol run's ref and severity (prompt 08 §2.3): llm-router
    # lets a `critical` one go on once the oversight share is spent.
    oversight: dict[str, str] = field(default_factory=dict)
    # ⟨1.5⟩ prompt 11: the sealed charter documents in the system prompt
    # ("holding@3", "TY@1") and a meeting turn's context, meta and tool
    charter_docs: list[str] = field(default_factory=list)
    meeting: dict[str, Any] = field(default_factory=dict)
    # ⟨1.5⟩ what the code that made the run's work tells it (work.run_meta):
    # its router task class and the owner-zone flag (prompt 12 §15), a memo's mode.
    run_meta: dict[str, Any] = field(default_factory=dict)
    # ⟨1.6⟩ the charters of the run's company: the files plus its role drafts
    # (contract §22.5); None = the files only
    lib: Any = None
    # ⟨21⟩ §29.6: the last call's cache reads (the next prompt reads them again,
    # at a tenth), and why the steps stopped short ("budget": the run's cap)
    last_cache_read: int = 0
    stop: str | None = None
    # ⟨2026-11-11⟩ what the steps really did (a step with a failed action: only its ok actions),
    # for a partial deliverable's «آنچه انجام شد»; and whether the one extra step was given
    done_lines: list[str] = field(default_factory=list)
    extra_step: bool = False

    @property
    def token_cap(self) -> int:
        """The run's token cap, never above its charter's tokens_per_run
        (overseer v2 and advisor v3: 200K), whatever the claim recorded."""
        cap = self.charter.limits.tokens_per_run
        return min(int(self.run["token_cap"] or cap), cap)


class Runner:
    def __init__(
        self,
        hub: Hub,
        router: Router,
        gateway: Gateway,
        live: LivePush | None = None,
        *,
        heartbeat: Callable[[], None] | None = None,
    ) -> None:
        self.hub = hub
        self.router = router
        self.gateway = gateway
        self.live = live
        self.heartbeat = heartbeat or (lambda: None)
        self.heartbeat_every_s = HEARTBEAT_EVERY_S
        self.s = hub.settings

    async def _tx(self) -> Any:
        return self.hub.db.tx(await self.hub.companies.ids())

    # --------------------------------------------------------------- claim --
    async def claim(self, run_id: str) -> Claim:
        lib = self.hub.charters
        async with await self._tx() as tx:
            run = await tx.first(
                "SELECT * FROM agents.runs WHERE id = CAST(:id AS uuid) FOR UPDATE", id=run_id
            )
            if run is None:
                return Claim("final", "failed", "unknown_run")
            if run["state"] == "running":
                return Claim("running")  # a retried claim of our own
            if run["state"] in FINAL:
                return Claim("final", run["state"], run["error_code"])
            emp = await self._employee(tx, run["employee_id"])
            if lib is not None and lib.get(emp["role"]) is None:
                # ⟨1.6⟩ a role written on demand runs from its draft (§22.5)
                lib = await RD.overlay(tx, lib, emp["company_id"], running=True)
            charter = lib.get(emp["role"]) if lib is not None else None
            refuse = None
            # A system employee runs only with a system charter (the rule-based
            # report system HQ-SYS has none and never runs): ⟨1.5⟩ the secretary
            # only for a meeting's summary; the librarian (HQ-LIB, its ask) and
            # ⟨1.7⟩ the archivist (HQ-ARC, its work items) when code gives them work.
            system_ok = (
                charter is not None
                and charter.kind == "system"
                and (emp["role"] != "secretary" or run["trigger"] == "meeting")
            )
            if charter is None:
                refuse = "no_charter"
            elif emp["status"] != "active" or (emp["kind"] == "system" and not system_ok):
                refuse = "employee_inactive"
            else:
                lock = await tx.scalar("SELECT control.lock_state(:co)", co=run["company_id"])
                if lock is not None:  # kill switch (holding or company) or a deploy freeze
                    refuse = "locked"
                elif await SW.refuse(tx, run):
                    # ⟨2026-11-14⟩ the owner's switch: work the hub started by itself is off
                    refuse = SW.REFUSED
                elif (
                    # 0 (or less) means nothing at all, not "no cap" (prompt 08.1)
                    self.s.agent_daily_token_cap <= 0
                    or await self._spent_today(tx) >= self.s.agent_daily_token_cap
                ):
                    refuse = "daily_cap"
                elif await self._company_cap_reached(tx, run["company_id"]):
                    refuse = "daily_cap"  # ⟨20.1⟩ §28.6 the company's own cap
                elif run["work_id"] is not None:
                    refuse = await self._work_refusal(tx, run["work_id"])
                    if refuse is None and await OR.stopped(tx, run["work_id"]):
                        refuse = "talk_loop"  # ⟨21⟩ §29.2: its order talked without output
                    if refuse is None and await OR.held_for_owner(tx, run):
                        # ⟨2026-11-09⟩ «با من»: the order waits for the owner's answer; this run
                        # comes back when he answers (OR.resume_held). The run his answer woke
                        # passes here (nothing waits then); a question asked after it started
                        # holds the work's next run, not this one (_steps, F-0018 P3).
                        refuse = "owner_turn"
            if refuse is None and await tx.scalar(
                # a talk run (contract §32) reads beside the employee's work; it never makes it busy (0045)
                # ⟨1.32⟩ a direct turn (up to an hour) never keeps its holder from other work
                """SELECT 1 FROM agents.runs WHERE employee_id = :e AND state = 'running'
                     AND trigger NOT IN ('talk', 'direct')""",
                e=run["employee_id"],
            ):
                return Claim("busy")
            caps: dict[str, Any] = {}
            if refuse is None:
                assert charter is not None
                caps = await self._caps(tx, run, charter)
                if run["trigger"] == "meeting":
                    # A turn's cap is its meeting's turn cap (and what is left of
                    # its reservation): a turn that does not fit is not run.
                    turn = await MF.turn_context(tx, run, emp)
                    if turn is None:
                        refuse = "meeting_gone"
                    else:
                        caps["token_cap"] = min(caps["token_cap"], int(turn["token_cap"]))
                if refuse is None and caps["token_cap"] <= 0:
                    refuse = "budget_used_up"
            if refuse is not None:
                await self._finish(tx, run, emp, "refused", refuse, note=None, start=False)
                if refuse == SW.REFUSED:
                    await SW.close_work(tx, run["work_id"])
                return Claim("final", "refused", refuse)
            if run["trigger"] == "work" and run["work_id"] is not None:
                # ⟨1.9⟩ §27.1: a work whose player is a substitute goes to that
                # player (or waits for it); the run itself makes no model call.
                from hq_api.domain import players as PL

                handed = await PL.player_turn(tx, self.hub, run)
                if handed is not None:
                    state = "done" if handed == "player_call" else "refused"
                    if state == "done":  # queued -> running -> done: handed over
                        await tx.exec(
                            """UPDATE agents.runs SET state = 'running', started_at = now()
                               WHERE id = :id""",
                            id=run["id"],
                        )
                    await self._finish(tx, run, emp, state, handed, note=None, start=False)
                    return Claim("final", state, handed)
            assert charter is not None
            model, effort = await self._model(tx, emp, charter)
            steps_cap = charter.limits.steps_per_run
            if run["trigger"] == "meeting":
                # In a meeting the effort is at most medium (prompt 11 §1.4), a few steps.
                effort = effort if effort in MF.EFFORTS else "medium"
                steps_cap = min(steps_cap, 3)
            # the token outlives the run's last step: one may start just before the deadline
            ttl = min(agent_tokens.MAX_TTL_S, self.s.agent_max_run_s + self._reserve_s() + 120)
            await tx.exec(
                """UPDATE agents.runs SET state = 'running', started_at = now(), priority = :prio,
                       charter_role = :role, charter_version = :ver, model = :model, effort = :effort,
                       steps_cap = :steps, token_cap = :tokens, tool_calls_cap = :calls,
                       step_tool_calls_cap = :per_step,
                       token_expires_at = now() + make_interval(secs => :ttl)
                   WHERE id = :id""",
                id=run["id"],
                prio=caps["priority"],
                role=charter.role,
                ver=charter.version,
                model=model,
                effort=effort,
                steps=steps_cap,
                tokens=caps["token_cap"],
                calls=self.s.agent_tool_calls_per_run,
                per_step=self.s.agent_actions_per_step,
                ttl=ttl,
            )
            await self._activity(tx, emp, "working", f"run {str(run['id'])[:8]}")
            await events.emit(
                tx,
                emp["company"],
                "run.started",
                str(run["id"]),
                {
                    "employee": emp["code"],
                    "trigger": run["trigger"],
                    "work": await self._work_ref(tx, run["work_id"]),
                    "charter": f"{charter.role}@{charter.version}",
                },
            )
            await SA.on_run(tx, run, emp, "started")  # ⟨1.23⟩ §41.1 the session sees it start
        return Claim("running")

    async def _work_refusal(self, tx: Tx, work_id: UUID) -> str | None:
        """A run for work that is closed (done, cancelled, failed) or whose
        dollar budget is spent has nothing to do (prompt 5.1 §2.6)."""
        w = await tx.first(
            "SELECT status, budget_usd, usd_used FROM work.work WHERE id = :id", id=work_id
        )
        if w is None or w["status"] in ("done", "cancelled", "failed"):
            return "work_closed"
        if w["budget_usd"] is not None and Decimal(w["usd_used"]) >= Decimal(w["budget_usd"]):
            return "budget_used_up"
        return None

    async def _employee(self, tx: Tx, employee_id: UUID) -> dict[str, Any]:
        return await tx.one(
            """SELECT e.id, e.code, e.kind, e.status, e.role, e.title_fa, e.company_id, c.code AS company,
                      c.kind AS company_kind, c.name_fa AS company_name_fa, c.name_en AS company_name_en,
                      d.code AS department, d.name_fa AS department_name_fa, r.code AS manager
               FROM core.employees e JOIN core.companies c ON c.id = e.company_id
               LEFT JOIN core.departments d ON d.id = e.department_id
               LEFT JOIN core.employees r ON r.id = e.reports_to
               WHERE e.id = :id""",
            id=employee_id,
        )

    async def _spent_today(self, tx: Tx) -> int:
        n = await tx.scalar(
            # Every agent call of today (UTC) from the router's ledger, call by call:
            # a run that started before midnight still counts what it spends after.
            # Everything the model read or wrote: through the subscription most of
            # the input arrives as cache writes and reads, not as input_tokens.
            # ⟨2026-11-08⟩ audit B5: one token everywhere — the day counts what a run's cap counts
            # (work.effective_tokens: a cache read at a tenth), not the ledger in full
            f"""SELECT COALESCE(sum({EFFECTIVE_SQL}), 0)
               FROM llm.calls
               WHERE started_at >= date_trunc('day', now() AT TIME ZONE 'UTC') AT TIME ZONE 'UTC'
                 AND meta ? 'run_id'"""  # noqa: S608 - a constant expression
        )
        return int(n or 0)

    async def _caps(self, tx: Tx, run: dict[str, Any], charter: Charter) -> dict[str, Any]:
        token_cap = charter.limits.tokens_per_run
        priority = charter.priority
        if run["work_id"] is not None:
            w = await tx.one(
                """SELECT w.priority, w.budget_tokens, w.tokens_used, w.recurrence_of,
                          (SELECT COALESCE(sum(c.budget_tokens), 0) FROM work.work c WHERE c.parent_id = w.id)
                              AS given,
                          (SELECT e.token_cap_per_run FROM work.escrows e
                            WHERE e.work_id = COALESCE(w.recurrence_of, w.id) AND e.status = 'active') AS escrow_cap
                   FROM work.work w WHERE w.id = :id""",
                id=run["work_id"],
            )
            priority = w["priority"] if run["trigger"] != "message" else priority
            if w["budget_tokens"] is not None:
                token_cap = min(
                    token_cap, int(w["budget_tokens"]) - int(w["tokens_used"]) - int(w["given"])
                )
            if w["escrow_cap"] is not None:
                token_cap = min(token_cap, int(w["escrow_cap"]))
        return {"token_cap": max(token_cap, 0), "priority": priority}

    async def _model(
        self, tx: Tx, emp: dict[str, Any], charter: Charter
    ) -> tuple[str | None, str | None]:
        """(model, effort) the run asks for: the charter's default overrides the
        holding-wide default only; company, department, role and employee
        assignments override the charter (a new connection resets the model)."""
        rows = await tx.all(
            """SELECT a.scope_type, a.scope_ref, cn.key AS connection, a.model, a.effort
               FROM llm.assignments a LEFT JOIN llm.connections cn ON cn.id = a.connection_id"""
        )
        by = {(r["scope_type"], r["scope_ref"]): r for r in rows}
        holding = (await self.hub.companies.holding()).code
        co, dept, code = emp["company"], emp["department"], emp["code"]
        chain: list[tuple[str, str]] = [("company", co)]
        if dept:
            chain.append(("department", f"{co}-{dept}"))
        chain += [
            ("role", charter.role),
            ("role", f"{co}:{charter.role}"),
            ("role", code),
            ("role", f"{co}:{code}"),
        ]
        base = by.get(("holding", holding)) or {}
        connection = base.get("connection")
        model: str | None = charter.model
        effort: str | None = charter.effort
        for key in chain:
            a = by.get(key)
            if a is None:
                continue
            if a["connection"] is not None and a["connection"] != connection:
                connection, model = a["connection"], None
            if a["model"] is not None:
                model = a["model"]
            if a["effort"] is not None:
                effort = a["effort"]
        # Historical employee overrides may outlive their charter. ⟨2026-12-17⟩ the owner's engine
        # switch (hq_api.engine): the other engine's names map onto this one's.
        if model:
            from hq_api import engine

            model, mapped = engine.normalize(model, effort)
            effort = mapped if mapped is not None else effort
        return model, effort

    async def _work_ref(self, tx: Tx, work_id: UUID | None) -> str | None:
        if work_id is None:
            return None
        ref: str | None = await tx.scalar("SELECT ref FROM work.work WHERE id = :id", id=work_id)
        return ref

    # ------------------------------------------------------------- execute --
    async def execute(self, run_id: str) -> dict[str, Any]:
        """All the steps of a claimed run. Returns metadata only."""
        lib = self.hub.charters
        async with await self._tx() as tx:
            run = await tx.one("SELECT * FROM agents.runs WHERE id = CAST(:id AS uuid)", id=run_id)
            if run["state"] != "running":
                return {"state": run["state"], "skipped": True}
            emp = await self._employee(tx, run["employee_id"])
            if lib is not None and lib.get(run["charter_role"]) is None:
                lib = await RD.overlay(tx, lib, emp["company_id"], running=True)
        charter = lib.get(run["charter_role"]) if lib is not None else None
        if charter is None:
            return await self.finish(run_id, "failed", "no_charter")
        expires = run["token_expires_at"] or datetime.now(UTC)
        token_ttl_s = max(60, int((expires - datetime.now(UTC)).total_seconds()))
        minted = time.monotonic()
        token = agent_tokens.mint(
            self.hub.secrets.agent_token_key, emp["code"], str(run["id"]), ttl_s=token_ttl_s
        )
        rc = RunCtx(run=run, emp=emp, charter=charter, token=token, lib=lib)
        if run["work_id"] is not None:
            async with await self._tx() as tx:
                meta = await tx.scalar(
                    "SELECT run_meta FROM work.work WHERE id = :id", id=run["work_id"]
                )
            rc.run_meta = dict(meta) if isinstance(meta, dict) else {}
        # ⟨1.15⟩ §33.10 an `on_server` work: the turn is done by its company server's own Claude
        # Code in the work's workspace (no model call here); None: it runs on the hub as today
        from hq_api.domain import workspace as WS

        handed = await WS.hand_over(self.hub, run, emp)
        if handed is not None:
            return await self.finish(run_id, "done", None, note=handed)
        # ⟨1.32⟩ §54 the direct session: the holder's own run of an order is one turn of Claude
        # Code on the workshop with the hub's tools (no model call here); None: as today
        from hq_api.domain import direct as DR

        handed = await DR.hand_over(self.hub, run, emp)
        if handed is not None:
            return await self.finish(run_id, "done", None, note=handed)
        if DR.take_talk(run["id"]):
            # ⟨1.37⟩ §59.12 a word that asks for no build: this classic turn carries only the
            # conversation's tools (workshop.run among them), at most DR.TALK_MAX
            rc.charter = dataclasses.replace(rc.charter, tools=DR.talk_tools(rc.charter.tools))
        # ⟨audit 2026-11-11⟩ the last step starts early enough to end (its actions and a partial
        # deliverable too) while the token and the activity still live
        now = time.monotonic()
        token_left_s = token_ttl_s - (now - minted)
        deadline = now + run_window_s(self.s.agent_max_run_s, self._reserve_s(), token_left_s)
        try:
            outcome = await self._steps(rc, deadline)
        except Exception:
            log.exception("run failed", extra={"run_id": run_id})
            outcome = ("failed", "runtime_error", None)
        state, code, note = outcome
        return await self.finish(
            run_id,
            state,
            code,
            note=note,
            partial=state == "done" and code in ("limit_reached", "budget"),
        )

    def _reserve_s(self) -> int:
        return step_reserve_s(self.s.agent_step_timeout_s, self.s.agent_actions_per_step)

    async def _steps(self, rc: RunCtx, deadline: float) -> tuple[str, str | None, str | None]:
        run, charter = rc.run, rc.charter
        # ⟨1.6⟩ the files plus the company's role drafts (contract §22.5)
        lib = rc.lib or self.hub.charters
        async with await self._tx() as tx:
            # ⟨1.5⟩ the sealed charter and the company's addendum (prompt 11 §2.5)
            charter_text, rc.charter_docs = await CH.prompt_section(
                tx, rc.emp["company"], str(lib.root) if lib is not None else ""
            )
            if run["trigger"] == "meeting":
                rc.meeting = await MF.turn_context(tx, run, rc.emp) or {}
        if run["trigger"] == "meeting":
            # A meeting turn has only its turn's tool and the role's read tools.
            if not rc.meeting:
                return "refused", "meeting_gone", "the meeting moved on"
            charter = dataclasses.replace(
                charter, tools=meeting_tools(lib, charter, rc.meeting.get("tool"))
            )
            rc.charter = charter
        system = P.system_prompt(
            lib,  # _common first, then the charter (file or draft)
            charter,
            await self._values(rc.emp),
            max_actions=self.s.agent_actions_per_step,
            answer_phase=charter.kind == "advisor" and run["trigger"] == "message",
            payloads=None if run["trigger"] == "meeting" else D.PAYLOADS,
            after_charter=await self._skills(rc),
            before_charter=charter_text,
            # ⟨1.8⟩ a meeting turn: its turn's tool in full, its reads in one
            # line each (17.1: the reads must never crowd out the statement)
            full_tools=(str(rc.meeting.get("tool") or ""),)
            if run["trigger"] == "meeting"
            else None,
        )
        # The owner's sealed standing orders (prompt 08 §2.7): the overseer's own
        # and those for every role, after the charter; a proposed one never.
        async with await self._tx() as tx:
            orders = O.orders_section(await O.sealed_orders(tx, charter.kind))
            if charter.role in oversight_share.ROLES and run["work_id"] is not None:
                proto = await tx.first(
                    """SELECT r.protocol_ref, p.severity FROM oversight.protocol_runs r
                       JOIN oversight.protocols p ON p.id = r.protocol_id
                       WHERE r.work_id = :w ORDER BY r.started_at DESC LIMIT 1""",
                    w=run["work_id"],
                )
                if proto is not None:
                    rc.oversight = {
                        "protocol": proto["protocol_ref"],
                        "severity": proto["severity"],
                    }
        if orders:
            system += "\n\n" + orders
        if await self._devil(rc):
            from hq_api.domain.advisor import DEVIL_INSTRUCTION

            system += "\n\n" + DEVIL_INSTRUCTION
        text, image_ids = await self._context(rc)
        rc.messages = [{"role": "user", "content": await self._with_images(rc, text, image_ids)}]
        live_thread = await self._reply_thread(rc)
        advisor = charter.kind == "advisor"
        steps_cap = int(run["steps_cap"] or charter.limits.steps_per_run)
        token_cap = rc.token_cap
        per_step = charter.limits.tokens_per_step
        # The advisor's streamed answer is a step too: it counts inside the cap.
        research_steps = steps_cap - 1 if advisor and live_thread else steps_cap
        if live_thread:
            await self._live(live_thread, rc, "reply.started", {})
        done = False
        n = 0
        bad_outputs = 0
        asked = False
        while n < research_steps and not done:
            if await self._locked(run["company_id"]):
                return (
                    "refused",
                    "locked",
                    "a kill switch or a deploy freeze was engaged during the run",
                )
            if time.monotonic() > deadline:
                break
            if await self._talk_stopped(rc):
                return (
                    "refused",
                    "talk_loop",
                    "the order was stopped: too many runs without an output",
                )
            if await self._work_cancelled(rc):
                # ⟨2026-11-10⟩ the owner closed the session (or the work was cancelled) while
                # this run was going: it stops here, not at its last step
                return ("refused", "work_closed", "the work was cancelled during the run")
            waiting = await self._owner_turn(rc)
            if waiting is not None:
                # ⟨2026-11-09⟩ «با من»: the session waits for the owner. Whoever asked has finished
                # its step; anyone else is held before its first model step and goes on once he
                # answers (OR.resume_held).
                if rc.emp["code"] in waiting["askers"]:
                    asked = True  # its step ended with the question: a finished run, not a cut one
                    break
                if n == 0:
                    return (
                        "refused",
                        "owner_turn",
                        "the step-by-step order waits for the owner's answer",
                    )
                # ⟨2026-11-13⟩ F-0018 P3: a run that has started goes on to its end; the
                # question holds its work's next run (claim), never this one half way. Cut here,
                # W-000381 was woken by each answer and cut by the next question 12 times in 27
                # minutes, each time from its first step.
            left = token_cap - rc.used_tokens
            if left < min(per_step, token_cap) // 4 or left <= 0:
                rc.stop = "budget"
                break
            # Hard: the next prompt plus its capped output must fit in what is
            # left; ⟨21⟩ §29.6 what the last call read from the cache comes back
            # at a tenth.
            room = min(per_step, left - self._prompt_cost(rc, system))
            if room < MIN_OUTPUT_TOKENS:
                rc.stop = "budget"
                break
            if await self._daily_cap_reached(rc.run["company_id"]):
                return (
                    "failed",
                    "daily_cap",
                    "the hub's or the company's daily token cap was reached",
                )
            n += 1
            self.heartbeat()
            call = await self._model_step(rc, system, n, max_output=room)
            if not call.ok:
                await self._book(rc, call)  # a failed call's tokens are spent too
                await self._record_step(rc, n, "", [], call)
                if call.code in ("quota_throttled", "company_locked", "budget_exhausted"):
                    return "failed", str(call.code), None
                return "failed", (call.code or "model_error")[:40], None
            await self._book(rc, call)
            try:
                step = P.parse_step(call.structured, call.text, self.s.agent_actions_per_step)
            except P.BadOutput:
                bad_outputs += 1
                await self._record_step(rc, n, "", [], call)
                if bad_outputs >= 2:
                    return "failed", "invalid_output", None
                rc.messages += [
                    {"role": "assistant", "content": scrub((call.text or "")[:4000]) or "{}"},
                    {
                        "role": "user",
                        "content": "Your answer was not the JSON object of the protocol. "
                        "Answer again with exactly that object.",
                    },
                ]
                continue
            summary = scrub(step.summary_fa)  # stored and shown to the owner
            rc.summaries.append(summary)
            results: list[dict[str, Any]] = []
            for i, action in enumerate(step.actions):
                self.heartbeat()
                if (
                    results
                    and claims(action.tool)
                    and any(r.get("outcome") != "ok" for r in results)
                ):
                    # ⟨2026-11-11⟩ written before the model saw that an earlier action failed:
                    # it would tell the owner something is done that is not
                    out: dict[str, Any] = {
                        "outcome": SKIPPED, "class": None, "code": SKIPPED, "ref": None,
                    }  # fmt: skip
                else:
                    out = await self.gateway.call(rc.token, n, i, action.tool, action.args)
                # ⟨1.23⟩ §41.1 what of the arguments the owner may read beside the verb (a site,
                # a player, a company): stored with the step, shown in the session's activity
                hint = SA.hint_of(action.tool, action.args)
                results.append({"tool": action.tool, **out, **({"hint": hint} if hint else {})})
                await self._after_action(rc, action, out, live_thread)
            # an owner's card (a3_requires_decision) waits for him: not a failure, never repeated
            failed = [r for r in results if did_not_happen(r)]
            cards = [r for r in results if waits_for_owner(r)]
            rc.done_lines += done_lines(summary, results)
            await self._record_step(rc, n, summary, results, call)
            # "done" next to an action refused for its arguments is not done: the
            # model gets the field errors and one more step to fix them.
            fixable = any(r.get("code") == "invalid_args" for r in results)
            # ⟨2026-11-11⟩ nor next to any action that did not happen: one more step, told plainly.
            # A read that failed (an A0 tool) changes nothing and claims nothing: the step's done
            # stands when that is all (no claim was skipped)
            reads_only = all(r.get("class") == "A0" for r in failed)
            done = step.done and not fixable and (not failed or reads_only)
            if (
                failed and not done and step.done and n >= research_steps and not rc.extra_step
                and n < MAX_STEPS
            ):  # fmt: skip
                research_steps, rc.extra_step = research_steps + 1, True
            rc.messages += [
                {
                    "role": "assistant",
                    "content": json.dumps(
                        {
                            "summary_fa": summary,
                            "actions": [{"tool": a.tool, "args": a.args} for a in step.actions],
                            "done": step.done,
                        },
                        ensure_ascii=False,
                    ),
                },
                {
                    "role": "user",
                    "content": await self._with_images(
                        rc,
                        P.trim(
                            not_done_text(failed, step.done, cards)
                            + P.render_results(
                                results,
                                steps_left=max(steps_cap - n, research_steps - n, 0),
                                tokens_left=max(token_cap - rc.used_tokens, 0),
                            ),
                            CONTEXT_CHARS,
                        ),
                        viewed_images(results),
                    ),
                },
            ]
        if advisor and live_thread and rc.replied is None:
            return await self._answer(rc, system, n + 1, live_thread, deadline)
        if live_thread and rc.replied is None and not done:
            await self._live(live_thread, rc, "reply.failed", {"code": "no_reply"})
        if done or asked:
            return "done", None, None
        return await self._partial(rc, n)

    async def _daily_cap_reached(self, company_id: Any = None) -> bool:
        """The hub's daily agent token cap, checked before EVERY model call
        (prompt 5.1 §2.6), not only when a run is claimed; ⟨20.1⟩ and the
        run's company's own daily cap (§28.6)."""
        if self.s.agent_daily_token_cap <= 0:  # 0 = nothing at all (prompt 08.1)
            return True
        async with await self._tx() as tx:  # every company's runs (RLS)
            if await self._spent_today(tx) >= self.s.agent_daily_token_cap:
                return True
            return company_id is not None and await self._company_cap_reached(tx, company_id)

    async def day_cap_reached(self, tx: Tx, company_id: Any) -> bool:
        """The claim's daily-cap refusal, on a caller's transaction: the hub's cap
        (0 = nothing at all) or the company's own (requeue_runs asks it before a
        `daily_cap` refusal comes back)."""
        if self.s.agent_daily_token_cap <= 0:
            return True
        if await self._spent_today(tx) >= self.s.agent_daily_token_cap:
            return True
        return await self._company_cap_reached(tx, company_id)

    async def _company_cap_reached(self, tx: Tx, company_id: Any) -> bool:
        """⟨20.1⟩ §28.6 a company's own agent runs of today (UTC) against its
        cap: core.companies.daily_token_cap, else AGENT_COMPANY_DAILY_TOKEN_CAP
        (0 = only the hub's cap). One company never eats every other's day."""
        cap = await tx.scalar(
            "SELECT daily_token_cap FROM core.companies WHERE id = :co", co=company_id
        )
        cap = int(cap) if cap is not None else self.s.company_daily_token_cap
        if cap <= 0:
            return False
        n = await tx.scalar(
            f"""SELECT COALESCE(sum({EFFECTIVE_SQL}), 0)
               FROM llm.calls
               WHERE company_id = :co
                 AND started_at >= date_trunc('day', now() AT TIME ZONE 'UTC') AT TIME ZONE 'UTC'
                 AND meta ? 'run_id'""",  # noqa: S608 - a constant expression
            co=company_id,
        )
        return int(n or 0) >= cap

    async def _model_step(
        self, rc: RunCtx, system: str, n: int, *, max_output: int | None = None
    ) -> ModelCall:
        run, emp, charter = rc.run, rc.emp, rc.charter
        body = {
            "company_code": emp["company"],
            "actor_ref": emp["code"],
            "work_ref": await self._scalar_work_ref(run["work_id"]),
            "department": emp["department"],
            "role": charter.role,
            "employee": emp["code"],
            "task_class": self._task_class(rc),
            "priority": run["priority"],
            "system": system,
            "messages": rc.messages,
            "json_schema": P.STEP_SCHEMA,
            "timeout_s": self.s.agent_step_timeout_s,
            "meta": {
                "charter": f"{charter.role}@{charter.version}",
                "run_id": str(run["id"]),
                "step": n,
                "trigger": run["trigger"],
                "skills": rc.skills,
                "addenda": rc.addenda,
                "charter_docs": rc.charter_docs,
                **rc.oversight,
                **(rc.meeting.get("meta") or {}),
                **self._zone(rc),
            },
        }
        if max_output:
            body["max_output_tokens"] = max_output  # the step's hard cap (§2.6)
        if run["model"]:
            body["model"] = run["model"]
        if run["effort"]:
            body["effort"] = run["effort"]
        return await self._with_heartbeat(self.router.run(body, self.s.agent_step_timeout_s))

    def _task_class(self, rc: RunCtx) -> str:
        # ⟨1.5⟩ a run the code made for one purpose names its class (prompt 12:
        # advisor_memo, advisor_proactive...); never one an agent chose.
        named = rc.run_meta.get("task_class")
        if isinstance(named, str) and named in RUN_TASK_CLASSES:
            return named
        if rc.charter.kind in TASK_CLASS_OF_KIND:
            return TASK_CLASS_OF_KIND[rc.charter.kind]
        if rc.charter.role in TASK_CLASS_OF_ROLE:
            return TASK_CLASS_OF_ROLE[rc.charter.role]
        return ALERT_TASK if rc.run["trigger"] == "alert" else "general"

    @staticmethod
    def _zone(rc: RunCtx) -> dict[str, str]:
        """The owner-zone flag llm-router reads (prompt 12 §15): `auto` stops
        at the zone's share, `direct` (the owner asked) always runs."""
        zone = rc.run_meta.get("owner_zone")
        return {"owner_zone": zone} if zone in ("auto", "direct") else {}

    async def _devil(self, rc: RunCtx) -> bool:
        """The advisor's devil's advocate for this run only (contract §21.1):
        a devil memo, or the owner's latest message in thread A asked for it."""
        if rc.charter.kind != "advisor":
            return False
        if rc.run_meta.get("mode") == "devil":
            return True
        if rc.run["trigger"] != "message" or rc.run["thread_id"] is None:
            return False
        async with await self._tx() as tx:
            mode = await tx.scalar(
                """SELECT m.meta->>'mode' FROM msg.messages m JOIN msg.threads t ON t.id = m.thread_id
                   WHERE m.thread_id = :t AND t.code = 'A' AND m.author_kind = 'owner'
                   ORDER BY m.seq DESC LIMIT 1""",
                t=rc.run["thread_id"],
            )
        return bool(mode == "devil")

    async def _with_heartbeat(self, aw: Awaitable[ModelCall]) -> ModelCall:
        """A model call (a step, or the advisor's streamed answer) beating the
        activity's heartbeat while it waits, far inside its 3-minute timeout."""
        task = asyncio.ensure_future(aw)
        while True:
            done, _ = await asyncio.wait({task}, timeout=self.heartbeat_every_s)
            if done:
                return task.result()
            self.heartbeat()

    async def _scalar_work_ref(self, work_id: UUID | None) -> str | None:
        if work_id is None:
            return None
        async with await self._tx() as tx:
            return await self._work_ref(tx, work_id)

    async def _after_action(
        self, rc: RunCtx, action: P.Action, out: dict[str, Any], live_thread: str | None
    ) -> None:
        if out.get("outcome") != "ok":
            return
        if action.tool == "deliver":
            rc.delivered = True
        if action.tool in ("message.thread", "message.owner") and live_thread:
            args = action.args if isinstance(action.args, dict) else {}
            target = args.get("thread") if action.tool == "message.thread" else live_thread
            if target == live_thread and out.get("ref"):
                body = args.get("body_md")
                if isinstance(body, str):  # masked like everything the owner sees live
                    # cut before masking: a 50,000-char body never blocks the event loop
                    text = scrub(body[:LIVE_SCRUB_CHARS])[:4000]
                    await self._live(live_thread, rc, "reply.delta", {"text": text})
                rc.replied = str(out["ref"])
                await self._live(live_thread, rc, "reply.done", {"message_ref": rc.replied})

    async def _answer(
        self, rc: RunCtx, system: str, n: int, thread: str, deadline: float
    ) -> tuple[str, str | None, str | None]:
        """The advisor's answer, streamed live, then stored with its citations.
        It is a step like the others: lock, time, tokens and the daily cap are
        checked before it, and its output is capped like a step's."""
        system = system + "\n\n" + P.ANSWER_PHASE
        messages = [*rc.messages, {"role": "user", "content": "Write the answer to the owner now."}]
        left = rc.token_cap - rc.used_tokens
        room = min(rc.charter.limits.tokens_per_step, left - prompt_tokens(system, messages))
        stop: tuple[str, str | None, str | None] | None = None
        if await self._locked(rc.run["company_id"]):
            stop = (
                "refused",
                "locked",
                "a kill switch or a deploy freeze was engaged during the run",
            )
        elif time.monotonic() > deadline:
            stop = ("failed", "time_limit", None)
        elif room < MIN_OUTPUT_TOKENS:
            stop = ("failed", "token_cap", None)
        elif await self._daily_cap_reached(rc.run["company_id"]):
            stop = ("failed", "daily_cap", "the hub's or the company's daily token cap was reached")
        if stop is not None:
            await self._live(thread, rc, "reply.failed", {"code": stop[1]})
            return stop
        flt = P.StreamFilter()
        masked = P.ScrubBuffer()
        chunks: list[str] = []
        assert self.live is not None

        async with self.live.open(thread, rc.token) as send:

            def on_delta(text: str) -> None:
                self.heartbeat()  # a long answer keeps the activity alive (§2.5)
                chunks.append(text)
                visible = masked.feed(flt.feed(text))
                if visible:
                    send("reply.delta", {"text": visible})

            body = {
                "company_code": rc.emp["company"],
                "actor_ref": rc.emp["code"],
                "role": rc.charter.role,
                "employee": rc.emp["code"],
                "task_class": self._task_class(rc),
                "priority": rc.run["priority"],
                "system": system,
                "messages": messages,
                "timeout_s": self.s.agent_step_timeout_s,
                "max_output_tokens": room,
                "meta": {
                    "charter": f"{rc.charter.role}@{rc.charter.version}",
                    "run_id": str(rc.run["id"]),
                    "step": n,
                    "trigger": rc.run["trigger"],
                    "purpose": "answer",
                    "skills": rc.skills,
                    "addenda": rc.addenda,
                    **self._zone(rc),
                },
            }
            if rc.run["model"]:
                body["model"] = rc.run["model"]
            if rc.run["effort"]:
                body["effort"] = rc.run["effort"]
            self.heartbeat()
            call = await self._with_heartbeat(
                self.router.stream(body, self.s.agent_step_timeout_s, on_delta)
            )
            tail = masked.feed(flt.flush()) + masked.flush()
            if tail:
                send("reply.delta", {"text": tail})
            if not call.ok:
                await self._book(rc, call)  # a failed call's tokens are spent too
                await self._record_step(rc, n, "", [], call)
                send("reply.failed", {"code": call.code or "model_error"})
                return "failed", (call.code or "model_error")[:40], None
            await self._book(rc, call)
            text = call.text or "".join(chunks)
            answer, citations = P.split_answer(text)
            if not answer:
                await self._record_step(rc, n, "", [], call)
                send("reply.failed", {"code": "empty_answer"})
                return "failed", "empty_answer", None
            out = await self.gateway.call(
                rc.token,
                n,
                0,
                "message.thread",
                {"thread": thread, "body_md": answer, "citations": citations},
            )
            await self._record_step(
                rc, n, "پاسخ نهایی به مدیر کل نوشته شد", [{"tool": "message.thread", **out}], call
            )
            if out.get("outcome") == "ok":
                rc.replied = str(out.get("ref"))
                send("reply.done", {"message_ref": rc.replied})
                return "done", None, None
            send("reply.failed", {"code": out.get("code") or "not_stored"})
            return "failed", str(out.get("code") or "not_stored")[:40], None

    async def _partial(self, rc: RunCtx, n: int) -> tuple[str, str | None, str | None]:
        """Out of steps or tokens before `done`: what was done so far, delivered."""
        if rc.run["trigger"] == "meeting":  # a turn delivers nothing; the meeting moves on
            return "done", "limit_reached", None
        work_ref = await self._scalar_work_ref(rc.run["work_id"])
        if rc.delivered or work_ref is None or "deliver" not in rc.charter.tools:
            return ("done" if rc.delivered else "failed"), "limit_reached", None
        async with await self._tx() as tx:
            status = await tx.scalar("SELECT status FROM work.work WHERE ref = :r", r=work_ref)
        if status not in ("queued", "in_progress", "waiting"):
            return "done", "limit_reached", None
        # ⟨2026-11-11⟩ only what really happened: a step with a refused action is its ok actions
        done = [s for s in rc.done_lines if s]
        body = (
            "سقف قدم یا توکن این اجرا پیش از پایان کار رسید. آنچه انجام شد:\n\n"
            + "\n".join(f"{i}. {s}" for i, s in enumerate(done, 1))
            if done
            else "سقف قدم یا توکن این اجرا پیش از پایان کار رسید و کاری از آن به نتیجه نرسید."
        )
        # ⟨2026-11-13⟩ F-0018 P5: queued before the deliverable, so its delivery does not wake the
        # session's holder to issue the work again (order_turns.on_child_closed)
        if await self._continue_capped(rc, work_ref):
            body += GOES_ON_FA
        out = await self.gateway.call(
            rc.token,
            max(n, 1),
            self.s.agent_actions_per_step - 1,
            "deliver",
            {"work_ref": work_ref, "title_fa": "خروجی ناقص: سقف اجرا رسید", "body_md": body},
        )
        if rc.stop == "budget":
            # ⟨21⟩ §29.6: stopped cleanly on its cap; the work waits for more
            # budget and the CEO is asked «بودجه کم است، +X بدهم؟»
            await self._budget_stop(rc, work_ref)
            return "done", "budget", "partial deliverable " + str(out.get("ref") or "")
        if out.get("outcome") == "ok":
            return "done", "limit_reached", "partial deliverable " + str(out.get("ref") or "")
        return "failed", "limit_reached", None

    async def _continue_capped(self, rc: RunCtx, work_ref: str) -> bool:
        """⟨2026-11-13⟩ F-0018 P5: the next run of a part of an open session that reached this
        run's cap is queued (reason `capped:<ref>`; held like any run while a «با من» order waits
        for the owner). Not for the holder's own work (the session's sweep wakes it, §41.3), a
        work of no open session (its budget decides, _budget_stop), or after CAPPED_RUNS_MAX
        capped runs in a row. Answers whether a run is queued."""
        if rc.run.get("trigger") != "work":
            return False
        async with await self._tx() as tx:
            w = await tx.first(
                """SELECT id, status, parent_id, requested_by_work_id FROM work.work
                   WHERE ref = :r""",
                r=work_ref,
            )
            if w is None or w["status"] not in W.OPEN:
                return False
            if w["parent_id"] is None and w["requested_by_work_id"] is None:
                return False
            ref = await OR.order_of_work(tx, w["id"])
            if ref is None or not await tx.scalar(
                "SELECT 1 FROM owner.order_reports WHERE ref = :r AND ended_at IS NULL", r=ref
            ):
                return False
            if int(await tx.scalar(CAPPED_IN_A_ROW_SQL, w=w["id"], run=rc.run["id"]) or 0) >= (
                CAPPED_RUNS_MAX
            ):
                return False
            rid = await tx.scalar(
                "SELECT work.wake_assignee(:w, :r)", w=w["id"], r=f"{CAPPED_REASON}{work_ref}"
            )
        return rid is not None

    async def _last_capped(self, tx: Tx, run: dict[str, Any]) -> str | None:
        """⟨2026-11-13⟩ F-0018 P5: what the work's last run did, when it stopped at its cap (the
        latest run of the work that made a step ended `partial`): its steps, newest kept."""
        last = await tx.first(
            """SELECT r.id, r.partial, r.error_code FROM agents.runs r
               WHERE r.work_id = :w AND r.id <> :run AND r.trigger = 'work' AND r.state = 'done'
                 AND r.steps > 0
               ORDER BY r.finished_at DESC NULLS LAST LIMIT 1""",
            w=run["work_id"],
            run=run["id"],
        )
        if last is None or not last["partial"]:
            return None
        steps = await tx.all(
            "SELECT n, summary_fa, actions FROM agents.steps WHERE run_id = :r ORDER BY n",
            r=last["id"],
        )
        lines = []
        for s in steps:
            actions = s["actions"]
            if isinstance(actions, str):
                actions = json.loads(actions)
            acts = ", ".join(
                " ".join(str(x) for x in (a.get("tool"), a.get("outcome"), a.get("ref")) if x)
                for a in (actions or [])
                if isinstance(a, dict)
            )
            lines.append(
                f"{s['n']}. {(s['summary_fa'] or '').strip()[:400]}"
                + (f" [{acts}]" if acts else "")
            )
        if not lines:
            return None
        head = LAST_RUN_FA.format(code=last["error_code"] or "limit_reached")
        body = "\n".join(lines)
        if len(body) > LAST_RUN_CHARS:
            body = "…\n" + body[-LAST_RUN_CHARS:]  # the latest steps matter most
        return head + "\n" + body

    def _prompt_cost(self, rc: RunCtx, system: str) -> int:
        """⟨21⟩ §29.6 the next prompt as the run's cap counts it: what the last
        call read from the cache (the same context, sent again) at a tenth."""
        est = prompt_tokens(system, rc.messages)
        if rc.run["trigger"] == "meeting" and rc.last_cache_read == 0:
            # ⟨2026-11-06⟩ a meeting turn's system prompt is the role's fixed preamble, the same
            # for each of its turns and read from the cache: counted as a cached read, so a turn
            # cap of a few thousand tokens is spent on the statement, not on the charter
            fixed = min(len(system) // 4, est)
            return est - fixed + round(fixed * W.CACHE_READ_SHARE)
        cached = min(rc.last_cache_read, est)
        return est - cached + round(cached * W.CACHE_READ_SHARE)

    async def _work_cancelled(self, rc: RunCtx) -> bool:
        if rc.run.get("trigger") != "work" or rc.run["work_id"] is None:
            return False
        async with await self._tx() as tx:
            return bool(
                await tx.scalar(
                    "SELECT 1 FROM work.work WHERE id = :id AND status = 'cancelled'",
                    id=rc.run["work_id"],
                )
            )

    async def _owner_turn(self, rc: RunCtx) -> dict[str, Any] | None:
        """⟨2026-11-09⟩ The run's step-by-step order waits for the owner ({askers, since}); a run
        his own word on that question started (queued after it was asked) is not stopped."""
        if rc.run.get("trigger") != "work" or rc.run["work_id"] is None:
            return None
        async with await self._tx() as tx:
            waiting = await OR.owner_turn(tx, rc.run["work_id"])
            if waiting is None:
                return None
            row = await tx.first(
                "SELECT reason, queued_at FROM agents.runs WHERE id = :id", id=rc.run["id"]
            )
        return None if row is not None and OR.answers_owner(dict(row), waiting) else waiting

    async def _talk_stopped(self, rc: RunCtx) -> bool:
        if rc.run["work_id"] is None:
            return False
        async with await self._tx() as tx:
            return await OR.stopped(tx, rc.run["work_id"])

    async def _budget_stop(self, rc: RunCtx, work_ref: str) -> None:
        """The work waits (`waiting`, a `budget` blocker in its order) and its
        company's CEO gets one small work item to add budget (work.budget).
        ⟨2026-11-08⟩ Never for a work of an owner's order (the owner: «همش برای
        یه کاری باید کار بخوابه»): it has no budget of its own, the run merely
        reached its per-run cap; the work stays open and the session's sweep
        wakes its holder (§41.3)."""
        async with await self._tx() as tx:
            w = await tx.first(
                """SELECT w.id, w.ref, w.status, w.company_id, w.budget_tokens, w.tokens_used,
                          c.code AS company
                   FROM work.work w JOIN core.companies c ON c.id = w.company_id
                   WHERE w.ref = :r FOR UPDATE OF w""",
                r=work_ref,
            )
            if w is None or w["status"] not in W.OPEN:
                return
            if w["budget_tokens"] is None or await OR.order_of_work(tx, w["id"]) is not None:
                return
            await tx.exec("UPDATE work.work SET status = 'waiting' WHERE id = :id", id=w["id"])
            ceo = await tx.first(
                """SELECT code FROM core.employees WHERE company_id = :co AND kind = 'ceo'
                     AND status = 'active' ORDER BY hired_at LIMIT 1""",
                co=w["company_id"],
            )
            limits = rc.charter.limits
            add = max(limits.tokens_per_run, W.FLOOR_STEPS * limits.tokens_per_step)
            # ⟨2026-11-08⟩ audit M7: what fits the company's month envelope is added by code,
            # audited; only what does not fit asks the CEO
            from hq_api.domain import hiring

            env = next(
                (e for e in await hiring.envelopes(tx, w["company"]) if e.company == w["company"]),
                None,
            )
            if env is not None and env.tokens_month and env.used_month + add <= env.tokens_month:
                await tx.exec(
                    "UPDATE work.work SET status = 'in_progress' WHERE id = :id", id=w["id"]
                )
                new = await W.add_budget(tx, w, add, OR.SERVICE)
                await audit.record(
                    tx,
                    audit.SYSTEM,
                    company_id=w["company_id"],
                    action="work.budget",
                    action_class="A2",
                    target_kind="work",
                    target_ref=work_ref,
                    summary=f"+{add} tokens by code within the month envelope (budget {new})",
                )
                return
            title = f"بودجه کم است، +{add:,} بدهم؟ ({work_ref})"
            if (
                ceo is None
                or ceo["code"] == rc.emp["code"]
                or await tx.scalar(
                    """SELECT 1 FROM work.work
                       WHERE title = :t AND status IN ('queued', 'in_progress', 'waiting')""",
                    t=title,
                )
            ):
                return
            spent = (
                f"{int(w['tokens_used']):,} از {int(w['budget_tokens']):,}"
                if w["budget_tokens"] is not None
                else "سقف یک اجرا"
            )
            await W.create(
                tx,
                OR.SERVICE,
                company_id=w["company_id"],
                company_code=w["company"],
                title=title,
                brief=(
                    f"کار {work_ref} ({rc.emp['code']}) در میانه ماند چون سقف مصرفش رسید "
                    f"({spent}). اگر کار ارزشش را دارد و در پاکت ماه شرکت جا میشود، با "
                    f"work.budget (ref={work_ref}, add_tokens={add}) بودجه بده تا ادامه دهد؛ "
                    "وگرنه با یک یادداشت بگو چرا نه."
                ),
                kind="one_off",
                priority="P2",
                assignee_code=ceo["code"],
            )

    # ------------------------------------------------------------- context --
    async def _skills(self, rc: RunCtx) -> str:
        """The role's active skills and the owner's sealed rules for the role
        and for this employee, after the charter (prompt 08 §6-§7). Only what
        really went into the prompt is kept on the run and named on each model
        call (8.1 §2.12-§2.13: the section is bounded, at most 30 of each)."""
        async with await self._tx() as tx:
            active = await SK.active_for(
                tx, rc.charter.role, rc.emp["company"], rc.emp["department"]
            )
            addenda = await AC.addenda_for(tx, rc.charter.role, rc.emp["code"])
            sec = SK.prompt_section(active, addenda)
            rc.skills = sec.skills
            rc.addenda = [str(a["ref"]) for a in sec.addenda]  # teaching refs (llm meta)
            # ⟨1.6⟩ the department's identity comes first in this section: after
            # the charter, before the skills (contract §22.1); its version is kept.
            identity, identity_doc = await DM.identity(
                tx,
                await tx.scalar(
                    "SELECT department_id FROM core.employees WHERE id = :e",
                    e=rc.run["employee_id"],
                ),
            )
            await tx.exec(
                """UPDATE agents.runs SET skills = :s, addenda = :a, identity_doc = :doc
                   WHERE id = :id""",
                s=rc.skills,
                a=[a["id"] for a in sec.addenda],
                doc=identity_doc,
                id=rc.run["id"],
            )
        return "\n\n".join(x for x in (identity, sec.text) if x)

    async def _values(self, emp: dict[str, Any]) -> dict[str, str]:
        holding = await self.hub.companies.holding()
        async with await self._tx() as tx:
            tz = (
                await tx.scalar("SELECT timezone FROM owner.settings WHERE id = 1") or "Asia/Tehran"
            )
        today = datetime.now(UTC).date()
        return {
            "employee_code": emp["code"],
            "employee_title_fa": emp["title_fa"],
            "company_code": emp["company"],
            "company_name_fa": emp["company_name_fa"] or emp["company"],
            "company_name_en": emp["company_name_en"] or emp["company"],
            "holding_code": holding.code,
            "department_code": emp["department"] or "",
            "department_name_fa": emp["department_name_fa"] or "",
            "manager_code": emp["manager"] or "owner",
            "today_jalali": jalali_long(today),
            "today_gregorian": today.isoformat(),
            "owner_timezone": tz,
        }

    async def read_scope(self, rc: RunCtx) -> list[UUID]:
        """The companies a run may read: its charter's scope (prompt 5.1 §1.1),
        every company for a holding charter in the holding, else its own."""
        holding = await self.hub.companies.holding()
        # ⟨1.6⟩ a role draft reads its own company only, whatever its scope says
        # (as its principal does: security/deps.py reads the files only)
        filed = self.hub.charters is not None and rc.charter.role in self.hub.charters.roles
        if rc.charter.scope == "holding" and filed and rc.emp["company_id"] == holding.id:
            return await self.hub.companies.ids()
        return [rc.emp["company_id"]]

    async def _context(self, rc: RunCtx) -> tuple[str, list[UUID]]:
        """The trigger and what the role needs to act on it (never a secret),
        and the images it should see (attached photos, a video's key frames,
        newest first). Read in a transaction scoped to the charter (RLS), and
        every record a message points at is filtered by that scope too."""
        run, emp = rc.run, rc.emp
        images: list[UUID] = []
        if run["trigger"] == "meeting" and rc.meeting:
            # The turn's context is the code's (prompt 11 §1.4): nothing more.
            return P.trim(await scrub_async(str(rc.meeting["text"])), CONTEXT_CHARS), []
        parts = [f"# Trigger\n{run['trigger']} ({run['reason']})"]
        scope = await self.read_scope(rc)
        brief: dict[str, Any] | None = None
        work_at = 0
        last_run: str | None = None
        async with self.hub.db.tx(scope) as tx:
            lock = await tx.scalar("SELECT control.lock_state(:co)", co=run["company_id"])
            presence = await tx.one("SELECT khalvat FROM owner.presence WHERE id = 1")
            parts.append(
                f"Company {emp['company']}: lock={lock or 'none'}; owner in Khalvat: {presence['khalvat']}"
            )
            if run["work_id"] is not None:
                brief = await self._work_brief(tx, run["work_id"])
                work_at = len(parts)
                parts.append("")  # the work, filled once this transaction is over (see below)
                if run["trigger"] == "work":
                    last_run = await self._last_capped(tx, run)
            if run["thread_id"] is not None:
                msgs = await tx.all(
                    """SELECT ref, author_kind, author_code, body, links, attachments, kind
                       FROM msg.messages WHERE thread_id = :t ORDER BY seq DESC LIMIT :n""",
                    t=run["thread_id"],
                    n=THREAD_MESSAGES,
                )
                seen = await self._visible_links(tx, msgs, scope)
                media = await self._attachments(tx, msgs)
                for m in msgs:  # newest first: the latest photos are the ones seen
                    for fid in m["attachments"] or []:
                        images += media.get(fid, ("", []))[1]
                lines = []
                for m in reversed(msgs):
                    who = "owner" if m["author_kind"] == "owner" else m["author_code"]
                    shown = {k: v for k, v in (m["links"] or {}).items() if (k, v) in seen}
                    links = f" links={json.dumps(shown)}" if shown else ""
                    voice = " (spoken)" if m["kind"] == "voice_transcript" else ""
                    att = "".join(
                        f"\n    attached {media[f][0]}"
                        for f in m["attachments"] or []
                        if f in media
                    )
                    lines.append(f"[{m['ref']}] {who}{voice}{links}: {m['body'][:3000]}{att}")
                parts.append(
                    "# Conversation (oldest first; answer the owner's latest)\n" + "\n".join(lines)
                )
                decision = next(
                    (
                        m["links"]["decision"]
                        for m in msgs
                        if ("decision", (m["links"] or {}).get("decision")) in seen
                    ),
                    None,
                )
                if decision:
                    d = await tx.first(
                        """SELECT d.ref, c.code AS company, d.kind, d.title, d.what, d.why, d.risk, d.reversible,
                                  d.quota_tokens, d.quota_usd, d.payload, d.status, d.proposer_code
                           FROM cartable.decisions d JOIN core.companies c ON c.id = d.company_id
                           WHERE d.ref = :r AND d.company_id = ANY(:scope)""",
                        r=decision,
                        scope=scope,
                    )
                    if d:
                        parts.append("# Decision card to review\n" + await masked_json(d))
                errand = next(
                    (
                        m["links"]["errand"]
                        for m in msgs
                        if ("errand", (m["links"] or {}).get("errand")) in seen
                    ),
                    None,
                )
                if errand:  # ⟨1.4⟩ the owner's errand this conversation is about (§18.3)
                    e = await tx.first(
                        """SELECT e.ref, e.title_fa, e.brief_md, e.status, e.due_at, e.steps,
                                  (SELECT d.ref FROM cartable.decisions d WHERE d.id = e.decision_id)
                                      AS decision
                           FROM owner.errands e WHERE e.ref = :r AND e.company_id = ANY(:scope)""",
                        r=errand,
                        scope=scope,
                    )
                    if e:
                        steps = list(e.pop("steps") or [])
                        e["brief_md"] = (e["brief_md"] or "")[:4000]
                        e["steps_done"] = len(steps)
                        e["last_steps"] = [
                            {"kind": s.get("kind"), "summary_fa": str(s.get("summary_fa"))[:300]}
                            for s in steps[-5:]
                        ]
                        parts.append(
                            "# Errand (record its steps with errand.step, end with errand.finish)\n"
                            + await masked_json(e)
                        )
            notes = await tx.all(
                "SELECT note FROM core.employee_memory WHERE employee_id = :e ORDER BY id DESC LIMIT 5",
                e=emp["id"],
            )
        if brief is not None:
            # ⟨1.16⟩ §34 the owner's order this work serves: how the owner wants it carried out,
            # the owner's words and the steps so far (newest last), the owner's open question if
            # any. The order's report is the holding's row: read across companies, this order
            # only, in a transaction of its own after the scoped one has ended (W6 g: never nested)
            from hq_api.domain import order_turns as OT

            async with await self._tx() as all_tx:
                order = await OT.dialogue(all_tx, run["work_id"])
            wake = order.get("wake") if isinstance(order, dict) else None
            if order is not None:
                # ⟨2026-11-11⟩ the hub's idle wake (order_turns: nothing runs, do task N or ask)
                # goes right after the trigger, never inside the work's JSON a long brief cuts
                brief["order"] = {k: v for k, v in order.items() if k != "wake"} if wake else order
            parts[work_at] = "# Work\n" + await masked_json(brief)
            if wake:
                parts.insert(1, "# Woken by the hub\n" + str(wake)[:WAKE_CHARS])
            if last_run:
                # ⟨2026-11-13⟩ F-0018 P5: near the top, never the part a long context cuts
                parts.insert(2 if wake else 1, last_run)
        if notes:
            parts.append(
                "# Your memory (latest first)\n" + "\n".join(f"- {n['note'][:500]}" for n in notes)
            )
        # ⟨2026-11-06⟩ what the holding gives every employee, live (outside players and their
        # state, covers and images, automations and n8n, the company's connections, links, groups
        # and lines, and how to use each): nobody claims a capability is missing or invents one
        from hq_api.domain import automations as AU
        from hq_api.domain import capabilities as CAP

        async with await self._tx() as all_tx:
            # ⟨2026-11-07⟩ a card's «تصمیم درباره‌ی D-…» item is a yes/no on what the card shows:
            # the holding's map and helpers are not its business (a hire decision cost ~155 000
            # tokens, a third of all use, before this)
            deciding = run["work_id"] is not None and bool(
                await all_tx.scalar(
                    "SELECT 1 FROM work.work WHERE id = :w AND title LIKE :t",
                    w=run["work_id"],
                    t=DECIDE_PREFIX + "%",
                )
            )
            caps = await CAP.brief(
                all_tx,
                run["company_id"],
                n8n_up=bool(AU.n8n_settings(self.hub)),
                # ⟨1.20⟩ §38.2 `technical`: its servers, hub.ops, or whom to ask
                employee_code=emp["code"],
                role=rc.charter.role,
                tools=rc.charter.tools,
                scope=rc.charter.scope,
                # ⟨2026-11-07⟩ W9 E: a run that is not work for a person carries no map
                lean=deciding or caps_scope(run["trigger"], rc.charter.kind) == "lean",
            )
        # ⟨2026-11-06⟩ kept apart from the trim: appended last, it was the first part cut from a
        # long context, and the agent then said a helper or a company did not exist
        caps_block = P.trim(
            await scrub_async(
                (
                    "# What the holding gives you (live; use it, never say it is missing)\n"
                    + json.dumps(caps, ensure_ascii=False, default=str)
                )[: CAPS_CHARS * 2]
            ),
            CAPS_CHARS,
        )
        # What a model reads never carries a secret or personal data (prompt 5.1
        # §2.1): cut first (bounded work), masked, then trimmed to size.
        raw = "\n\n".join(parts)
        text = P.trim(await scrub_async(raw[: CONTEXT_CHARS * 2]), CONTEXT_CHARS)
        return text + "\n\n" + caps_block, list(dict.fromkeys(images))

    async def _attachments(
        self, tx: Tx, msgs: list[dict[str, Any]]
    ) -> dict[UUID, tuple[str, list[UUID]]]:
        """For each attached file the run may read (RLS): a line for the prompt
        (kind, size, its transcript; never its name, never EXIF) and the image
        files to show: a photo's `agent` variant, a video's key frames (or its
        poster). Audio and video reach the model as text and frames only."""
        ids = list({f for m in msgs for f in m["attachments"] or []})
        if not ids:
            return {}
        rows = await tx.all(
            F.FILE_SQL + " WHERE f.id = ANY(:ids) AND f.variant = 'original'", ids=ids
        )
        shown = await tx.all(
            """SELECT parent_id, id, variant FROM files.files
               WHERE parent_id = ANY(:ids) AND variant IN ('agent', 'frame', 'poster')
               ORDER BY parent_id, frame_at_s NULLS FIRST, created_at""",
            ids=ids,
        )
        out: dict[UUID, tuple[str, list[UUID]]] = {}
        for r in rows:
            mine = [v for v in shown if v["parent_id"] == r["id"]]
            ref = F.render(r)
            if ref.kind == "image":
                line = f"image {ref.width}x{ref.height} (file:{ref.id}; shown below)"
                pics = [v["id"] for v in mine if v["variant"] == "agent"]
            elif ref.kind == "video":
                frames = [v["id"] for v in mine if v["variant"] == "frame"]
                pics = frames or [v["id"] for v in mine if v["variant"] == "poster"]
                line = f"video {ref.duration_s or 0:.0f} s (file:{ref.id}; {len(pics)} key frames shown below)"
            elif ref.kind == "audio":
                line, pics = f"audio {ref.duration_s or 0:.0f} s (file:{ref.id})", []
            elif ref.kind == "font":  # ⟨1.18⟩ §36.1 its family, read at upload
                family = ref.meta.family if ref.meta else None
                line, pics = f"font «{family or '?'}» {ref.mime} (file:{ref.id})", []
            else:
                line, pics = f"document {ref.mime} (file:{ref.id})", []
            if ref.status == "processing":
                line += " - still being processed"
            if ref.transcript:
                line += f"\n    transcript: {ref.transcript[:4000]}"
            out[r["id"]] = (line, pics)
        return out

    async def _with_images(self, rc: RunCtx, text: str, ids: list[UUID]) -> Any:
        """A user turn: the text alone, or the text and image blocks (bytes read
        under the run's read scope, at most MAX_IMAGES in the whole run)."""
        room = MAX_IMAGES - rc.images
        if not ids or room <= 0:
            return text
        sql = """SELECT id, mime, storage_key FROM files.files
                 WHERE id = ANY(:ids) AND kind = 'image'
                   AND variant IN ('agent', 'frame', 'poster', 'thumb')"""
        async with self.hub.db.tx(await self.read_scope(rc)) as tx:
            rows = list(await tx.all(sql, ids=ids))
        by_id = {r["id"]: r for r in rows}
        rest = [i for i in ids if i not in by_id]
        if rest:
            # ⟨1.18⟩ §36.3 the pictures of a file the owner gave the run's order (the holding's)
            async with await self._tx() as all_tx:
                granted = await F.order_grant(all_tx, str(rc.run["id"]), rest)
                if granted:
                    for r in await all_tx.all(sql, ids=list(granted)):
                        by_id[r["id"]] = r
        blocks: list[dict[str, Any]] = [{"type": "text", "text": text}]
        for fid in ids:
            r = by_id.get(fid)
            if r is None or len(blocks) > room:
                continue
            data = await self.hub.storage.get(r["storage_key"])
            blocks.append(
                {
                    "type": "image",
                    "media_type": r["mime"],
                    "data": base64.b64encode(data).decode("ascii"),
                }
            )
        rc.images += len(blocks) - 1
        return blocks if len(blocks) > 1 else text

    async def _visible_links(
        self, tx: Tx, msgs: list[dict[str, Any]], scope: list[UUID]
    ) -> set[tuple[str, Any]]:
        """The (kind, ref) links of `msgs` that resolve inside the run's read
        scope; a pointer to anything else never reaches the prompt."""
        seen: set[tuple[str, Any]] = set()
        for m in msgs:
            corrects = (m["links"] or {}).get("corrects")
            if corrects:
                seen.add(("corrects", corrects))  # a message of this same thread
        for kind, table in LINK_TABLES.items():
            refs = sorted(
                {
                    str(m["links"][kind])
                    for m in msgs
                    if isinstance((m["links"] or {}).get(kind), str)
                }
            )
            if refs:
                rows = await tx.all(
                    f"SELECT ref FROM {table} WHERE ref = ANY(:refs) AND company_id = ANY(:scope)",  # noqa: S608
                    refs=refs,
                    scope=scope,
                )
                seen |= {(kind, r["ref"]) for r in rows}
        return seen

    async def _work_brief(self, tx: Tx, work_id: UUID) -> dict[str, Any]:
        w = await tx.one(
            """SELECT w.ref, c.code AS company, d.code AS department, w.kind, w.title, w.brief, w.priority,
                      w.status, w.depth, w.due_at, w.budget_tokens, w.tokens_used, w.evidence,
                      w.created_by_kind || ':' || w.created_by_code AS created_by,
                      (SELECT ref FROM work.work p WHERE p.id = w.parent_id) AS parent
               FROM work.work w JOIN core.companies c ON c.id = w.company_id
               LEFT JOIN core.departments d ON d.id = w.department_id WHERE w.id = :id""",
            id=work_id,
        )
        w["children"] = await tx.all(
            """SELECT w.ref, e.code AS assignee, w.status, w.title FROM work.work w
               LEFT JOIN core.employees e ON e.id = w.assignee_id WHERE w.parent_id = :id ORDER BY w.created_at""",
            id=work_id,
        )
        w["deliverables"] = await tx.all(
            """SELECT d.ref, d.title, left(d.summary, 400) AS summary, e.code AS producer
               FROM cartable.deliverables d JOIN core.employees e ON e.id = d.producer_id
               WHERE d.work_id = ANY(ARRAY(SELECT id FROM work.work WHERE id = :id OR parent_id = :id))
               ORDER BY d.created_at""",
            id=work_id,
        )
        w["brief"] = (w["brief"] or "")[:8000]
        # ⟨1.15⟩ §33.7 a work split into parallel parts: every part side by side (its output, or
        # why it failed) and what to do (merge once all have ended)
        from hq_api.domain import split as SP

        if (parts := await SP.merge_brief(tx, work_id)) is not None:
            w["parallel_parts"] = parts
        # the owner's order this work serves (`order`) is added by _context, in its own transaction
        return w

    async def _reply_thread(self, rc: RunCtx) -> str | None:
        """The thread a reply goes to live: the owner's message trigger."""
        if rc.run["trigger"] != "message" or rc.run["thread_id"] is None or self.live is None:
            return None
        async with await self._tx() as tx:
            code: str | None = await tx.scalar(
                "SELECT code FROM msg.threads WHERE id = :t", t=rc.run["thread_id"]
            )
        return code

    async def _live(self, thread: str, rc: RunCtx, type_: str, data: dict[str, Any]) -> None:
        if self.live is None:
            return
        try:
            async with self.live.open(thread, rc.token) as send:
                send(type_, data)
        except Exception:  # noqa: BLE001 - a live update never fails the run
            log.warning("live update not sent", extra={"type": type_})

    async def _locked(self, company_id: UUID) -> bool:
        """A kill switch (holding or company) or a deploy freeze (contract §16.6)."""
        async with self.hub.db.raw() as tx:
            state = await tx.scalar("SELECT control.lock_state(:co)", co=company_id)
        return state is not None

    # ------------------------------------------------------------ records --
    async def _book(self, rc: RunCtx, call: ModelCall) -> None:
        """A step's usage on the run and on its work (budget accounting).
        ⟨21⟩ §29.6: the cap and the work's budget count a cache read at a
        tenth; the run's own counters (and the Token Treasury) keep the full
        figures."""
        tokens = W.effective_tokens(
            call.input_tokens, call.output_tokens, call.cache_read_tokens, call.cache_write_tokens
        )
        rc.used_tokens += tokens
        rc.last_cache_read = int(call.cache_read_tokens or 0)
        usd = Decimal(call.equiv_cost_usd or 0) + Decimal(call.cost_usd or 0)
        async with await self._tx() as tx:
            await tx.exec(
                """UPDATE agents.runs SET input_tokens = input_tokens + :i, output_tokens = output_tokens + :o,
                       cache_read_tokens = cache_read_tokens + :cr, cache_write_tokens = cache_write_tokens + :cw,
                       equiv_cost_usd = equiv_cost_usd + :eq, cost_usd = cost_usd + :c
                   WHERE id = :id""",
                id=rc.run["id"],
                i=call.input_tokens,
                o=call.output_tokens,
                cr=call.cache_read_tokens,
                cw=call.cache_write_tokens,
                eq=Decimal(call.equiv_cost_usd or 0),
                c=Decimal(call.cost_usd or 0),
            )
        if rc.run["work_id"] is not None and tokens:
            try:
                async with await self._tx() as tx:
                    await tx.exec(
                        "UPDATE work.work SET tokens_used = tokens_used + :t, usd_used = usd_used + :u WHERE id = :id",
                        id=rc.run["work_id"],
                        t=tokens,
                        u=usd,
                    )
            except DBAPIError as exc:
                if sqlstate_of(exc) != "HQB01":  # only "no budget left" ends the run's tokens
                    raise
                log.warning(
                    "work spending refused (budget used up)", extra={"run_id": str(rc.run["id"])}
                )
                rc.used_tokens = max(rc.used_tokens, rc.token_cap)

    async def _record_step(
        self, rc: RunCtx, n: int, summary: str, results: list[dict[str, Any]], call: ModelCall
    ) -> None:
        actions = [
            {
                "tool": str(r.get("tool"))[:40],
                "class": r.get("class"),
                "outcome": r.get("outcome"),
                **({"ref": str(r["ref"])[:80]} if r.get("ref") else {}),
                **({"code": str(r["code"])[:60]} if r.get("code") else {}),
                **({"hint": str(r["hint"])[:60]} if r.get("hint") else {}),
            }
            for r in results
        ]
        usage: dict[str, Any] = {
            "input": call.input_tokens,
            "output": call.output_tokens,
            "cache_read": call.cache_read_tokens,
            "cache_write": call.cache_write_tokens,
            "model": call.model,
            "status": call.status,
        }
        if not call.ok:
            # ⟨2026-11-11⟩ why the model call failed, and when it may be tried again (a quota
            # refusal's reset): requeue_runs brings the run back then; the session can say when
            usage["code"] = call.code
            if call.retry_after:
                at = datetime.now(UTC) + timedelta(seconds=int(call.retry_after))
                usage["retry_at"] = at.isoformat()
        # ⟨2026-11-11⟩ audit E(b): an action of this step did not happen; the session shows the
        # tools' real outcome for it, not the model's summary
        failed = any(did_not_happen(r) for r in results)
        if failed:
            usage["any_failed"] = True
        async with await self._tx() as tx:
            await tx.exec(
                """INSERT INTO agents.steps (run_id, company_id, n, summary_fa, actions, usage, call_id)
                   VALUES (:r, :co, :n, :s, CAST(:a AS jsonb), CAST(:u AS jsonb), CAST(:c AS uuid))
                   ON CONFLICT (run_id, n) DO NOTHING""",
                r=rc.run["id"],
                co=rc.run["company_id"],
                n=n,
                s=summary[:2000],
                a=json.dumps(actions, ensure_ascii=False),
                u=json.dumps(usage),
                c=call.call_id,
            )
            await tx.exec(
                "UPDATE agents.runs SET steps = greatest(steps, :n) WHERE id = :id",
                id=rc.run["id"],
                n=n,
            )
            await events.emit(
                tx,
                rc.emp["company"],
                "run.step",
                str(rc.run["id"]),
                {"employee": rc.emp["code"], "n": n, "actions": [a["tool"] for a in actions]},
            )
            # ⟨1.23⟩ §41.1 the session sees the step as it happens; ⟨2026-11-11⟩ a step with an
            # action that did not happen is told by its tools' outcomes («… (نشد)»), never by the
            # summary the model wrote before it knew
            await SA.on_run(
                tx, rc.run, rc.emp, "step", n=n, summary=None if failed else summary,
                actions=actions,
            )  # fmt: skip

    async def _activity(self, tx: Tx, emp: dict[str, Any], activity: str, note: str | None) -> None:
        await tx.exec(
            "UPDATE core.employees SET activity = :a, activity_note = :n, activity_at = now() WHERE id = :id",
            id=emp["id"],
            a=activity,
            n=note,
        )
        await events.emit(
            tx, emp["company"], "activity.changed", emp["code"], {"activity": activity}
        )

    # -------------------------------------------------------------- finish --
    async def _side_closed(self, tx: Tx, run: dict[str, Any]) -> None:
        """⟨1.35⟩ §57 a side talk's work whose run answered and left nothing open closes by
        itself (session_team.after_run); never fails the run's end."""
        from hq_api.domain import session_team as ST

        try:
            async with tx.conn.begin_nested():
                await ST.after_run(tx, run)
        except Exception:  # noqa: BLE001 - a run's end never fails on the side talk
            log.warning("the side work could not be closed", extra={"run": str(run.get("id"))})

    async def finish(
        self,
        run_id: str,
        state: str,
        code: str | None,
        *,
        note: str | None = None,
        partial: bool = False,
    ) -> dict[str, Any]:
        async with await self._tx() as tx:
            run = await tx.one(
                "SELECT * FROM agents.runs WHERE id = CAST(:id AS uuid) FOR UPDATE", id=run_id
            )
            if run["state"] in FINAL:
                return {"state": run["state"], "code": run["error_code"]}
            emp = await self._employee(tx, run["employee_id"])
            await self._finish(tx, run, emp, state, code, note=note, partial=partial)
        return {"state": state, "code": code}

    async def _finish(
        self,
        tx: Tx,
        run: dict[str, Any],
        emp: dict[str, Any],
        state: str,
        code: str | None,
        *,
        note: str | None,
        start: bool = True,
        partial: bool = False,
    ) -> None:
        await tx.exec(
            """UPDATE agents.runs SET state = :st, error_code = :code, note = :note, partial = :partial,
                   finished_at = now(), started_at = COALESCE(started_at, CASE WHEN :st = 'done' THEN now() END)
               WHERE id = :id""",
            id=run["id"],
            st=state,
            code=code,
            note=(note or "")[:1000] or None,
            partial=partial,
        )
        # an open direct turn counts here (unlike claim's busy): its holder is shown working until
        # the turn ends, and direct.close_run sets him at rest then
        busy = await tx.scalar(
            """SELECT 1 FROM agents.runs WHERE employee_id = :e AND state = 'running' AND id <> :id
               AND trigger <> 'talk'""",
            e=emp["id"],
            id=run["id"],
        )
        if not busy and start:
            await self._activity(tx, emp, "sleeping" if state != "failed" else "error", None)
        if state == "refused":
            await audit.record(
                tx,
                audit.SYSTEM,
                company_id=run["company_id"],
                action="run.refused",
                action_class="A0",
                target_kind="run",
                target_ref=str(run["id"]),
                summary=f"{emp['code']}: {code}"[:500],
            )
        await events.emit(
            tx,
            emp["company"],
            "run.finished",
            str(run["id"]),
            {"employee": emp["code"], "state": state, "code": code, "partial": partial},
        )
        # ⟨1.23⟩ §41.1 the session sees how the run ended (a refusal before a start too)
        await SA.on_run(tx, run, emp, "finished", state=state, code=code, partial=partial)
        if state == "done" and run.get("work_id") is not None and run["trigger"] == "work":
            await self._side_closed(tx, run)
        if run["trigger"] == "meeting":
            # ⟨1.5⟩ the meeting books the turn's tokens and queues the next (prompt 11 §1.4)
            await MF.turn_finished(tx, run)
