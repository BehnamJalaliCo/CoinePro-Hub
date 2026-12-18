-- Installed by the database owner on the HQ control plane (PostgreSQL 17).
-- Run atomically with ON_ERROR_STOP. The API and runner roles have no new privileges.
SET LOCAL lock_timeout = '1200ms';
SET LOCAL statement_timeout = '6s';

CREATE TABLE IF NOT EXISTS work.studio_handoffs (
    job_id uuid PRIMARY KEY REFERENCES infra.server_jobs(id),
    workspace_id uuid UNIQUE NOT NULL, -- historical ID, owner erasure removes workspace
    session_id uuid NOT NULL REFERENCES workshop.sessions(id),
    work_id uuid NOT NULL REFERENCES work.work(id),
    source_id uuid NOT NULL REFERENCES infra.servers(id),
    target_id uuid NOT NULL REFERENCES infra.servers(id),
    tx xid8 NOT NULL DEFAULT pg_current_xact_id(),
    at timestamptz NOT NULL DEFAULT clock_timestamp(),
    CHECK (source_id <> target_id)
);
CREATE OR REPLACE TRIGGER studio_handoffs_append_only
    BEFORE UPDATE OR DELETE OR TRUNCATE ON work.studio_handoffs
    FOR EACH STATEMENT EXECUTE FUNCTION core.reject_change();

CREATE OR REPLACE VIEW work.studio_capacity WITH (security_invoker=true) AS
 SELECT s.id, s.company_id, s.hostname,
        CASE WHEN s.hostname='CoinePro-Hub' THEN 2 ELSE 1 END AS slots,
        (SELECT count(*) FROM infra.server_jobs j WHERE j.server_id=s.id
          AND j.state IN ('queued','running','awaiting_seal')) AS busy
   FROM infra.servers s JOIN core.companies c ON c.id=s.company_id
  WHERE c.kind='holding' AND c.status='active' AND s.origin='attached'
    AND s.hostname IN ('CoinePro-Hub','TraydeYar-Bot','workshop-3','workshop-4')
    AND s.state='online' AND s.via='private' AND s.work_user='studio'
    AND s.last_seen_at > now()-interval '75 seconds'
    AND s.runner_version ~ '^0\.(4\.([1-9][0-9]*)|[5-9]\.[0-9]+)$'
    AND s.labels->>'codex'='true'
    AND EXISTS (SELECT 1 FROM infra.runners a WHERE a.server_id=s.id
                  AND a.company_id=s.company_id AND a.revoked_at IS NULL);

