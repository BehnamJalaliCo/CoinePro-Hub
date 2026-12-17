-- Both engineers use the same release evidence. No free text from work reports leaves SQL.
-- Mirror HQ flows.package originals. A review archive is not a publishable reel.
WITH orders AS (
    SELECT w.id, w.company_id, w.ref, fl.key AS flow, fl.kind, w.created_at, w.status,
           w.run_meta->'flow'->>'order' AS order_ref, w.run_meta->'flow'->>'model' AS model,
           r.state AS phase, r.steps->-1->>'what_fa' AS last_step
    FROM work.work w JOIN automations.flows fl ON fl.key=w.run_meta->'flow'->>'key' AND fl.state='on'
    LEFT JOIN owner.order_reports r ON r.ref=w.run_meta->'flow'->>'order'
    WHERE w.parent_id IS NULL AND w.status IN ('in_progress','delivered')
      AND (fl.paused_until IS NULL OR fl.paused_until<=now())
      AND w.created_at > now()-interval '72 hours' AND NOT (w.run_meta->'flow' ? 'sent')
), model_jobs AS (
    -- The holding runs company orders centrally. Work and order refs are globally unique.
    SELECT DISTINCT ON (j.work_ref) j.work_ref, j.state AS run, j.created_at AS queued,
           j.started_at, j.finished_at, j.timeout_s, j.args->>'model' AS actual_model,
           j.result->>'result_fa' AS result
    FROM infra.server_jobs j JOIN orders o ON o.ref=j.work_ref
    WHERE j.kind='claude' AND j.created_at > now()-interval '73 hours'
    ORDER BY j.work_ref, j.created_at DESC
), inspect AS (
    SELECT o.*, m.*, concat_ws(' ', last_step, result) AS note, pkg.*,
           (coalesce(run,'') NOT IN ('running','dispatched') AND (
               phase IN ('waiting','delivered') OR status='delivered'
               OR (run='done' AND finished_at < now()-interval '20 minutes')
           )) AS check_files
    FROM orders o LEFT JOIN model_jobs m ON m.work_ref=o.ref
    LEFT JOIN LATERAL (
        SELECT bool_or(f.mime LIKE 'video/%' AND lower(f.name) NOT LIKE 'story%') AS video,
               bool_or(lower(f.name) IN ('caption.txt','caption.md')) AS caption,
               bool_or(f.mime LIKE 'image/%' AND lower(f.name) LIKE 'cover%') AS cover,
               bool_or(lower(f.name) LIKE '%.zip') AS archive
        FROM cartable.deliverables d JOIN files.files f
          ON f.id=ANY(d.attachments) AND f.variant='original' AND f.company_id=d.company_id AND f.size>0
        WHERE d.work_id=o.id AND d.company_id=o.company_id
    ) pkg ON TRUE
    WHERE o.created_at > now()-interval '36 hours' OR phase IN ('waiting','in_progress')
       OR run IN ('queued','dispatched','running')
), tags AS (
    SELECT ref, flow, order_ref, phase, run, queued, concat_ws(', ',
        CASE WHEN run IS NULL AND created_at<now()-interval '20 minutes' THEN 'no model job'
             WHEN run IN ('queued','dispatched') AND started_at IS NULL
              AND queued<now()-interval '30 minutes' THEN 'model not started >30m'
             WHEN run='running' AND started_at<now()-make_interval(secs=>coalesce(timeout_s,3600)+300)
                 THEN 'model past timeout'
             WHEN run='failed' THEN 'last model attempt failed'
             WHEN run='done' AND finished_at < now()-interval '30 minutes' AND phase='in_progress'
                 THEN 'model ended without handoff >30m' END,
        CASE WHEN coalesce(actual_model, model, '') <> 'gpt-6.2-sol' THEN 'last job or order not Sol' END,
        CASE WHEN phase='blocked' AND run IS DISTINCT FROM 'running' THEN 'order blocked' END,
        CASE WHEN note ~* '(جهش (پایانی|صدا)|بررسی صدا.{0,30}(ایراد|رد شد)|صدا.{0,30}(نپذیرفت|مردود|رد شد|تأیید نشد|ایراد داشت|ردشده|تایید نشد|پرش دارد)|audio.{0,25}(fail|rejected)|ناپیوستگی صدا)' THEN 'voice QC issue reported' END,
        CASE WHEN note ~* '(فایل|صدا|گویندگی).{0,35}(نرسیده|دریافت نشد|یافت نشد|نداریم|نیست|جا افتاد)' THEN 'missing input reported' END,
        CASE WHEN check_files AND note ~* '(بازبینی|منتظر (پاسخ|تأیید|اجازه)|در انتظار (پاسخ|تأیید)|خارج از صف انتشار|review)' THEN 'review or confirmation pending' END,
        CASE WHEN check_files AND kind='reel' AND archive AND (video IS NOT TRUE OR cover IS NOT TRUE OR caption IS NOT TRUE) THEN 'archive present' END,
        CASE WHEN check_files AND kind='reel' AND video IS NOT TRUE THEN 'no reel video registered' END,
        CASE WHEN check_files AND kind='reel' AND cover IS NOT TRUE THEN 'no cover registered' END,
        CASE WHEN check_files AND kind IN ('reel','video') AND caption IS NOT TRUE THEN 'no caption registered' END,
        CASE WHEN check_files AND kind='video' AND video IS NOT TRUE AND NOT EXISTS (
            SELECT 1 FROM infra.server_jobs l,
                 jsonb_array_elements(coalesce(l.result->'files_skipped','[]'::jsonb)) f
            WHERE l.work_ref=inspect.ref AND l.created_at>now()-interval '73 hours' AND l.kind='claude' AND l.state='done' AND f->>'name'='video.mp4'
        ) THEN 'no long video registered' END
    ) AS findings FROM inspect
)
SELECT ref, flow, findings, order_ref, phase, run AS latest_model_state,
       to_char(queued AT TIME ZONE 'Asia/Tehran','MM-DD HH24:MI') AS job_created_tehran
FROM tags WHERE findings<>'' ORDER BY ref DESC;
