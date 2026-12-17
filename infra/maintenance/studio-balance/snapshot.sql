WITH caps AS MATERIALIZED (SELECT * FROM work.studio_capacity),
candidates AS (
 SELECT p.job_id,p.work_ref,p.kind,p.flow_key,split_part(p.kit,'/',5) AS kit,s.hostname,
   p.publish_at,p.created_at
 FROM work.studio_portable p JOIN caps s ON s.id=p.source_id AND s.company_id=p.holding_id
 WHERE s.busy>s.slots AND EXISTS (SELECT FROM caps t WHERE t.company_id=s.company_id AND t.busy<t.slots)
   AND NOT EXISTS (SELECT FROM work.studio_handoffs h WHERE h.workspace_id=p.workspace_id)
 ORDER BY (p.publish_at < now()-interval '12 hours'),p.publish_at,p.created_at,p.work_ref LIMIT 32
)
SELECT json_build_object('caps',(SELECT json_agg(c) FROM caps c),
                         'jobs',(SELECT json_agg(j) FROM candidates j));
