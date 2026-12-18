"""Require fresh production evidence before automatically resuming a media order.

Revision ID: 0072
Revises: 0071
"""

from __future__ import annotations

from hq_api.migration_sql import execute_script

revision = "0072"
down_revision = "0071"
branch_labels = None
depends_on = None

WAKE = """
CREATE OR REPLACE FUNCTION work.wake_assignee(p_work uuid, p_reason text)
RETURNS uuid LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    w record;
    reason text := left(coalesce(p_reason, ''), 200);
    signal text;
    run_id uuid;
BEGIN
    SELECT id, ref, company_id, assignee_id, status, run_meta INTO w
      FROM work.work WHERE id = p_work;
    IF NOT FOUND OR w.assignee_id IS NULL
       OR w.status NOT IN ('queued', 'in_progress', 'waiting') THEN
        RETURN NULL;
    END IF;
    IF control.lock_state(w.company_id) IS NOT NULL OR EXISTS (
        SELECT 1 FROM owner.order_reports r
         WHERE r.talk_stopped_at IS NOT NULL AND r.ended_at IS NULL
           AND w.ref = ANY(r.work_refs)
    ) THEN
        RETURN NULL;
    END IF;
    {flow_guard}
    run_id := agents.queue_run(w.assignee_id, 'work', w.id, NULL, reason, 'P1');
    {recovery_event}
    RETURN run_id;
END $$;
"""

