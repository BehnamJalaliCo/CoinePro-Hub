#!/usr/bin/env python3
"""One character-sheet job through the hub's egress (ChatGPT web, task `slides`, limit 1).
usage: sheetjob.py PROMPT_FILE OUT_PNG REF1 [REF2 ...]
Respect the shared browser, holds and cooldown. Bound starvation behind queued stills.
Only ChatGPT Chat is supported. The recipe confirms the active Chat button before it sends the job.
Prints only a short status line; never prints cookies/secrets or the image."""
import base64, json, os, subprocess, sys, tempfile, time, threading
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path

WORKER, PG = "coinepro-hq-worker-1", "coinepro-hq-postgres-1"
MODE = os.environ.get("DCZ_GPT_MODE", "chat").strip().lower() or "chat"
if MODE != "chat":
    raise SystemExit("DontCallZero pictures require ChatGPT Chat.")
CHAT_RECIPE = "2026-12-13.3"
# Keep the potentially large stdin and stdout of a production still out of
# the 512 MiB central workflow worker. This process has no keys, profile or
# mounts and can only reach the shared internal egress network. No stdout
# logging of either the response or input. One invocation per reserved job.
RELAY = ("docker","run","--rm","--pull=never","--log-driver=none","--network=hq-egress-api",
         "--label=com.coinepro.role=dcz-still-transfer","--read-only","--cap-drop=ALL",
         "--security-opt=no-new-privileges","--pids-limit=24","--memory=256m",
         "--memory-swap=256m","--cpus=1","--user=10001:10001","-i",
         "--entrypoint=/usr/local/bin/python","coinepro-hq/api:0.1.0","-IB","-c")
CLIENT = r"""
import json, os, sys, httpx
job = json.loads(sys.stdin.readline())
url = os.environ.get("SUPPORT_EGRESS_URL", "http://egress:8090").rstrip("/") + "/v1/substitutes/web"
try:
    r = httpx.post(url, json=job, timeout=job["timeout_s"] + 60)
    if r.status_code >= 400:
        sys.stdout.write(json.dumps({"ok": False, "error": "http_%d" % r.status_code, "detail": r.text[:600]}))
    else:
        sys.stdout.write(r.text)
except httpx.HTTPError as e:
    sys.stdout.write(json.dumps({"ok": False, "error": "off", "detail": type(e).__name__}))
"""
# HQ web_jobs chooses the oldest ready job per player. Give a text job
# priority whenever it can be picked, including ties. A text job behind an
# older ready image cannot be picked first, even on another account. Use
# this same condition in the atomic reservation.
# Distinguish the HQ text answer parser's own cooldown from account or
# image availability. Require the exact final failure, the DB's matching
# deadline, no subsequent incident, and a recent healthy image. One slot
# only unless an actual image receipt has arrived since the previous slot.
# Never alter any shared task, the source hold, its deadline, or quota.
def image_health():
    last=0
    receipt=Path.home()/'.dcz-last-image-ok'
    try:
        if receipt.is_file() and not receipt.is_symlink():
            stamp=receipt.stat().st_mtime
            if time.time()-2700 < stamp <= time.time():
                last=int(stamp*1000000)
    except OSError:
        pass
    return f"""(p.web_error_until IS NULL OR p.web_error_until<=now() OR (
        p.player='gpt' AND p.web_account='chatgpt-web' AND p.web_last_failure='recipe_failed: 9:read'
        AND p.web_error_until>now() AND p.web_error_until<=now()+interval '45 minutes'
        AND EXISTS (SELECT FROM substitutes.calls c WHERE c.player=p.player AND c.via='web'
           AND c.task='text' AND c.state='failed' AND c.attempt=2
           AND c.state_reason=p.web_last_failure AND c.result->>'detail'='step 9:read failed: nothing to read'
           AND c.finished_at=p.web_error_until-interval '45 minutes'
           AND (p.web_last_job_at<=c.finished_at OR extract(epoch FROM p.web_last_job_at)*1000000<={last})
           AND EXISTS (SELECT FROM substitutes.calls ok WHERE ok.via='web' AND ok.player=p.player
               AND ok.state='done' AND ok.task='image'
               AND ok.finished_at BETWEEN c.finished_at-interval '90 minutes' AND c.finished_at)
           AND NOT EXISTS (SELECT FROM substitutes.calls bad WHERE bad.via='web' AND bad.player=p.player
               AND bad.finished_at>=c.finished_at AND bad.id<>c.id AND bad.state='failed')
        )))"""


