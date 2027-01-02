-- Read-only, no sensitive row identifiers. Require exact reviewed P4 version:
-- psql -X -v ON_ERROR_STOP=1 -v p4_version='714-mire-bog-wraith-local-p4-v1:<hash>' -f ...
-- Run under independently verified maintenance write fence after new admission
-- OFF. Existing compatible runtime must drain normally. Never delete pins,
-- force results, roll back saves or overwrite progressed player data.
\set ON_ERROR_STOP on
\if :{?p4_version}
\else
\echo 'Missing exact P4 version from reviewed release manifest'
SELECT 1/0; -- fail exit status; no mutation
\endif
SELECT :'p4_version'='714-mire-bog-wraith-local-p4-v1:9ec5507daa1c723e' AS reviewed_p4_version \gset
\if :reviewed_p4_version
\else
\echo 'Wrong P4 version: review exact installed contract first'
SELECT 1/0; -- fail exit status; no mutation
\endif
BEGIN TRANSACTION READ ONLY;
WITH pins AS (
    SELECT narrative #> '{mire_boss063,cardMire714}' AS pin,
           narrative #>> '{mire_boss063,status}' AS phase
    FROM public.characters
    WHERE narrative #> '{mire_boss063,cardMire714}' IS NOT NULL
), classified AS (
    SELECT CASE WHEN jsonb_typeof(pin) <> 'object' THEN 'unknown_or_malformed'
        WHEN pin->>'version'=:'p4_version'
          AND pin->'liveRelease714P4'=jsonb_build_object(
                'scope','live','version',:'p4_version','cohort','common-canonical-knotted-cudgel-wrap0or1-v2')
          AND phase='combat' THEN 'authorized_p4_live_marker'
        WHEN pin->>'version' IN (:'p4_version','714-mire-bog-wraith-local-p4-accessory-v1:0aa0fbae3965dd94') AND NOT (pin ? 'liveRelease714P4')
          AND phase='combat' THEN 'p4_lab_only'
        WHEN pin->>'version' IN (
             '714-mire-bog-wraith-local-p2-v1:ed09df2160a02b6a',
             '714-mire-bog-wraith-local-p2-v2:5bc599734fd7de8e',
             '714-mire-bog-wraith-local-p3-v1:e898479c89344c09')
          AND NOT (pin ? 'liveRelease714P4') AND phase='combat' THEN 'old_lab_only'
        ELSE 'unknown_or_malformed' END AS scope
    FROM pins
)
SELECT count(*) AS all_pins_block_rollback_to_013,
       count(*) FILTER(WHERE scope='authorized_p4_live_marker') AS live_p4_marker_count,
       count(*) FILTER(WHERE scope IN ('p4_lab_only','old_lab_only')) AS isolated_pins,
       count(*) FILTER(WHERE scope='unknown_or_malformed') AS unclassified_pins,
       count(*) FILTER(WHERE scope IN ('authorized_p4_live_marker','p4_lab_only','unknown_or_malformed')) AS pins_block_rollback_to_pre_p4,
       count(*)=0 AS zero_mire_card_pins_necessary_for_013
FROM classified;
COMMIT;
-- Zero is necessary, not sufficient: independently check all other pinned
-- engines, schema, backups, write fence, CI, exact SHA and compatibility.
-- Unknown pin(s) always HOLD. Counts cannot authenticate a marker or establish
-- complete state validity; use the reviewed P4 reducer for that diagnosis.
