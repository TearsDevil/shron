-- Necessary application-state check, not authorization and not a drain switch.
-- Use a fresh consistent snapshot after fencing NEW departures AND resumption.
-- A failure/unknown state means no rollback. Returns only aggregates.
BEGIN TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY;
WITH extracted AS (
    SELECT narrative->'dry_ridge067' AS ridge
    FROM public.characters
    WHERE narrative ? 'dry_ridge067'
), classified AS (
    SELECT CASE
        WHEN jsonb_typeof(ridge) IS DISTINCT FROM 'object'
          OR ridge->'v' IS DISTINCT FROM '1'::jsonb
          OR jsonb_typeof(ridge->'away') IS DISTINCT FROM 'boolean'
          OR jsonb_typeof(ridge->'rewardGranted') IS DISTINCT FROM 'boolean'
          OR coalesce(ridge->>'step','') NOT IN
              ('briefing','tracks','supply','ascent','markers','witness','watch',
               'tower','tower_prep','battle','decision','return','paused','report','complete')
          OR coalesce(ridge->>'firstDecision','') NOT IN ('restore','burn','secret')
          OR (ridge->>'step' = 'complete' AND (
              ridge->'bossDefeated' IS DISTINCT FROM 'true'::jsonb OR
              ridge->'rewardGranted' IS DISTINCT FROM 'true'::jsonb OR
              coalesce(ridge->>'choice','') NOT IN ('beacon','silent','witness')
          ))
          OR (ridge->>'step' <> 'complete' AND ridge->'rewardGranted' = 'true'::jsonb)
          THEN 'unknown'
        WHEN ridge->'away' = 'true'::jsonb OR ridge->>'step' IN
            ('ascent','markers','witness','watch','tower','tower_prep','battle','decision','return')
            OR (ridge->'battle' IS NOT NULL AND ridge->'battle' <> 'null'::jsonb)
          THEN 'away_or_active'
        WHEN ridge->>'step' = 'report' THEN 'report'
        WHEN ridge->>'step' = 'complete' THEN 'complete'
        ELSE 'unfinished_at_home'
    END AS state
    FROM extracted
), counts AS (
    SELECT count(*) FILTER (WHERE state = 'unknown') AS unknown,
           count(*) FILTER (WHERE state = 'away_or_active') AS away_or_active,
           count(*) FILTER (WHERE state = 'report') AS unreported,
           count(*) FILTER (WHERE state = 'unfinished_at_home') AS unfinished_at_home,
           count(*) FILTER (WHERE state = 'complete') AS complete
    FROM classified
)
SELECT *, unknown=0 AND away_or_active=0 AND unreported=0 AND unfinished_at_home=0
    AS ridge_clear_for_066_if_other_checks_pass FROM counts;
COMMIT;