-- Restrict moves to an untouched attempt of an active automatic Sol media flow.
-- No prior successful turn, delivery, publication, upload or session continuation.
CREATE OR REPLACE VIEW work.studio_portable WITH (security_invoker=true) AS
 SELECT j.id AS job_id, ws.id AS workspace_id, se.id AS session_id, w.id AS work_id,
        w.company_id, j.company_id AS holding_id, j.server_id AS source_id,
        w.ref AS work_ref, f.key AS flow_key, f.kit, f.kind,
        CASE WHEN pg_input_is_valid(v->>'publish_at','timestamptz')
             THEN (v->>'publish_at')::timestamptz END AS publish_at, j.created_at
   FROM infra.server_jobs j
   JOIN work.workspaces ws ON ws.last_job_id=j.id AND ws.server_id=j.server_id
       AND ws.session_id=j.session_id AND ws.work_ref=j.work_ref
   JOIN work.work w ON w.id=ws.work_id AND w.ref=ws.work_ref AND w.company_id=ws.company_id
   JOIN core.companies c ON c.id=w.company_id AND c.status='active'
   JOIN workshop.sessions se ON se.id=j.session_id AND se.server_id=j.server_id
       AND se.company_id=j.company_id
   CROSS JOIN LATERAL (SELECT w.run_meta->'flow' v) meta
   JOIN automations.flows f ON f.key=v->>'key' AND f.account=v->>'account' AND f.company_id=w.company_id
   JOIN owner.orders o ON o.ref=v->>'order' AND o.ref=j.args->>'order' AND o.company_id=j.company_id
   JOIN owner.order_reports rep ON rep.order_id=o.id AND rep.company_id=j.company_id
   JOIN agents.runs r ON r.work_id=w.id AND r.company_id=w.company_id AND r.id::text=j.args->>'run'
       AND r.employee_id=w.assignee_id
  WHERE j.state='queued' AND j.kind='claude' AND j.actor_kind='agent'
    AND j.dispatched_at IS NULL AND j.started_at IS NULL AND j.finished_at IS NULL
    AND j.last_seq=0 AND j.usage IS NULL AND j.result IS NULL AND j.transcript_file_id IS NULL
    AND NOT j.deploy AND j.decision_id IS NULL AND j.cancel_reason IS NULL
    AND j.args->>'direct'='true' AND j.args->>'hands'='true' AND j.args->>'sandbox'='auto'
    AND j.args->>'workspace'=w.ref AND j.args->>'cwd'='~/hq-workspace/'||w.ref AND se.cwd=j.args->>'cwd'
    AND j.args->>'session_ref'=se.ref AND j.args->>'resume' IS NULL AND j.args->>'session_id' IS NULL
    AND j.args->>'model'='gpt-6.2-sol' AND f.model=j.args->>'model' AND v->>'model'=f.model
    AND f.effort=j.args->>'effort'
    AND ws.state='starting' AND ws.closed_at IS NULL AND ws.close_sent_at IS NULL AND ws.remove_after IS NULL
    AND se.state='starting' AND se.runtime='company_server' AND se.external_id IS NULL
    AND se.held IS NULL AND se.grant_id IS NULL AND se.workspace_id IS NULL AND se.finished_at IS NULL
    AND w.status='in_progress' AND w.erased_at IS NULL AND w.closed_at IS NULL AND w.delivered_at IS NULL
    AND r.state='running' AND o.pace='auto' AND rep.state IN ('in_progress','waiting','blocked')
    AND rep.closed_at IS NULL AND rep.talk_stopped_at IS NULL AND rep.ended_at IS NULL
    AND control.lock_state(w.company_id) IS NULL AND control.lock_state(j.company_id) IS NULL
    AND ((f.channel='instagram' AND f.kind IN ('reel','stories')
          AND f.key ~ '^(bitmart|zaribsad|dotcoin|fxbyfx|prochart|coinetrade)_'
          AND f.account NOT IN ('behnamjalali.tech','behnamjalali_tech'))
      OR (f.channel='telegram' AND f.kind='tg_post' AND f.key IN ('bjtech_tg','bjtech_tg_breaking')
          AND f.kit='/home/studio/kits/bjtech-telegram'))
    AND f.kit ~ '^/home/studio/kits/[a-z0-9-]+$'
    AND f.state='on' AND (f.paused_until IS NULL OR f.paused_until<=now())
    AND NOT (v->>'day'=ANY(f.skips::text[])) AND v->>'sent' IS NULL
    AND NOT EXISTS (SELECT FROM infra.server_jobs prior WHERE prior.work_ref=w.ref AND prior.id<>j.id
                     AND prior.state IN ('queued','running','awaiting_seal','done'))
    AND NOT EXISTS (SELECT FROM cartable.deliverables d WHERE d.work_id=w.id)
    AND NOT EXISTS (SELECT FROM media.publications p WHERE p.source->>'work'=w.ref
        OR p.source->>'order'=o.ref OR (p.source->>'flow_key'=f.key AND p.source->>'day'=v->>'day'));

-- Take the same job lock as dispatch and re-evaluate all business predicates at commit time.
CREATE OR REPLACE FUNCTION work.apply_studio_handoff() RETURNS trigger
LANGUAGE plpgsql SECURITY INVOKER SET search_path = pg_catalog AS $$
DECLARE
    item record;
    src record;
    dst record;
BEGIN
    IF current_user <> 'hq' OR NEW.tx <> pg_current_xact_id()
       OR NOT pg_try_advisory_xact_lock(68403, 1) THEN
        RAISE EXCEPTION 'placement not available' USING ERRCODE='HQI01';
    END IF;
    PERFORM 1 FROM infra.server_jobs WHERE id=NEW.job_id AND state='queued' FOR UPDATE NOWAIT;
    IF NOT FOUND THEN RAISE EXCEPTION 'job is not queued' USING ERRCODE='HQI01'; END IF;
    PERFORM 1 FROM infra.servers WHERE id IN (NEW.source_id,NEW.target_id) ORDER BY id FOR UPDATE NOWAIT;
    SELECT * INTO src FROM work.studio_capacity WHERE id=NEW.source_id;
    SELECT * INTO dst FROM work.studio_capacity WHERE id=NEW.target_id;
    IF src.id IS NULL OR dst.id IS NULL OR src.company_id<>dst.company_id
       OR src.busy<=src.slots OR dst.busy>=dst.slots THEN
        RAISE EXCEPTION 'no spare capacity' USING ERRCODE='HQI01';
    END IF;
    SELECT * INTO item FROM work.studio_portable
      WHERE job_id=NEW.job_id AND workspace_id=NEW.workspace_id AND session_id=NEW.session_id
        AND work_id=NEW.work_id AND source_id=NEW.source_id AND holding_id=src.company_id
      FOR UPDATE NOWAIT;
    IF NOT FOUND THEN RAISE EXCEPTION 'work is pinned' USING ERRCODE='HQI01'; END IF;
    UPDATE infra.server_jobs SET server_id=NEW.target_id WHERE id=NEW.job_id AND server_id=NEW.source_id AND state='queued';
    IF NOT FOUND THEN RAISE EXCEPTION 'job changed'; END IF;
    UPDATE work.workspaces SET server_id=NEW.target_id, updated_at=now() WHERE id=NEW.workspace_id AND server_id=NEW.source_id;
    IF NOT FOUND THEN RAISE EXCEPTION 'workspace changed'; END IF;
    UPDATE workshop.sessions SET server_id=NEW.target_id WHERE id=NEW.session_id AND server_id=NEW.source_id;
    IF NOT FOUND THEN RAISE EXCEPTION 'session changed'; END IF;
    INSERT INTO work.work_events(work_id,company_id,kind,actor_kind,actor_code,data)
      VALUES (item.work_id,item.company_id,'studio_routed','service','studio-balancer',
              jsonb_build_object('from',src.hostname,'to',dst.hostname,'reason','queued_over_capacity'));
    RETURN NEW;
