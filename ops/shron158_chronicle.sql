-- Additive, private. No historical inference or rewrite of saved players.
BEGIN;
SET LOCAL lock_timeout = '3s';
SET LOCAL statement_timeout = '45s';

CREATE TABLE IF NOT EXISTS public.shron_chronicle_epoch158 (
  singleton boolean PRIMARY KEY DEFAULT true CHECK (singleton),
  started_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
INSERT INTO public.shron_chronicle_epoch158 (singleton) VALUES (true) ON CONFLICT DO NOTHING;

CREATE TABLE IF NOT EXISTS public.shron_chronicle_state158 (
  hut_id uuid PRIMARY KEY, -- Logical Hut FK: avoid crossing the Character→Hut lock order.
  head bigint NOT NULL DEFAULT 0 CHECK (head >= 0),
  tallies jsonb NOT NULL DEFAULT '{}' CHECK (jsonb_typeof(tallies) = 'object')
);
CREATE TABLE IF NOT EXISTS public.shron_chronicle_entry158 (
  hut_id uuid NOT NULL REFERENCES public.shron_chronicle_state158(hut_id) ON DELETE CASCADE,
  id bigint NOT NULL CHECK (id > 0),
  created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
  kind text NOT NULL CHECK (kind IN ('arrival','hunt','boss','victory','rescue','death','return','rare','adventure','craft','discovery')),
  source_key text NOT NULL CHECK (length(source_key) BETWEEN 1 AND 220),
  landmark_key text CHECK (length(landmark_key) BETWEEN 1 AND 120),
  inscription text NOT NULL,
  actors jsonb NOT NULL CHECK (jsonb_typeof(actors) = 'array' AND jsonb_array_length(actors) BETWEEN 1 AND 10),
  PRIMARY KEY (hut_id,id),
  UNIQUE (hut_id,kind,source_key)
);
CREATE UNIQUE INDEX IF NOT EXISTS chronicle158_landmark ON public.shron_chronicle_entry158(hut_id,landmark_key)
 WHERE landmark_key IS NOT NULL;
CREATE INDEX IF NOT EXISTS chronicle158_great ON public.shron_chronicle_entry158(hut_id,id DESC)
 WHERE landmark_key IS NOT NULL;
CREATE INDEX IF NOT EXISTS chronicle158_kind ON public.shron_chronicle_entry158(hut_id,kind,id DESC);
CREATE INDEX IF NOT EXISTS chronicle158_fallen ON public.shron_chronicle_entry158(hut_id,id DESC)
 WHERE kind IN ('death','return');

-- Existing ties are not reconstructed. New invitations are strictly ordered at INSERT
-- after acquiring the common character locks. No random UUID is used for new ties.
CREATE SEQUENCE IF NOT EXISTS public.shron_coop156_invitation_order158 AS bigint;
ALTER TABLE public.shron_coop156 ADD COLUMN IF NOT EXISTS creation_order bigint;
ALTER TABLE public.shron_coop156 ALTER COLUMN creation_order
 SET DEFAULT nextval('public.shron_coop156_invitation_order158');
CREATE UNIQUE INDEX IF NOT EXISTS coop156_creation_order158 ON public.shron_coop156(creation_order)
 WHERE creation_order IS NOT NULL;

ALTER TABLE public.shron_chronicle_epoch158 ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.shron_chronicle_state158 ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.shron_chronicle_entry158 ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.shron_chronicle_epoch158, public.shron_chronicle_state158, public.shron_chronicle_entry158 FROM PUBLIC;
REVOKE ALL ON SEQUENCE public.shron_coop156_invitation_order158 FROM PUBLIC;
DO $private$
DECLARE r text;
BEGIN
  FOREACH r IN ARRAY ARRAY['anon','authenticated','service_role'] LOOP
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname=r) THEN
      EXECUTE format('REVOKE ALL ON TABLE public.shron_chronicle_epoch158, public.shron_chronicle_state158, public.shron_chronicle_entry158 FROM %I',r);
      EXECUTE format('REVOKE ALL ON SEQUENCE public.shron_coop156_invitation_order158 FROM %I',r);
    END IF;
  END LOOP;
END
$private$;
COMMIT;
