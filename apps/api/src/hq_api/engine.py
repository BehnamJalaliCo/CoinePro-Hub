"""⟨2026-12-17⟩ The owner's engine switch: which AI builds the hub's work, Codex or Claude.

The owner: «هر وقت خواستیم بین کدکس و کلود مثل یک دکمه سوییچ بکنیم». One environment value,
HQ_ENGINE (`codex`, the default, or `claude`), set by `/home/Hub/bin/hub-engine` in
infra/compose/.env, decides:

- the workshop's build model (a flow's day, a direct turn, the keeper's wakes);
- which saved model names are "the other engine's" and are mapped onto this one, so a work, a
  charter or an employee override saved under one engine runs on the other after a switch;
- whether a Claude Code job may leave the hub with the hub's Claude token (claude) or is refused
  (codex: Codex never sends a Claude credential to a worker).

Nothing here reads the database: the switch script changes the rows, this module changes the code
paths. Restarting api + worker picks a new value up.
"""

from __future__ import annotations

import os

CODEX = "codex"
CLAUDE = "claude"
CODEX_MODEL = "gpt-6.2-sol"
CLAUDE_MODEL = "claude-opus-5-5"
CLAUDE_LIGHT_MODEL = "claude-sonnet-5-5"
CLAUDE_FAMILY = frozenset({"claude", "opus", "sonnet", "haiku"})
# The other names the owner banned stay banned on both engines (owner 2026-11-20: no Fable).


def engine() -> str:
    v = os.environ.get("HQ_ENGINE", CODEX).strip().lower()
    return CLAUDE if v == CLAUDE else CODEX


def is_codex() -> bool:
    return engine() == CODEX


def build_model() -> str:
    """The workshop's model on this engine."""
    return CODEX_MODEL if is_codex() else CLAUDE_MODEL


def other_build_model() -> str:
    return CLAUDE_MODEL if is_codex() else CODEX_MODEL


def build_effort() -> str:
    """A workshop turn's effort when the caller names none (Codex: high; Claude: max, as before)."""
    return "high" if is_codex() else "max"


def is_claude_name(model: object) -> bool:
    m = str(model or "").strip().lower()
    return bool(m) and m.split("-")[0] in CLAUDE_FAMILY


def is_codex_name(model: object) -> bool:
    m = str(model or "").strip().lower()
    return m.startswith(("gpt-", "codex"))


def normalize(model: object, effort: object = None) -> tuple[str, str | None]:
    """A saved (model, effort) on this engine: the other engine's names map onto this one's;
    anything else (Gemini / Hydrogen, an empty value) passes through."""
    m = str(model or "")
    e = None if effort is None else str(effort)
    if is_codex() and is_claude_name(m):
        heavy = "opus" in m.lower() or e in ("xhigh", "max")
        return CODEX_MODEL, ("xhigh" if heavy else "high")
    if not is_codex() and is_codex_name(m):
        heavy = e in ("xhigh", "max")
        return (CLAUDE_MODEL if heavy else CLAUDE_LIGHT_MODEL), e
    return m, e