def image_received():
    try:
        proof=Path.home()/'.dcz-last-image-ok'
        if not proof.is_symlink() and (not proof.exists() or proof.is_file()):
            proof.touch(mode=0o600)
    except OSError:
        pass


IMAGE_HEALTH=image_health()
GATE_SQL = """SELECT json_build_object(
 'blocking', EXISTS(SELECT FROM substitutes.players WHERE web_last_failure='wipe requested')
          OR EXISTS(SELECT FROM substitutes.calls q WHERE q.via='web' AND (
              q.state IN ('running','claimed')
              OR (q.state='queued' AND (
                   q.task IS NULL OR q.task NOT IN ('image','text')
                   OR (q.task='image' AND q.player IS DISTINCT FROM 'gpt')
                   OR (q.task='text' AND NOT EXISTS (
                       SELECT FROM substitutes.calls i
                       JOIN substitutes.players p ON p.player=i.player
                       WHERE i.via='web' AND i.player='gpt'
                         AND i.state='queued' AND i.task='image' AND i.created_at<q.created_at
                         AND p.web_state='signed_in' AND p.status='ready'
                         AND (q.player='gpt' OR p.web_error_until IS NULL OR p.web_error_until<=now())
                         AND (i.queued_at IS NULL OR i.queued_at<=now()))))))),
 'paced', coalesce((SELECT web_last_job_at>now()-interval '60 seconds'
                       FROM substitutes.players WHERE player='gpt'),false),
 'lock', (SELECT control.lock_state(c.id) FROM core.companies c WHERE c.kind='holding' ORDER BY c.created_at LIMIT 1),
 'active', (SELECT count(*) FROM substitutes.calls WHERE via='web' AND
            (state IN ('running','claimed') OR
             (player='gpt' AND state='queued' AND
              (task IS DISTINCT FROM 'image' OR queued_at IS NULL OR queued_at <= now() + interval '75 seconds')))),
 'held', (SELECT NOT """ + IMAGE_HEALTH + """ OR coalesce(limited_until > now(), false)
          OR status <> 'ready' OR coalesce(web_state <> 'signed_in',true)
          FROM substitutes.players p WHERE player='gpt'),
 'busy_recent', (SELECT count(*) FROM substitutes.calls b WHERE b.player='gpt' AND b.state = 'failed' AND b.state_reason = 'busy'
          AND coalesce(b.finished_at, b.created_at) > now() - interval '6 minutes'
          -- still owed: that caller has not sent its retry yet (a later gpt call of the same caller clears it)
          AND NOT EXISTS (SELECT 1 FROM substitutes.calls r WHERE r.player='gpt' AND r.caller_code = b.caller_code
                          AND r.created_at > coalesce(b.finished_at, b.created_at))))"""
# A delayed page retry gets one full HQ minute plus 15 s before its due
# time. A recent unresolved collision still takes precedence for six minutes.


# A completed HQ image or text uses this same seat. The ledger is evidence
# of a served turn, never evidence to override a pending text or an active job.
# Reject a credit after a claim or finish during the entire HQ minute
# opportunity, including the five-second leading guard. Older completions
# may predate our last turn and are not activity during this interval.
# The separate atomic reservation still uses the original eligibility query.
PROGRESS_SQL = """SELECT (snapshot.g::jsonb || jsonb_build_object(
  'gpt_image_finishing', EXISTS (
    SELECT 1 FROM substitutes.calls WHERE via='web' AND player='gpt'
      AND task='image' AND state='running' AND claimed_at<=now()-interval '60 seconds'
  ),
  'idle_tick_at',CASE WHEN
     EXISTS (SELECT FROM substitutes.calls WHERE via='web' AND player='gpt'
              AND state='queued' AND task='image' AND created_at<=now()-interval '2 minutes'
              AND (queued_at IS NULL OR queued_at<=now()-interval '2 minutes'))
     AND NOT EXISTS (SELECT FROM substitutes.calls WHERE via='web' AND player='gpt'
              AND (claimed_at>=date_trunc('minute',now())-interval '5 seconds'
                   OR finished_at>=date_trunc('minute',now())-interval '5 seconds'))
     THEN extract(epoch FROM now()) ELSE NULL END,
  'finished',
  coalesce((SELECT jsonb_agg(extract(epoch from done.finished_at) ORDER BY done.finished_at DESC)
    FROM (SELECT finished_at FROM substitutes.calls WHERE via='web' AND player='gpt'
          AND task IN ('image','text') AND state='done' AND finished_at BETWEEN now()-interval '8 minutes' AND now()
          ORDER BY finished_at DESC LIMIT 2) done), '[]'::jsonb)))
  FROM (""" + GATE_SQL + """ AS g) snapshot"""