RULES = """
-- Do not infer stage progress from chat text, a clock tick or a nonzero exit.
CREATE OR REPLACE FUNCTION work.flow_wake_signal(p_work uuid, p_reason text)
RETURNS text LANGUAGE plpgsql STABLE SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    order_row record;
    last_job record;
    source text := regexp_replace(coalesce(p_reason, ''), '^(requeue:)+', '');
    cause text := split_part(source, ':', 1);
    has_evidence boolean;
    started timestamptz;
BEGIN
    IF cause NOT IN (
        'continue', 'session_idle', 'workspace_failed', 'workshop_done',
        'creative_done', 'speech_done', 'speech_failed',
        'cover_missing', 'topic_repeat', 'family', 'art_missing', 'tg_package'
    ) THEN
        RETURN 'ordinary';
    END IF;

    SELECT w.ref, w.run_meta -> 'flow' AS flow, report.order_id
      INTO order_row
      FROM work.work w
      LEFT JOIN owner.order_reports report ON report.ref = w.run_meta -> 'flow' ->> 'order'
     WHERE w.id = p_work AND w.parent_id IS NULL AND w.run_meta ? 'flow';
    IF NOT FOUND THEN
        RETURN 'ordinary';
    END IF;
    IF order_row.flow ? 'sent' OR EXISTS (
        SELECT 1 FROM automations.flows f
         WHERE f.key = order_row.flow ->> 'key'
           AND (f.state = 'off' OR (f.state = 'paused' AND
                 (f.paused_until IS NULL OR f.paused_until > (now() AT TIME ZONE 'Asia/Tehran')::date)))
    ) THEN
        RETURN NULL;
    END IF;

    -- Completion notifications already identify the specific voice job or creative.
    IF (cause = 'creative_done' AND split_part(source, ':', 2) ~ '^CR-[0-9]+$')
       OR (cause IN ('speech_done', 'speech_failed')
           AND split_part(source, ':', 2) ~ '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$') THEN
        IF NOT EXISTS (
            SELECT 1 FROM agents.runs r WHERE r.work_id = p_work
              AND (r.reason = source OR regexp_replace(r.reason, '^(requeue:)+', '') = source)
        ) THEN
            RETURN 'arrival';
        END IF;
        RETURN NULL;
    END IF;

    SELECT j.id, j.state, j.started_at, j.created_at, j.finished_at, j.server_id,
           j.args ->> 'model' AS model
      INTO last_job
      FROM infra.server_jobs j
     WHERE j.work_ref = order_row.ref AND j.kind = 'claude'
     ORDER BY j.created_at DESC, j.id DESC LIMIT 1;
    IF NOT FOUND THEN
        -- An order without a workshop turn can be picked up once by a sweep.
        IF NOT EXISTS (
            SELECT 1 FROM agents.runs r WHERE r.work_id = p_work AND r.trigger = 'work'
              AND regexp_replace(r.reason, '^(requeue:)+', '') ~ '^(continue|session_idle|workspace_failed):'
        ) THEN
            RETURN 'start';
        END IF;
        RETURN NULL;
    END IF;
    IF last_job.state NOT IN ('done', 'failed') THEN
        RETURN NULL;
    END IF;
    SELECT greatest(coalesce(last_job.started_at, last_job.created_at), max(e.at)) INTO started
      FROM work.work_events e WHERE e.work_id = p_work AND e.kind = 'flow_auto_wake';

    SELECT EXISTS (
        SELECT 1 FROM work.work_events e WHERE e.work_id = p_work
          AND e.kind = 'flow_plan_progress' AND e.at > started
    ) OR EXISTS (
        SELECT 1 FROM cartable.deliverables d
        CROSS JOIN LATERAL unnest(d.attachments) a(file_id)
        JOIN files.files f ON f.id = a.file_id
         WHERE d.work_id = p_work AND d.produced_with ->> 'job' = last_job.id::text
           AND d.created_at > started
           AND (f.mime ~ '^(video|audio|image)/' OR lower(f.name) IN ('caption.txt', 'captions.srt'))
           AND f.sha256 IS NOT NULL
           AND NOT EXISTS (
               SELECT 1 FROM cartable.deliverables prior
               CROSS JOIN LATERAL unnest(prior.attachments) pa(file_id)
               JOIN files.files pf ON pf.id = pa.file_id AND pf.sha256 = f.sha256
                WHERE prior.work_id = p_work AND prior.created_at < d.created_at
           )
    ) OR EXISTS (
        SELECT 1 FROM files.files f
         WHERE f.meta ->> 'order_id' = order_row.order_id::text AND f.meta ->> 'made_by' = 'speech.make'
           AND f.variant = 'original' AND f.created_at > started AND f.sha256 IS NOT NULL
           AND NOT EXISTS (
               SELECT 1 FROM files.files prior WHERE prior.company_id = f.company_id
                 AND prior.sha256 = f.sha256 AND prior.meta ->> 'order_id' = order_row.order_id::text
                 AND prior.created_at < started
           )
    ) OR EXISTS (
        SELECT 1 FROM substitutes.creatives c
        JOIN substitutes.calls a ON a.id = c.call_id
         WHERE c.work_id = p_work AND cardinality(c.file_ids) > 0
           AND a.state = 'done' AND a.finished_at > started
    ) INTO has_evidence;

    IF cause IN ('cover_missing', 'topic_repeat', 'family', 'art_missing', 'tg_package')
       AND NOT EXISTS (
           SELECT 1 FROM agents.runs r WHERE r.work_id = p_work
             AND regexp_replace(r.reason, '^(requeue:)+', '') = source
       ) THEN
        -- A validator may request one concrete repair for its first rejection.
        RETURN 'repair';
    END IF;
    IF has_evidence THEN
        RETURN 'progress';
    END IF;

    -- ⟨2026-12-18 hub⟩ (owner: «کارهای ناموفق کدکس هرچی بود درستش کن») the old rule waited for
    -- another good job on the same workshop and allowed one recovery: seven days stuck forever
    -- (a timeout on an idle workshop, the switch test). Now: a failed turn is retried 10 min
    -- later, 3 times per failure streak (since the last good turn of this order).
    IF cause IN ('continue', 'session_idle', 'workspace_failed')
       AND last_job.state = 'failed' AND last_job.finished_at <= now() - interval '10 minutes'
       AND (SELECT count(*) FROM work.work_events e WHERE e.work_id = p_work AND e.kind = 'flow_recovery'
             AND e.at > coalesce((
                 SELECT max(j.finished_at) FROM infra.server_jobs j
                  WHERE j.work_ref = order_row.ref AND j.kind = 'claude' AND j.state = 'done'
             ), '-infinity'::timestamptz)) < 3 THEN
        RETURN 'recovery';
    END IF;

    -- ⟨2026-12-18 hub⟩ a finished turn that left no evidence (a picture that landed while it ran:
    -- its arrival wake was dropped by the run guard and never came again; or waiting for the
    -- morning) was never woken again. The keeper may wake it 45 min after the turn, 4 times a day.
    IF cause IN ('continue', 'session_idle')
       AND last_job.state = 'done' AND last_job.finished_at <= now() - interval '45 minutes'
       AND (SELECT count(*) FROM work.work_events e WHERE e.work_id = p_work AND e.kind = 'flow_auto_wake'
             AND e.data ->> 'signal' = 'idle' AND e.at > now() - interval '24 hours') < 4 THEN
        RETURN 'idle';
    END IF;
    RETURN NULL;
END $$;

REVOKE ALL ON FUNCTION work.flow_wake_signal(uuid, text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION work.flow_wake_signal(uuid, text) TO hq, hq_worker, hq_api;

CREATE OR REPLACE FUNCTION work.note_flow_plan_progress()
RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
BEGIN
    INSERT INTO work.work_events (work_id, company_id, kind, actor_kind, actor_code, data)
    SELECT w.id, w.company_id, 'flow_plan_progress', 'service', 'production', jsonb_build_object('task', NEW.id)
      FROM owner.order_reports report
      JOIN work.work w ON w.run_meta -> 'flow' ->> 'order' = report.ref
     WHERE report.order_id = NEW.order_id AND w.parent_id IS NULL AND w.ref = ANY(report.work_refs)
       AND NOT EXISTS (
           SELECT 1 FROM work.work_events e WHERE e.work_id = w.id AND e.kind = 'flow_plan_progress'
             AND e.data ->> 'task' = NEW.id::text
       );
    RETURN NEW;
END $$;

REVOKE ALL ON FUNCTION work.note_flow_plan_progress() FROM PUBLIC;
DROP TRIGGER IF EXISTS flow_plan_progress ON owner.session_tasks;
CREATE TRIGGER flow_plan_progress AFTER UPDATE OF state ON owner.session_tasks
FOR EACH ROW WHEN (OLD.state IS DISTINCT FROM NEW.state AND NEW.state = 'done')
EXECUTE FUNCTION work.note_flow_plan_progress();
"""

