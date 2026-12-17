"""⟨2026-12-17⟩ The owner's engine switch: which AI builds the hub's work, Codex or Claude, and
which other engines help beside it.

The owner: «هر وقت خواستیم بین کدکس و کلود مثل یک دکمه سوییچ بکنیم», and (same day) «اگر اکانت
مکس یا الترا کلود رو داشتیم بتونیم کدکس رو هم برای کمک … مثل هیدروژن استفاده بکنیم».
Three environment values, written by `/home/Hub/bin/hub-engine` into infra/compose/.env (api and
worker read them at start):

- HQ_ENGINE: the PRIMARY engine, `codex` (the default) or `claude`. It decides the workshop's
  default build model and effort, and which engine a work with no model of its own runs on.
- HQ_ENGINE_HELPERS: the other engine(s) that may run turns BESIDE the primary, comma separated
  (`codex`, `claude`; empty = none). A flow, charter or override that names a helper's model runs
  on that helper; a name of an engine that is neither primary nor helper is mapped onto the
  primary (as a plain switch always did).
- HQ_ENGINE_FALLBACK: where a turn of the primary goes when the primary has no room (every
  account full, refused or off), in order: `codex`, `claude`, `hydrogen`. Only lanes that are on
  count (`hydrogen` also needs the owner's `hydrogen_fallback` flag, servers.hydrogen_fallback_on).
  Default: the helpers in HQ_ENGINE_HELPERS order, then hydrogen.

Hydrogen (Gemini via agy) is not an "engine" here: a gemini-* model always runs on agy, on both
engines, as before.

Nothing here reads the database: the switch script changes the rows, this module changes the code
paths. Restarting api + worker picks new values up. A bad value never breaks the hub: an unknown
name is dropped and logged once by `problems()` (hub-engine status shows them).
"""

from __future__ import annotations

import os

CODEX = "codex"
CLAUDE = "claude"
HYDROGEN = "hydrogen"
ENGINES = (CODEX, CLAUDE)
LANES = (CODEX, CLAUDE, HYDROGEN)
CODEX_MODEL = "gpt-6.2-sol"
CLAUDE_MODEL = "claude-opus-5-5"
CLAUDE_LIGHT_MODEL = "claude-sonnet-5-5"
CLAUDE_FAMILY = frozenset({"claude", "opus", "sonnet", "haiku"})
# The other names the owner banned stay banned on both engines (owner 2026-11-20: no Fable).


def _words(name: str) -> list[str]:
    raw = os.environ.get(name, "")
    return [w.strip().lower() for w in raw.replace(";", ",").split(",") if w.strip()]


def engine() -> str:
    v = os.environ.get("HQ_ENGINE", CODEX).strip().lower()
    return CLAUDE if v == CLAUDE else CODEX


def is_codex() -> bool:
    return engine() == CODEX


def helpers() -> tuple[str, ...]:
    """The engines that run turns beside the primary (never the primary itself), in order."""
    out: list[str] = []
    for w in _words("HQ_ENGINE_HELPERS"):
        if w in ENGINES and w != engine() and w not in out:
            out.append(w)
    return tuple(out)


def lane_on(name: str) -> bool:
    """Whether turns may run on this engine now (it is the primary or a helper)."""
    return name == engine() or name in helpers()


def fallback() -> tuple[str, ...]:
    """Where a primary turn goes when the primary has no room, in order (only lanes that are on;
    hydrogen is always a candidate, gated by the owner's own flag at the call site)."""
    asked = _words("HQ_ENGINE_FALLBACK") or [*helpers(), HYDROGEN]
    out: list[str] = []
    for w in asked:
        if w in out or w not in LANES or w == engine():
            continue
        if w in ENGINES and not lane_on(w):
            continue
        out.append(w)
    return tuple(out)


def claude_out_order() -> tuple[str, ...]:
    """Where a CLAUDE turn goes when no Claude account has room, in order. Claude primary: the
    fallback order. Codex primary (Claude only a helper): Codex itself first, then the rest."""
    if engine() == CLAUDE:
        return fallback()
    return (CODEX, *[w for w in fallback() if w not in (CODEX, CLAUDE)])