END $$;
CREATE OR REPLACE TRIGGER studio_handoff_apply AFTER INSERT ON work.studio_handoffs
    FOR EACH ROW EXECUTE FUNCTION work.apply_studio_handoff();

-- Reject incompatible schema upgrades instead of replacing their invariants.
DO $$
BEGIN
 IF 2 <> (SELECT count(*) FROM pg_trigger g WHERE g.tgfoid='core.keep_immutable()'::regprocedure
           AND g.tgenabled='O' AND g.tgtype=19 AND g.tgqual IS NULL
           AND (g.tgrelid,g.tgname,replace(encode(g.tgargs,'escape'),$arg$server_id\000$arg$,'')) IN (
             ('infra.server_jobs'::regclass,'server_jobs_immutable',
              $arg$id\000company_id\000kind\000actor_kind\000actor_code\000on_behalf_code\000args\000args_sha256\000created_at\000$arg$),
             ('work.workspaces'::regclass,'workspaces_immutable',
              $arg$id\000company_id\000work_id\000work_ref\000created_at\000$arg$))) THEN
    RAISE EXCEPTION 'HQ schema changed. Review placement guards before upgrading.';
 END IF;
END $$;

-- server_id remains immutable for all ordinary callers, including the owner.
-- Only this specific nested placement of a queued attempt may change it.
CREATE OR REPLACE FUNCTION work.studio_server_guard() RETURNS trigger
LANGUAGE plpgsql SECURITY INVOKER SET search_path = pg_catalog AS $$
BEGIN
    IF current_user='hq' AND pg_trigger_depth()=2 THEN
        IF EXISTS (SELECT FROM work.studio_handoffs h
                    WHERE h.tx=pg_current_xact_id() AND h.source_id=OLD.server_id AND h.target_id=NEW.server_id
                     AND ((TG_RELID='infra.server_jobs'::regclass AND h.job_id=OLD.id)
                       OR (TG_RELID='work.workspaces'::regclass AND h.workspace_id=OLD.id))) THEN
            RETURN NEW;
        END IF;
    END IF;
    RAISE EXCEPTION '%.%: server_id is immutable', TG_TABLE_SCHEMA, TG_TABLE_NAME USING ERRCODE='HQI01';
END $$;
CREATE OR REPLACE TRIGGER server_jobs_placement BEFORE UPDATE ON infra.server_jobs
    FOR EACH ROW WHEN (OLD.server_id IS DISTINCT FROM NEW.server_id) EXECUTE FUNCTION work.studio_server_guard();
CREATE OR REPLACE TRIGGER workspaces_placement BEFORE UPDATE ON work.workspaces
    FOR EACH ROW WHEN (OLD.server_id IS DISTINCT FROM NEW.server_id) EXECUTE FUNCTION work.studio_server_guard();
CREATE OR REPLACE TRIGGER server_jobs_immutable BEFORE UPDATE ON infra.server_jobs FOR EACH ROW
    EXECUTE FUNCTION core.keep_immutable('id','company_id','kind','actor_kind','actor_code','on_behalf_code','args','args_sha256','created_at');
CREATE OR REPLACE TRIGGER workspaces_immutable BEFORE UPDATE ON work.workspaces FOR EACH ROW
    EXECUTE FUNCTION core.keep_immutable('id','company_id','work_id','work_ref','created_at');
