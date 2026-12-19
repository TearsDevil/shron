-- SHR-DEV-090A: safety read ONLY; this script does not fence any writer.
-- Run only after verifying HUNT087_ACCEPT_NEW=false on the live candidate,
-- draining all writers that could still use the old settings, and re-check just
-- before switching binaries. One consistent database snapshot, no private rows.
BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY;
SET LOCAL statement_timeout = '8s';
WITH saves AS (
    SELECT narrative->'_hunt087' AS hunt, status::text AS character_status,
           (coalesce(jsonb_typeof(narrative->'edge') = 'object'
                     AND narrative->'edge' <> '{}'::jsonb, false)
            OR coalesce(narrative->'mire_boss063'->'atHut' = 'false'::jsonb, false)
            OR coalesce(narrative->'dry_ridge067'->'away' = 'true'::jsonb, false))
               AS other_known_departure
    FROM public.characters
    WHERE narrative ? '_hunt087'
), classified AS (
    SELECT CASE
        WHEN jsonb_typeof(hunt) IS DISTINCT FROM 'object'
          OR jsonb_typeof(hunt->'revision') IS DISTINCT FROM 'number'
          OR coalesce(hunt->>'revision','') !~ '^(0|[1-9][0-9]*)$' THEN 'unknown'
        WHEN hunt->>'status' = 'tracks' THEN 'tracks'
        WHEN hunt->>'status' = 'active' THEN 'active'
        -- A hunt-shaped save with unexplained expedition lock is not terminal.
        WHEN character_status = 'EXPEDITION' AND NOT other_known_departure THEN 'unknown'
        WHEN hunt->>'status' = 'idle'
          AND coalesce(hunt->'battle', 'null'::jsonb) = 'null'::jsonb
          AND coalesce(hunt->'receipt', 'null'::jsonb) = 'null'::jsonb THEN 'idle'
        WHEN hunt->>'status' IN ('victory','defeat','retreated','found','lost')
          AND jsonb_typeof(hunt->'receipt') = 'object'
          AND jsonb_typeof(hunt->'receipt'->'loot') = 'array'
          AND (
            (coalesce(hunt->'battle','null'::jsonb) = 'null'::jsonb
                AND hunt->>'status' IN ('retreated','found','lost'))
            OR (jsonb_typeof(hunt->'battle')='object'
                AND hunt->>'status' IN ('victory','defeat','retreated')
                AND hunt->'battle'->>'status' = hunt->>'status')
          ) THEN 'terminal'
        ELSE 'unknown'
    END AS state FROM saves
), occupancy AS (
    SELECT count(*) FILTER(WHERE state='tracks') AS tracks,
           count(*) FILTER(WHERE state='active') AS active,
           count(*) FILTER(WHERE state='unknown') AS unknown,
           count(*) FILTER(WHERE state='idle') AS idle,
           count(*) FILTER(WHERE state='terminal') AS terminal
    FROM classified
)
SELECT *, tracks=0 AND active=0 AND unknown=0 AS hunt_clear_for_rollback
FROM occupancy;
COMMIT;
