-- Read-only preflight for downgrading to a runtime without the 711 contract.
-- First set ENABLE_CARD711_SPIKED_CLUB=false on the compatible runtime and
-- observe /health.card711SpikedClub=false. Let existing sessions drain.
-- Execute under an independently enforced maintenance write fence before
-- downgrading: counts nonterminal and even malformed/stranded 711 pins.
-- Any nonzero result blocks downgrade. Zero is necessary, not sufficient;
-- also satisfy all older pin, schema and restore preflight requirements.
-- Never delete, force a result or overwrite saves to make this count zero.
BEGIN TRANSACTION READ ONLY;
SELECT count(*) AS stored_711_pins_must_be_zero
FROM public.characters
WHERE narrative #>> '{edge,cardRoad431,release560}' LIKE '711-spiked-club-v1:%'
   OR narrative #>> '{edge,cardRoad431,battle,six439,gear663,contract}' LIKE '711-spiked-club-v1:%';
COMMIT;
