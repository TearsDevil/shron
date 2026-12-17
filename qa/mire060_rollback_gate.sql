BEGIN TRANSACTION READ ONLY;
WITH pending AS (
  SELECT
    count(*) FILTER (WHERE narrative -> 'edge' ->> 'mire' IS NOT NULL
                      OR narrative -> 'mire060' ->> 'state' = 'active') AS active_or_inconsistent,
    count(*) FILTER (WHERE narrative -> 'mire060' ->> 'state' = 'debrief') AS pending_debrief
  FROM public.characters
)
SELECT *, active_or_inconsistent = 0 AND pending_debrief = 0 AS can_rollback
FROM pending;
COMMIT;