def gate() -> dict:
    r = subprocess.run(["docker", "exec", "-i", "-e", "PGOPTIONS=-c default_transaction_read_only=on", PG, "psql",
                        "-U", "postgres", "-d", "hq", "-X", "-At", "-c", PROGRESS_SQL], capture_output=True, timeout=60)
    if r.returncode:
        raise RuntimeError("Browser queue check unavailable")
    g = json.loads(r.stdout.decode().strip())
    if not isinstance(g,dict) or not {"blocking","paced","active","lock","held","busy_recent"} <= g.keys():
        raise RuntimeError("Browser queue state incomplete")
    return g


# Only reserve the current browser start time, never read prompts or alter
# work, queue order, eligibility, retries, quotas or provider holds. The
# existing egress profile lock is still authoritative for the entire call.
# Use the same short SKIP LOCKED transaction as the HQ scheduler.
SLOT_SQL = """
WITH player AS MATERIALIZED (
    SELECT id FROM substitutes.players p
    WHERE player='gpt' AND web_account='chatgpt-web' AND web_state='signed_in'
      AND status='ready' AND (web_last_job_at IS NULL OR web_last_job_at<=now()-interval '60 seconds')
      AND """ + IMAGE_HEALTH + """
      AND (limited_until IS NULL OR limited_until<=now())
    FOR UPDATE SKIP LOCKED
), snapshot AS MATERIALIZED (""" + GATE_SQL + """ AS g)
UPDATE substitutes.players p SET web_last_job_at=now() FROM player,snapshot
 WHERE p.id=player.id AND (g->>'lock') IS NULL
 AND EXISTS (SELECT FROM core.companies WHERE kind='holding' AND status='active')
 AND NOT (g->>'held')::boolean AND NOT (g->>'blocking')::boolean
 AND (g->>'busy_recent')::int=0
 AND ((g->>'active')::int=0 OR FAIR_TURN)
 RETURNING 1
"""


def reserve(fair):
    r = subprocess.run(["docker","exec","-i","-e","PGOPTIONS=-c statement_timeout=2500 -c lock_timeout=500",
                        PG,"psql","-w","-U","hq","-d","hq","-X","-qAt","-v","ON_ERROR_STOP=1",
                        "-c",SLOT_SQL.replace("FAIR_TURN","true" if fair else "false")],
                       capture_output=True,timeout=10)
    if r.returncode:
        raise RuntimeError("Browser slot unavailable")
    return r.stdout.strip()==b"1"


def clear(g):
    return (g["lock"] is None and g["held"] is False and g["busy_recent"]==0
            and g["blocking"] is False and g["paced"] is False)


def served(g,last,age):
    # Share a loaded account by completed turns. No credit for pending,
    # failed, duplicate, stale or future starts. The database keeps the pace.
    times=g.get("finished")
    if not isinstance(times,list) or not 1<=len(times)<=2:
        return False
    if not all(type(t) in (float,int) and 0<t<=last+age for t in times):
        return False
    return any(t>last for t in times)


def missed_tick(g,elapsed,idle_for,wall,*,last=None):
    """Credit only a witnessed, unused minute boundary in an old, ready queue.
    HQ's regular pass starts at each whole minute. See a clear lane for at
    least five seconds before and fifteen seconds after that opportunity.
    Old receipts do not provide credit. They also do not cancel a later
    observed unused tick if every receipt predates our most recent start.
    """
    when=g.get("idle_tick_at")
    receipts=g.get("finished")
    if (type(when) not in (int,float) or not abs(wall-when)<=3
            or not (20<=idle_for<=elapsed) or not isinstance(receipts,list) or len(receipts)>2):
        return False
    if receipts and (type(last) not in (float,int) or not 0<last<when-idle_for
                     or not all(type(t) in (float,int) and 0<t<=last for t in receipts)):
        return False
    phase=when%60
    return 15<=phase<50 and idle_for>=phase+5


