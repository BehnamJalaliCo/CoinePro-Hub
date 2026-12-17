-- Run after placement.sql inside a single ROLLBACK-only transaction on a loaded queue.
DO $$
DECLARE
    a record; t record; hit integer; old_digest text;
BEGIN
    SELECT p.*,j.args_sha256 INTO STRICT a FROM work.studio_portable p
      JOIN work.studio_capacity s ON s.id=p.source_id JOIN infra.server_jobs j ON j.id=p.job_id
      WHERE s.busy>s.slots AND NOT EXISTS (SELECT FROM work.studio_handoffs h WHERE h.workspace_id=p.workspace_id)
      ORDER BY p.created_at LIMIT 1;
    SELECT * INTO STRICT t FROM work.studio_capacity WHERE busy=0 AND slots=1 AND company_id=a.holding_id LIMIT 1;
    BEGIN
        UPDATE infra.server_jobs SET server_id=t.id WHERE id=a.job_id;
        RAISE EXCEPTION 'ordinary job reassign succeeded';
    EXCEPTION WHEN SQLSTATE 'HQI01' THEN NULL; END;
    BEGIN
        UPDATE work.workspaces SET server_id=t.id WHERE id=a.workspace_id;
        RAISE EXCEPTION 'ordinary workspace reassign succeeded';
    EXCEPTION WHEN SQLSTATE 'HQI01' THEN NULL; END;
    BEGIN
        UPDATE infra.server_jobs SET args='{}' WHERE id=a.job_id;
        RAISE EXCEPTION 'job arguments were mutable';
    EXCEPTION WHEN SQLSTATE 'HQI01' THEN NULL; END;
    BEGIN
        INSERT INTO work.studio_handoffs(job_id, workspace_id, session_id, work_id, source_id, target_id)
          SELECT j.id, ws.id, j.session_id,ws.work_id,j.server_id,t.id FROM infra.server_jobs j
            JOIN work.workspaces ws ON ws.last_job_id=j.id WHERE j.state='running' AND j.server_id=a.source_id LIMIT 1;
        IF FOUND THEN RAISE EXCEPTION 'running job was moved'; END IF;
    EXCEPTION WHEN SQLSTATE 'HQI01' THEN NULL; END;
    BEGIN
        INSERT INTO work.studio_handoffs(job_id, workspace_id, session_id, work_id, source_id, target_id)
          SELECT j.id, ws.id, j.session_id,ws.work_id,j.server_id,t.id FROM infra.server_jobs j
            JOIN work.workspaces ws ON ws.last_job_id=j.id WHERE j.state='queued' AND j.server_id=a.source_id
             AND j.args->>'resume' IS NOT NULL LIMIT 1;
        IF FOUND THEN RAISE EXCEPTION 'continuation was moved'; END IF;
    EXCEPTION WHEN SQLSTATE 'HQI01' THEN NULL; END;
    INSERT INTO work.studio_handoffs(job_id, workspace_id, session_id, work_id, source_id, target_id)
        VALUES (a.job_id,a.workspace_id,a.session_id,a.work_id,a.source_id,t.id);
    SELECT count(*) INTO hit FROM infra.server_jobs j JOIN work.workspaces ws ON ws.last_job_id=j.id
       JOIN workshop.sessions se ON se.id=ws.session_id WHERE j.id=a.job_id AND j.server_id=t.id
       AND ws.server_id=t.id AND se.server_id=t.id AND j.state='queued' AND j.args_sha256=a.args_sha256;
    IF hit<>1 THEN RAISE EXCEPTION 'inconsistent placement'; END IF;
    BEGIN
        INSERT INTO work.studio_handoffs(job_id, workspace_id, session_id, work_id, source_id, target_id)
          SELECT job_id,workspace_id,session_id,work_id,source_id,t.id FROM work.studio_portable
             WHERE source_id=a.source_id LIMIT 1;
        IF FOUND THEN RAISE EXCEPTION 'exceeded capacity'; END IF;
    EXCEPTION WHEN SQLSTATE 'HQI01' THEN NULL; END;
    BEGIN
        INSERT INTO work.studio_handoffs(job_id, workspace_id, session_id, work_id, source_id, target_id)
           VALUES (a.job_id,a.workspace_id,a.session_id,a.work_id,a.source_id,t.id);
        RAISE EXCEPTION 'duplicate was accepted';
    EXCEPTION WHEN unique_violation THEN NULL; END;
    RAISE NOTICE 'OK atomic job+workspace+session, arguments, capacity, active and continuation locks, replay';
END $$;
ROLLBACK;
