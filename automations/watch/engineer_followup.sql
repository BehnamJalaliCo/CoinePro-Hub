-- Only public order/flow codes and typed status fields. No prose or login information.
WITH flow AS MATERIALIZED (
  SELECT id,key, state='on' AND (paused_until IS NULL OR paused_until<=now()) AS enabled
  FROM automations.flows
), jobs AS MATERIALIZED (
  SELECT w.ref, f.id AS flow_id, f.key, f.enabled, w.status, w.created_at,
         w.run_meta#>>'{flow,day}' AS day, w.run_meta#>>'{flow,order}' AS order_ref,
         nullif(w.run_meta#>>'{flow,publish_at}','')::timestamptz AS due,
         w.run_meta#>>'{flow,sent}' IS NOT NULL AS handed, o.state AS phase
  FROM work.work w JOIN flow f ON f.key=w.run_meta#>>'{flow,key}'
  LEFT JOIN owner.order_reports o ON o.ref=w.run_meta#>>'{flow,order}'
  WHERE w.parent_id IS NULL AND w.erased_at IS NULL
), events AS (
  SELECT 'A-' || left(md5(a.id::text),20) AS code, 'alert' AS category, f.key,
         coalesce(a.day::text,'-') AS day, j.ref, j.order_ref, a.opened_at AS since,
         CASE WHEN a.closed_at IS NOT NULL THEN 'alert_closed'
              WHEN NOT f.enabled THEN 'inactive' ELSE 'open' END AS state,
         a.kind AS detail, j.phase, CASE WHEN a.notified_at IS NULL THEN 'no' ELSE 'yes' END AS notified
  FROM automations.alerts a JOIN flow f ON f.id=a.flow_id
  LEFT JOIN LATERAL (
     SELECT ref,order_ref,phase FROM jobs WHERE flow_id=a.flow_id AND day=a.day::text
     ORDER BY created_at DESC LIMIT 1
  ) j ON TRUE
  WHERE a.closed_at IS NULL OR a.closed_at>now()-interval '7 days'
  UNION ALL
  SELECT j.ref,'work',j.key,j.day,j.ref,j.order_ref,j.due,
         CASE WHEN NOT j.enabled THEN 'inactive'
              WHEN j.handed THEN 'handoff_recorded'
              WHEN j.status='cancelled' OR j.phase='cancelled' THEN 'cancelled'
              WHEN j.status IN ('closed','done') THEN 'closed_without_handoff'
              ELSE 'open' END,
         j.status, j.phase, NULL
  FROM jobs j WHERE j.due<now()-interval '30 minutes'
  UNION ALL
  SELECT p.ref,'publication',f.key,p.source->>'day',p.source->>'work',p.source->>'order',
         coalesce(p.scheduled_at,p.created_at),
         CASE WHEN NOT f.enabled THEN 'inactive'
              WHEN p.state='published' AND p.published_at IS NOT NULL THEN 'publication_recorded'
              WHEN p.state='cancelled' THEN 'cancelled'
              WHEN p.state IN ('scheduled','publishing') AND coalesce(p.scheduled_at,p.created_at)>=now()-interval '30 minutes'
                   THEN 'rechecking'
              ELSE 'open' END,
         p.state, p.kind, NULL
  FROM media.publications p JOIN flow f ON f.key=p.source->>'flow_key'
  WHERE p.channel IN ('instagram','telegram')

)
SELECT code,category,key,coalesce(day,'-'),coalesce(ref,'-'),coalesce(order_ref,'-'),
       extract(epoch FROM since)::bigint,state,detail,coalesce(phase,'-'),coalesce(notified,'-')
FROM events ORDER BY since DESC,code;