def book(g,paired,elapsed,stamp,*,idle_for=0,signal=None):
    credited=False
    if not clear(g):
        return False
    if g["active"]:
        if paired:
            return False
        # A completed HQ job since our last reservation earns one DCZ
        # turn as soon as the browser and the 60 s pace both allow it.
        # Without a receipt allow the HQ tick plus skew. Fall back to the
        # full 75s when a missed opportunity cannot be verified.
        # Preserve a minimum separation of two ticks under failed contention.
        if stamp.exists():
            last=stamp.stat().st_mtime
            wall=time.time()
            age=wall-last
            if age<60:
                return False
            if not served(g,last,age):
                if age<120:
                    return False
                if elapsed<75:
                    if not missed_tick(g,elapsed,idle_for,wall,last=last):
                        return False
                    credited=True
        elif elapsed<75:
            return False
    if not reserve(bool(g["active"])):
        return False
    stamp.touch(mode=0o600)
    if credited and signal is not None:
        signal['idle_tick']=True
    return True


class Pulse:
    """A local timing signal for a single production request. No prompt, response or session data."""
    def __init__(self,path):
        self.path=path
        self.start=time.monotonic()
        self.web=None
        self.last=None
        self.last_at=None

    def send(self,phase,reason,*,retry_at=None):
        if self.path is None:
            return
        tick=time.monotonic()
        if (phase,reason)==self.last and tick-self.last_at<11:
            return
        self.last=(phase,reason)
        self.last_at=tick
        if phase=="chat" and self.web is None:
            self.web=tick
        item=dict(at=datetime.now(ZoneInfo("Asia/Tehran")).isoformat(timespec="seconds"),
                  phase=phase,reason=reason,elapsed_s=round(tick-self.start,1),
                  gate_s=round((self.web if self.web is not None else tick)-self.start,1),
                  web_s=round(tick-self.web,1) if self.web is not None else 0)
        if retry_at is not None:
            item["retry_at"]=retry_at
        try:
            with tempfile.NamedTemporaryFile(mode="w",dir=self.path.parent,prefix=".pulse-",delete=False) as t:
                json.dump(item,t)
            os.replace(t.name,self.path)
        except OSError:
            # Telemetry must never cause a new paid request or lose an answer.
            pass

    def monitor(self,done):
        while not done.wait(15):
            self.send("chat","in_flight")


# The account already records its precise release timestamp. Fetch it only
# on a timed hold. No changes to the common gate or reservation predicates.
HOLD_SQL = """SELECT json_build_object(
   'release', extract(epoch from greatest(web_error_until,limited_until)),
   'reason', CASE WHEN (limited_until > now() AND
                   (web_error_until IS NULL OR limited_until >= web_error_until))
                  OR (web_error_until > now() AND web_last_failure='limited')
                  THEN 'quota_hold' ELSE 'web_hold' END)
 FROM substitutes.players
 WHERE player='gpt' AND status='ready' AND web_state='signed_in'
   AND (web_error_until > now() OR limited_until > now())"""


def held_until():
    """Read only a coarse reason and deadline. Unknown state stays behind the gate."""
    try:
        r=subprocess.run(["docker","exec","-i","-e","PGOPTIONS=-c default_transaction_read_only=on -c statement_timeout=2500",
                          PG,"psql","-U","postgres","-d","hq","-X","-qAt","-v","ON_ERROR_STOP=1",
                          "-c",HOLD_SQL],capture_output=True,timeout=6)
        if r.returncode or not r.stdout.strip():
            return None
        row=json.loads(r.stdout)
        if not isinstance(row,dict) or row.get("reason") not in ("web_hold","quota_hold"):
            return None
        release=row.get("release")
        if type(release) not in (int,float) or not 1 < release-time.time() < 31*86400:
            return None
        return row["reason"],datetime.fromtimestamp(release,ZoneInfo("Asia/Tehran")).isoformat()
    except (OSError,ValueError,TypeError,OverflowError,subprocess.SubprocessError):
        return None


def defer_timed_hold(g,paired,pulse):
    if (paired or not isinstance(getattr(pulse,"path",None),Path) or pulse.path.name!="progress.json"
            or g["lock"] is not None
            or g["held"] is not True):
        return
    held=held_until()
    if held:
        reason,stamp=held
        pulse.send("gate",reason,retry_at=stamp)
        print("FAILED 0 s",json.dumps({"error":reason,"retry_at":stamp},separators=(",",":")))
        raise SystemExit(2)


