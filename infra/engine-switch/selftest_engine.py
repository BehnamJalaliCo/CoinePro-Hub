"""hub-engine self-test: the engine rules (hq_api.engine) and the switch points in servers/flows on
every engine combination. Runs inside the api image (no network, no database):
    docker run --rm --network none -v <this dir>:/t:ro --entrypoint python coinepro-hq/api:0.1.0 /t/selftest_engine.py
Exit 0 = all pass."""
import os, importlib, json, datetime, uuid
from types import SimpleNamespace as NS
def env(e, h="", f=""):
    for k, v in (("HQ_ENGINE", e), ("HQ_ENGINE_HELPERS", h), ("HQ_ENGINE_FALLBACK", f)):
        if v is None: os.environ.pop(k, None)
        else: os.environ[k] = v
import hq_api.app  # noqa: F401  the whole app must load (routes, workers, settings)
import hq_api.worker  # noqa: F401
from hq_api import engine as E
fails = []
def eq(a, b, what):
    if a != b: fails.append(f"{what}: got {a!r} want {b!r}")
# 1 plain codex (today)
env("codex")
eq(E.normalize("claude-opus-5-5","max"), ("gpt-6.2-sol","xhigh"), "codex: opus->sol")
eq(E.normalize("gpt-6.2-sol","high"), ("gpt-6.2-sol","high"), "codex: sol stays")
eq(E.lane_models(), ("gpt-6.2-sol",), "codex lanes")
eq(E.codex_fallback(), False, "codex: no codex fb")
eq(E.claude_out_order(), ("codex","hydrogen"), "codex: claude out order")
# 2 plain claude
env("claude")
eq(E.normalize("gpt-6.2-sol","xhigh"), ("claude-opus-5-5","xhigh"), "claude: sol->opus")
eq(E.normalize("gpt-6.2-sol","high"), ("claude-sonnet-5-5","high"), "claude: sol->sonnet")
eq(E.fallback(), ("hydrogen",), "claude plain fallback")
eq(E.codex_fallback(), False, "claude plain: no codex")
eq(E.hydrogen_first(), True, "claude plain hydrogen first")
# 3 hybrid: claude + codex helper
env("claude", "codex")
eq(E.normalize("gpt-6.2-sol","high"), ("gpt-6.2-sol","high"), "hybrid: sol stays (helper)")
eq(E.normalize("claude-opus-5-5","max"), ("claude-opus-5-5","max"), "hybrid: opus stays")
eq(E.lane_models(), ("claude-opus-5-5","gpt-6.2-sol"), "hybrid lanes")
eq(E.fallback(), ("codex","hydrogen"), "hybrid default fallback")
eq(E.codex_fallback(), True, "hybrid codex fb")
env("claude", "codex", "hydrogen,codex")
eq(E.codex_fallback(), False, "hybrid hydrogen-first")
eq(E.hydrogen_first(), True, "hybrid hydrogen-first 2")
# 4 codex primary + claude helper
env("codex", "claude")
eq(E.normalize("claude-opus-5-5","max"), ("claude-opus-5-5","max"), "codex+claude: opus stays")
eq(E.claude_out_order(), ("codex","hydrogen"), "codex+claude out order")
eq(E.codex_fallback(), True, "codex+claude codex fb")
# 5 bad values never break
env("CLAUDEE", "codex,foo", "bar")
eq(E.engine(), "codex", "bad engine -> codex")
eq(E.helpers(), (), "helper equal to primary dropped")
eq(len(E.problems()), 3, "problems listed")
env("claude", "claude")
eq(E.helpers(), (), "primary never its own helper")
# servers bits
from hq_api.domain import servers as SV
def job(model, usage=None, effort="max"):
    return {"id": uuid.uuid4(), "kind":"claude", "args":{"model":model,"effort":effort,"workspace":"W-000001","prompt":"x"},
            "usage": usage, "timeout_s":60, "created_at":datetime.datetime.now(datetime.UTC), "session_ref":None,
            "actor_kind":"service","actor_code":"hq-flows","server_id":uuid.uuid4(),"company":"HQ"}
mark={"from":"claude-opus-5-5","why":"no_room","at":"x"}
env("claude","codex")
j=job("claude-opus-5-5",{"codex":mark})
eq(SV.is_codex_job(j), True, "moved job is codex")
out=SV.runner_job(j, NS(), claude_token="TOKEN")
eq(out["args"]["model"], "gpt-6.2-sol", "moved job model sol")
eq(out["args"]["effort"], "xhigh", "moved max->xhigh")
eq("claude_oauth" in out, False, "no claude token to codex job")
j2=job("claude-opus-5-5")
eq(SV.is_codex_job(j2), False, "plain claude not codex")
eq(SV.runner_job(j2, NS(), claude_token="TOKEN").get("claude_oauth"), "TOKEN", "claude job gets token")
env("codex","claude")
eq(SV.runner_job(job("claude-opus-5-5"), NS(), claude_token="TOKEN").get("claude_oauth"), "TOKEN", "codex+claude helper: token")
env("codex")
try:
    j3=job("claude-opus-5-5"); j3["args"]["workspace"]=None; SV.runner_job(j3, NS(), claude_token="TOKEN"); fails.append("codex: claude job should raise")
except Exception as e:
    pass
eq(SV.is_codex_job(job("claude-opus-5-5")), True, "codex: legacy opus in W- workspace is codex")
# flows.model_on
from hq_api.domain import flows as FL
flow=NS(model="gpt-6.2-sol", model_from=None)
env("claude","codex"); eq(FL.model_on(flow, datetime.date.today()), "gpt-6.2-sol", "hybrid flow keeps sol")
env("claude"); eq(FL.model_on(flow, datetime.date.today()), FL.DEFAULT_BUILD_MODEL, "claude flow maps sol")
print("FAILS:", len(fails))
for f in fails:
    print(" -", f)
raise SystemExit(1 if fails else 0)