UPGRADE = RULES + WAKE.format(
    flow_guard="""
    IF w.run_meta ? 'flow' THEN
        signal := work.flow_wake_signal(w.id, reason);
        IF signal IS NULL THEN
            RETURN NULL;
        END IF;
        IF signal <> 'ordinary' THEN
            -- Do not wait on a lock held by another business transaction.
            IF NOT pg_try_advisory_xact_lock(hashtextextended(w.id::text, 17483))
               OR EXISTS (SELECT 1 FROM agents.runs r WHERE r.work_id = w.id
                   AND r.trigger = 'work' AND r.state IN ('queued', 'claimed', 'running')) THEN
                RETURN NULL;
            END IF;
            signal := work.flow_wake_signal(w.id, reason);
            IF signal IS NULL THEN
                RETURN NULL;
            END IF;
        END IF;
    END IF;
    """,
    recovery_event="""
    IF run_id IS NOT NULL AND signal IN ('start', 'progress', 'repair', 'recovery', 'idle') THEN
        INSERT INTO work.work_events (work_id, company_id, kind, actor_kind, actor_code, data)
        VALUES (w.id, w.company_id, CASE signal WHEN 'recovery' THEN 'flow_recovery' ELSE 'flow_auto_wake' END,
                'service', 'production', jsonb_build_object('run', run_id, 'signal', signal));
    END IF;
    """,
)

DOWNGRADE = WAKE.format(flow_guard="", recovery_event="") + """
DROP TRIGGER IF EXISTS flow_plan_progress ON owner.session_tasks;
DROP FUNCTION work.note_flow_plan_progress();
DROP FUNCTION work.flow_wake_signal(uuid, text);
"""


def upgrade() -> None:
    execute_script(UPGRADE)


def downgrade() -> None:
    execute_script(DOWNGRADE)