def queue_deadline(pulse):
    if pulse:
        pulse.send("error","timeout")
    print("GATE_TIMEOUT")
    raise SystemExit(2)


def ready_check_interval(g, paired):
    """Observe the brief handoff after long HQ image jobs without changing admission."""
    return 0.55 if not paired and g.get("gpt_image_finishing") is True and not g["paced"] else 3


def await_turn(paired,pulse=None):
    start = time.monotonic()
    waits = {}
    idle_since = last = None
    failures = 0
    while True:
        if failures and time.monotonic()-start>=1200:
            queue_deadline(pulse)
        reading = True
        try:
            g = gate()
            reading = False
            defer_timed_hold(g,paired,pulse)
            observed = time.monotonic()
            if observed-start >= 1200:
                queue_deadline(pulse)
            if not clear(g) or not g["active"]:
                idle_since = None
            elif idle_since is None or last is None or observed-last>10:
                # A stall in the sampler is not evidence that the browser was idle.
                idle_since = observed
            last = observed
            idle = 0 if idle_since is None else observed-idle_since
            extra={}
            if g["lock"] is not None or g["held"] is not False:
                reason, interval = "control", 30
            elif g["busy_recent"]:
                reason, interval = "collision", 10
            elif book(g,paired,observed-start,Path.home()/".dcz-last-browser-turn",idle_for=idle,signal=extra):
                return {**extra,"gate_seconds": round(time.monotonic()-start,2), "waits":waits,
                        "observed_idle_seconds":round(idle,2)}
            else:
                reason, interval = "central", ready_check_interval(g, paired)
        except (OSError,ValueError,RuntimeError,subprocess.SubprocessError):
            # A local PostgreSQL recovery is not a failure of each outstanding
            # shot. No Chat transport is started anywhere in this loop.
            # Discard any idle credit and wait here, including when a failed
            # slot acknowledgement might have committed the shared timestamp.
            idle_since = last = None
            if paired:
                return None
            failures += 1
            if pulse:
                pulse.send("gate","queue_unavailable" if reading else "reservation_uncertain")
            remaining=1200-(time.monotonic()-start)
            if remaining<=0:
                queue_deadline(pulse)
            pause=(3,6,12,20)[min(failures,4)-1] if reading else 60
            delay=min(remaining,pause)
            waits["recovery"]=waits.get("recovery",0)+round(delay,2)
            time.sleep(delay)
            continue
        failures=0
        if pulse:
            cause = ("control" if reason=="control" else "collision" if reason=="collision" else
                     "active" if g["blocking"] else "pace" if g["paced"] else
                     "turn" if g["active"] else "reserve")
            pulse.send("gate",cause)
        if paired:
            return None
        remaining = 1200 - (time.monotonic()-start)
        if remaining <= 0:
            queue_deadline(pulse)
        delay = min(interval, remaining)
        waits[reason] = waits.get(reason, 0) + round(delay, 2)
        time.sleep(delay)


def selector_status(answer):
    # A model wait happens before attachment or submit in this pinned recipe.
    # Return only fixed labels. Never retain browser screenshots or error text.
    if not (answer.get("error")=="recipe_failed" and answer.get("step")=="4:wait"
            and answer.get("recipe_version")==CHAT_RECIPE):
        return {}
    detail=str(answer.get("detail",""))
    notes=answer.get("notes")
    fallback=notes.get("image_model_fallback") if isinstance(notes,dict) else None
    outcome=next((v for pattern,v in (
            ("Chat is not the selected mode","mode"),
            ("Chat selected a different model","selection"),
            ("model selection did not settle","loading"),
            ("browser was closed","closed"),
            ("Timeout","timeout")) if pattern in detail),"unknown")
    attempt="instant" if fallback in ("pro_message_limit","pro_model_unavailable") else "primary"
    return {"guard":attempt+"_"+outcome}


def check_fallback(slug, fallback):
    if slug == "gpt-6-pro" and not fallback:
        return {}
    if slug == "gpt-6-2-instant" and fallback in ("pro_message_limit","pro_model_unavailable"):
        return {"fallback": fallback}
    raise SystemExit("Unconfirmed Chat image model selection")