def codex_fallback() -> bool:
    """A Claude turn with no Claude room may move to Codex now, before Hydrogen."""
    if not lane_on(CLAUDE) or not lane_on(CODEX):
        return False  # no Claude turns at all, or Codex is off
    order = [w for w in claude_out_order() if w in (CODEX, HYDROGEN)]
    return bool(order) and order[0] == CODEX


def hydrogen_first() -> bool:
    """Hydrogen comes before Codex for a Claude turn with no room (or Codex is not a lane)."""
    order = [w for w in claude_out_order() if w in (CODEX, HYDROGEN)]
    return bool(order) and order[0] == HYDROGEN


def problems() -> list[str]:
    """Values that were dropped (hub-engine status and the api's start log show them)."""
    out: list[str] = []
    raw = os.environ.get("HQ_ENGINE", "").strip().lower()
    if raw and raw not in ENGINES:
        out.append(f"HQ_ENGINE={raw!r} unknown: running on {engine()}")
    for w in _words("HQ_ENGINE_HELPERS"):
        if w not in ENGINES:
            out.append(f"HQ_ENGINE_HELPERS: {w!r} unknown, dropped")
    for w in _words("HQ_ENGINE_FALLBACK"):
        if w not in LANES:
            out.append(f"HQ_ENGINE_FALLBACK: {w!r} unknown, dropped")
        elif w in ENGINES and w != engine() and not lane_on(w):
            out.append(f"HQ_ENGINE_FALLBACK: {w!r} is not a helper, dropped")
    return out


def describe() -> dict[str, object]:
    return {
        "engine": engine(),
        "helpers": list(helpers()),
        "fallback": list(fallback()),
        "build_model": build_model(),
        "problems": problems(),
    }


def build_model() -> str:
    """The workshop's model on the primary engine."""
    return CODEX_MODEL if is_codex() else CLAUDE_MODEL


def other_build_model() -> str:
    return CLAUDE_MODEL if is_codex() else CODEX_MODEL


def lane_models() -> tuple[str, ...]:
    """The engine models a workshop turn may name now: the primary's first, then the helpers'."""
    out = [build_model()]
    for h in helpers():
        out += [CODEX_MODEL] if h == CODEX else [CLAUDE_MODEL, CLAUDE_LIGHT_MODEL]
    return tuple(dict.fromkeys(out))


def build_effort() -> str:
    """A workshop turn's effort when the caller names none (Codex: high; Claude: max, as before)."""
    return "high" if is_codex() else "max"


def is_claude_name(model: object) -> bool:
    m = str(model or "").strip().lower()
    return bool(m) and m.split("-")[0] in CLAUDE_FAMILY


def is_codex_name(model: object) -> bool:
    m = str(model or "").strip().lower()
    return m.startswith(("gpt-", "codex"))


def lane_of(model: object) -> str | None:
    """The engine a model name belongs to (None: Gemini/Hydrogen, empty, anything else)."""
    if is_claude_name(model):
        return CLAUDE
    if is_codex_name(model):
        return CODEX
    return None


def foreign(model: object) -> bool:
    """A model of an engine that is off now (neither primary nor helper)."""
    lane = lane_of(model)
    return lane is not None and not lane_on(lane)


def codex_effort(effort: object) -> str | None:
    """Codex takes low..xhigh: `max` (Claude's) is xhigh there."""
    if effort is None:
        return None
    e = str(effort)
    return "xhigh" if e == "max" else e


def normalize(model: object, effort: object = None) -> tuple[str, str | None]:
    """A saved (model, effort) now: a name of an engine that is off maps onto the primary;
    a helper's name and anything else (Gemini / Hydrogen, an empty value) pass through."""
    m = str(model or "")
    e = None if effort is None else str(effort)
    if not foreign(m):
        return m, e
    if is_codex():  # a Claude name, Claude off
        heavy = "opus" in m.lower() or e in ("xhigh", "max")
        return CODEX_MODEL, ("xhigh" if heavy else "high")
    heavy = e in ("xhigh", "max")  # a Codex name, Codex off
    return (CLAUDE_MODEL if heavy else CLAUDE_LIGHT_MODEL), e
