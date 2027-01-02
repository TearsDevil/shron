-- Separate reviewed P4/P4A release preflight, read-only counts only.
-- Execute after disabling BOTH fresh live gates under an independent writer
-- fence. Do not force settlement, alter pins or restore old player progress.
-- psql -X -v p4_version='...' -v p4a_version='...' -f this_file.sql
\set ON_ERROR_STOP on
\if :{?p4_version}
\else
\echo 'Missing exact reviewed P4 version'
SELECT 1/0;
\endif
\if :{?p4a_version}
\else
\echo 'Missing exact reviewed live P4A version'
SELECT 1/0;
\endif
SELECT (:'p4_version'='714-mire-bog-wraith-local-p4-v1:9ec5507daa1c723e' AND
        :'p4a_version'='714-mire-bog-wraith-live-p4-accessory-v1:1d6406a5501dc283') AS reviewed \gset
\if :reviewed
\else
\echo 'Wrong version: review installed contract and update preflight before rollback'
SELECT 1/0;
\endif
BEGIN TRANSACTION READ ONLY;
WITH pins AS (
 SELECT narrative #> '{mire_boss063,cardMire714}' AS pin,
        narrative #>> '{mire_boss063,status}' AS phase
 FROM public.characters
 WHERE narrative #> '{mire_boss063,cardMire714}' IS NOT NULL
), classified AS (
 SELECT CASE
 WHEN jsonb_typeof(pin)<>'object' OR phase IS DISTINCT FROM 'combat' THEN 'unknown'
 WHEN pin->>'version'=:'p4_version' AND NOT (pin ? 'liveRelease714P4A')
      AND pin->'liveRelease714P4'=jsonb_build_object('scope','live','cohort','common-canonical-knotted-cudgel-wrap0or1-v2','version',:'p4_version') THEN 'p4_live'
 WHEN pin->>'version'=:'p4a_version' AND NOT (pin ? 'liveRelease714P4')
      AND pin#>>'{liveRelease714P4A,shape}' IN ('belt-back-v1','belt-fine-body-neck-torch-v1')
      AND pin->'liveRelease714P4A'=jsonb_build_object('scope','live','cohort','canonical-current-two-accessory-shapes-v1',
                'shape',pin#>>'{liveRelease714P4A,shape}','version',:'p4a_version') THEN 'p4a_live'
 WHEN NOT (pin ? 'liveRelease714P4' OR pin ? 'liveRelease714P4A')
      AND pin->>'version'='714-mire-bog-wraith-local-p4-accessory-v1:0aa0fbae3965dd94' THEN 'p4a_lab'
 WHEN NOT (pin ? 'liveRelease714P4' OR pin ? 'liveRelease714P4A')
      AND pin->>'version'=:'p4_version' THEN 'p4_lab'
 WHEN NOT (pin ? 'liveRelease714P4' OR pin ? 'liveRelease714P4A')
      AND pin->>'version' IN ('714-mire-bog-wraith-local-p2-v1:ed09df2160a02b6a',
        '714-mire-bog-wraith-local-p2-v2:5bc599734fd7de8e','714-mire-bog-wraith-local-p3-v1:e898479c89344c09') THEN 'old_lab'
 ELSE 'unknown' END AS scope
 FROM pins
)
SELECT count(*) AS all_pins_block_rollback_to_013,
 count(*) FILTER(WHERE scope='p4_live') AS live_p4_markers,
 count(*) FILTER(WHERE scope='p4a_live') AS live_p4a_markers,
 count(*) FILTER(WHERE scope IN ('p4a_lab','p4_lab','old_lab')) AS isolated_pins,
 count(*) FILTER(WHERE scope='unknown') AS unknown_pins,
 count(*) FILTER(WHERE scope IN ('p4a_live','unknown')) AS pins_block_rollback_to_pre_live_p4a,
 count(*) FILTER(WHERE scope IN ('p4a_lab','p4a_live','unknown')) AS pins_block_rollback_to_pre_accessory_runtime,
 count(*) FILTER(WHERE scope IN ('p4_live','p4a_lab','p4a_live','p4_lab','unknown')) AS pins_block_rollback_to_pre_p4,
 count(*)=0 AS zero_mire_card_pins_necessary_for_013
FROM classified;
COMMIT;
-- Zero only necessary. Existing compatible scope/marker/gear/engine checks,
-- protected backup, write fence, version and all other battle contracts still
-- required. Counts are not authorization to mutate an active save.