def retry_reload(req):
    """Same approved recipe. Refresh once before attachments for a due no-image retry only."""
    shot=req.parent.name
    if not (shot.startswith("L") and shot[1:].isdigit() and 4<=len(shot)<=6):
        return False
    retry=req.parent.parent.parent/"image-retries"/(shot+".json")
    try:
        if retry.is_symlink() or not retry.is_file() or retry.stat().st_size>8192:
            return False
        row=json.loads(retry.read_bytes())
        if (not isinstance(row,dict) or row.get("shot")!=shot or row.get("shared") is not False
                or row.get("reason")!="recipe_failed" or row.get("step")!="13:wait"):
            return False
        after=datetime.fromisoformat(row["retry_at"])
        return after.tzinfo is not None and after.timestamp()<=time.time()
    except (OSError,ValueError,TypeError,KeyError,OverflowError,RecursionError):
        return False


def main() -> None:
    prompt, out = Path(sys.argv[1]).read_text("utf-8").strip(), Path(sys.argv[2])
    refs = [Path(p) for p in sys.argv[3:]]
    paired = os.environ.get("DCZ_TWO_STILLS") == "1"
    assert all("04-real-photo" not in str(p) for p in refs), "forbidden reference"
    job = {"account": "chatgpt-web", "task": "slides", "style": "dcz-chat-instant-v1", "prompt": prompt, "limit": 2 if paired else 1, "timeout_s": 900,
           "files": [{"name": p.name, "b64": base64.b64encode(p.read_bytes()).decode()} for p in refs]}
    req = Path(sys.argv[1])
    path = (req.with_name("progress.json") if not paired and req.name=="request.txt"
            and req.parent.parent.name=="images" and req.parent.parent.parent.name=="production" else None)
    if path and retry_reload(req):
        job["reload"]=True
    payload = (json.dumps(job) + "\n").encode()
    pulse = Pulse(path)
    timing = await_turn(paired, pulse)
    if timing is None:
        print("PAIR_DEFERRED")
        return
    t0 = time.time()
    pulse.send("chat","in_flight")
    done=threading.Event()
    observer=threading.Thread(target=pulse.monitor,args=(done,),daemon=True)
    observer.start()
    try:
        try:
            command = [*RELAY,CLIENT] if path else ["docker","exec","-i",WORKER,"python","-c",CLIENT]
            r = subprocess.run(command,input=payload,capture_output=True,timeout=1200)
        finally:
            done.set()
            observer.join()
    except subprocess.TimeoutExpired:
        pulse.send("error","timeout")
        raise
    if path and getattr(r,"returncode",0) and not r.stdout:
        code = {125:"relay_start",126:"relay_exec",127:"relay_missing",137:"relay_killed"}.get(r.returncode,"relay_exit")
        pulse.send("error",code)
        print("FAILED",int(time.time()-t0),"s",json.dumps({"error":"retry","step":code}))
        raise SystemExit(1)
    try:
        ans = json.loads(r.stdout.decode() or "{}")
    except ValueError:
        pulse.send("error","unknown")
        raise SystemExit("BAD_ANSWER: unreadable egress response")
    dt = int(time.time() - t0)
    if not ans.get("ok"):
        reason = ans.get("error")
        reason = reason if reason in ("busy","off","quota","timeout","recipe_failed","expired") else "unknown"
        if reason=="recipe_failed" and ans.get("step")=="13:wait":
            reason="no_image"
        if reason=="recipe_failed" and ans.get("step")=="11:press":
            detail=str(ans.get("detail",""))
            reason=next((code for pattern,code in (
                ("not a blank conversation","send_existing"),
                ("not the selected mode","send_mode"),
                ("submission not ready","send_disabled"),
                ("composition changed","send_changed"),
                ("submission not acknowledged","send_no_ack"),
                ("strict mode violation","send_ambiguous"),
                ("Timeout","send_timeout"),
                ("browser was closed","send_closed"),
                ("selector","send_selector"),
            ) if pattern in detail),"send_unknown")
        pulse.send("error",reason)
        # Keep the error classification used by the original resumable runner.
        meta = {k: ans[k] for k in ("error", "step", "retry_at", "recipe_version") if k in ans}
        print("FAILED", dt, "s", json.dumps({**meta, **selector_status(ans)}))
        sys.exit(1)
    # Fixed local diagnostics only. Never copy page text, account details,
    # image blobs, provider exception strings or identifiers to the ledger.
    def invalid(key):
        pulse.send("error",key)
        print("FAILED",dt,"s",json.dumps({"error":"recipe_failed","step":key}))
        raise SystemExit(1)
    if ans.get("recipe_version") != CHAT_RECIPE:
        invalid("recipe_version")
    notes = ans.get("notes") or {}
    if not isinstance(notes,dict):
        invalid("bad_notes")
    model = " ".join(str(notes.get("image_model","")).split()).replace("‑","-")
    mode = str(notes.get("image_mode","")).strip()
    if mode == "ChatGPT":
        mode = "چت"
    if mode not in {"چت","Chat"}:
        invalid("chat_mode")
    if model.replace(" ","") in {"6Pro","GPT-6Pro"}:
        invalid("unexpected_pro")
    if model.lower() not in ("instant","فوری"):
        invalid("model_picker")
    slug="gpt-6-2-instant"
    if notes.get("image_model_slug")!=slug:
        invalid("model_slug")
    if notes.get("image_model_policy")!="dcz-chat-instant-v1" or notes.get("image_model_fallback"):
        invalid("model_policy")
    provenance = {"recipe": CHAT_RECIPE, "model": slug, "model_policy":"dcz-chat-instant-v1", **timing}
    if path:
        provenance["transport"]="isolated-stdin-v1"
    if notes.get("image_submit") in tuple(m+"_"+k for m in ("button","keyboard") for k in ("turn","busy","conversation","image","cleared","pending")):
        provenance["submitted"] = notes["image_submit"]
    if job.get("reload"):
        provenance["retry_reload"]=True
    files = ans.get("files") or ([ans["file"]] if ans.get("file") else [])
    if not files:
        invalid("file_missing")
    # A single Chat request can offer two variants of the same original still.
    # This never adds a shot, relaxes a review, or changes paired-shot ordering.
    two_options = bool(path and not paired and job["limit"]==1 and len(files)==2)
    if len(files)>job["limit"] and not two_options:
        invalid("file_count")
    if any(not isinstance(f,dict) or f.get("mime") not in {"image/png","image/jpeg","image/webp"} for f in files):
        invalid("file_kind")
    if two_options:
        import hashlib
        try:
            first,other = (base64.b64decode(f["b64"], validate=True) for f in files)
            if not first or not other:
                invalid("file_missing")
            provenance["response_files"]=2
            provenance["selected_file_index"]=1
            if first!=other:
                # A variant stays out of pics, the normal candidate glob, and all counts.
                variants = req.parent/"alternatives"
                variants.mkdir(mode=0o700,exist_ok=True)
                if variants.is_symlink() or not variants.is_dir():
                    invalid("file_write")
                sha=hashlib.sha256(other).hexdigest()
                ext={"image/png":"png","image/jpeg":"jpg","image/webp":"webp"}[files[1]["mime"]]
                alt=variants/(sha+"."+ext)
                if not alt.exists():
                    with alt.open("xb") as dst:
                        dst.write(other)
                if alt.is_symlink() or alt.read_bytes()!=other:
                    invalid("file_write")
                provenance["alternative_sha256"]=sha
            else:
                provenance["duplicate_file"]=True
        except (ValueError,TypeError,KeyError,OSError):
            invalid("file_write")
        files=files[:1]
    out.parent.mkdir(parents=True, exist_ok=True)
    for i, f in enumerate(files):
        ext = "png" if f["mime"] == "image/png" else "jpg" if f["mime"] == "image/jpeg" else "webp"
        p = out if i == 0 else out.with_name(f"{out.stem}-{i + 1}.{ext}")
        if i == 0 and ext != out.suffix.lstrip("."):
            p = out.with_suffix("." + ext)
        try:
            p.write_bytes(base64.b64decode(f["b64"], validate=True))
        except (ValueError,TypeError,KeyError,OSError):
            invalid("file_write")
        print("SAVED", p, f["mime"], len(f["b64"]) * 3 // 4)
    if path and not paired and files:
        image_received()
    pulse.send("received","response")
    print("PROVENANCE", json.dumps(provenance, ensure_ascii=False))
    print("OK", dt, "s", "recipe", CHAT_RECIPE, "mode", mode, "model", model)


if __name__ == "__main__":
    main()
