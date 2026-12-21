-- One-time import of existing, unexpired Five Sparks receipts; reruns
-- preserve already claimed rows. Old clients retain their original receipts.
BEGIN;
SET LOCAL statement_timeout = '30s';
SET LOCAL lock_timeout = '3s';
WITH locations(place, loc) AS (VALUES
        ('Заросшая опушка', 'trail:overgrown_edge'),
        ('Гнилая топь', 'trail:rotting_marsh'),
        ('Горелый погост', 'trail:burnt_graveyard'),
        ('Древнее капище', 'trail:ancient_sanctum'),
        ('Чернолесье', 'road:REG_045_BLACKWOODS'),
        ('Гнилая топь', 'road:REG_045_ROTTEN_MIRE'),
        ('Заброшенный погост', 'road:REG_045_ABANDONED_GRAVEYARD'),
        ('Мёртвая деревня', 'road:REG_045_DEAD_VILLAGE'),
        ('Каменная межа', 'road:REG_045_STONE_MEZHA'),
        ('Затопленная мельница', 'road:REG_045_DROWNED_MILL'),
        ('Капище расколотого Идола', 'road:REG_045_SHATTERED_IDOL_SHRINE'),
        ('Разлом под корнями', 'road:REG_045_ROOT_RIFT')
), deaths AS (
  SELECT c.id, c.name, lower(c.gender::text) AS gender, d,
         (d->>'time')::bigint AS happened, (d->>'expiresAt')::bigint AS expires,
         CASE
           WHEN d->>'id' LIKE 'mire:%' AND d->>'place' = 'Гнилая Топь' THEN 'mire:story'
           WHEN d->>'id' LIKE 'ridge:%' AND d->>'place' = 'Сухой Кряж' THEN 'ridge:story'
           WHEN d->>'id' LIKE 'road:%' AND left(d->>'eventId', 9) = 'PROP_042_'
                AND l.loc LIKE 'trail:%' THEN l.loc
           WHEN d->>'id' LIKE 'road:%' AND left(d->>'eventId', 9) <> 'PROP_042_'
                AND l.loc LIKE 'road:%' THEN l.loc
         END AS loc
  FROM public.characters c
  CROSS JOIN LATERAL jsonb_array_elements(CASE WHEN jsonb_typeof(c.narrative->'_remains153') = 'array'
                                               THEN c.narrative->'_remains153' ELSE '[]'::jsonb END) d
  LEFT JOIN locations l ON l.place = d->>'place' AND d->>'id' LIKE 'road:%'
    AND l.loc LIKE CASE WHEN left(d->>'eventId', 9) = 'PROP_042_' THEN 'trail:%' ELSE 'road:%' END
  WHERE d->>'severity' = 'death' AND d->>'lost_spark' = 'true'
    AND d->>'time' ~ '^[0-9]{1,12}$' AND d->>'expiresAt' ~ '^[0-9]{1,12}$'
), ordered AS (
  SELECT *, lag(happened) OVER (PARTITION BY id,loc ORDER BY happened,d->>'id') AS prev
  FROM deaths WHERE loc IS NOT NULL
)
INSERT INTO public.shron_remains155
(owner_id, death_key, loc, event_key, happened, expires, alias, gender, cause, epitaph, enemy, loot)
SELECT id, d->>'id', loc, d->>'eventId', happened, expires, name, gender, d->>'cause',
       d->>'epigraph', d->>'enemyId', d->'loot'
FROM ordered
WHERE expires > floor(extract(epoch FROM now())) AND expires = happened + 259200
  AND COALESCE(d->>'eventId','') <> '' AND d->>'cause' IS NOT NULL AND d->>'epigraph' IS NOT NULL
  AND jsonb_typeof(d->'loot') = 'array' AND (prev IS NULL OR happened - prev >= 300)
ON CONFLICT (owner_id, death_key) DO NOTHING;
COMMIT;
