INSERT INTO work.studio_handoffs(job_id, workspace_id, session_id, work_id, source_id, target_id)
 SELECT p.job_id,p.workspace_id,p.session_id,p.work_id,p.source_id,t.id
 FROM work.studio_portable p
 JOIN work.studio_capacity s ON s.id=p.source_id AND s.company_id=p.holding_id
 JOIN work.studio_capacity t ON t.company_id=p.holding_id
 WHERE p.job_id=:'job'::uuid AND p.work_ref=:'ref'
    AND p.flow_key=:'flow' AND p.kit='/home/studio/kits/'||:'kit'
    AND s.id=:'src'::uuid AND t.id=:'dst'::uuid
    AND s.busy>s.slots AND t.busy<t.slots
 ON CONFLICT DO NOTHING RETURNING 'moved';
