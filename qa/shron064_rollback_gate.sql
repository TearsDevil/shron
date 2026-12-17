-- Application rollback predicate, not a drain switch. Run only on an authorized DB.
-- Set ON_ERROR_STOP in psql; a missing/failed/ambiguous result means NO-GO.
BEGIN TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY;
WITH classified AS (
    SELECT narrative AS raw, narrative->'mire060' AS old, narrative->'mire_boss063' AS story
    FROM public.characters
), counts AS (
    SELECT
        count(*) FILTER (WHERE (raw->'edge') ? 'mire' OR old->>'state' = 'active') AS old_active_or_orphaned,
        count(*) FILTER (WHERE old->>'state' = 'debrief') AS old_unreported,
        count(*) FILTER (WHERE old IS NOT NULL AND (
            jsonb_typeof(old) IS DISTINCT FROM 'object'
            OR coalesce(old->>'state', '') NOT IN ('brief','prepare','active','debrief','goal')
        )) AS old_unknown,
        count(*) FILTER (WHERE story->>'status' = 'combat' OR story->'battle'->>'status' = 'active') AS story_active_combat,
        count(*) FILTER (WHERE story->'atHut' = 'false'::jsonb OR
            story->>'status' IN ('prepare','aftermath','decision','return')
        ) AS story_in_field_or_returning,
        count(*) FILTER (WHERE story->>'status' IN ('report','pending') OR
            story->>'rewardStatus' IN ('earned','waiting')
        ) AS story_unsettled,
        count(*) FILTER (WHERE story IS NOT NULL AND (
            jsonb_typeof(story) IS DISTINCT FROM 'object'
            OR story->'version' IS DISTINCT FROM '1'::jsonb
            OR jsonb_typeof(story->'atHut') IS DISTINCT FROM 'boolean'
            OR coalesce(story->>'status', '') NOT IN
                ('available','investigation','prepare','combat','aftermath','return','decision','report','pending','complete')
            OR coalesce(story->>'rewardStatus', '') NOT IN ('none','earned','waiting','granted')
            OR (story->>'status' = 'complete' AND story->>'rewardStatus' <> 'granted')
            OR (story->>'status' <> 'complete' AND story->>'rewardStatus' = 'granted')
        )) AS story_unknown,
        count(*) FILTER (WHERE story->>'status' = 'investigation' AND story->'atHut' = 'true'::jsonb) AS story_parked_advisory
    FROM classified
), readiness AS (
    SELECT *, old_active_or_orphaned=0 AND old_unreported=0 AND old_unknown=0 AS old_clear,
        story_active_combat=0 AND story_in_field_or_returning=0 AND
        story_unsettled=0 AND story_unknown=0 AS story_clear
    FROM counts
)
SELECT *, story_clear AND old_unknown=0 AS permits_060_if_old_handler_unchanged,
          story_clear AND old_clear AS permits_0521
FROM readiness;
COMMIT;
