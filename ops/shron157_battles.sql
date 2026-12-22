-- Additive server-only extension of 0004. No existing game or save row is updated.
BEGIN;
SET LOCAL lock_timeout = '3s';
SET LOCAL statement_timeout = '30s';
CREATE TABLE IF NOT EXISTS public.shron_coop_battle157 (
  id uuid PRIMARY KEY,
  hut_id uuid NOT NULL REFERENCES huts(id) ON DELETE CASCADE,
  a_id uuid NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
  b_id uuid NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
  foe text NOT NULL,
  status text NOT NULL CHECK (status IN ('invited','active','victory','defeat','retreated','declined','expired','cancelled')),
  round_no integer NOT NULL DEFAULT 0 CHECK (round_no >= 0),
  state jsonb NOT NULL DEFAULT '{}' CHECK (jsonb_typeof(state) = 'object'),
  created_at bigint NOT NULL,
  expires_at bigint NOT NULL,
  CHECK (a_id <> b_id),
  CHECK (expires_at >= created_at)
);
CREATE TABLE IF NOT EXISTS public.shron_coop_battle_actor157 (
  char_id uuid PRIMARY KEY REFERENCES characters(id) ON DELETE CASCADE,
  session_id uuid NOT NULL REFERENCES public.shron_coop_battle157(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS shron_coop_battle_actor157_session ON public.shron_coop_battle_actor157 (session_id);
CREATE INDEX IF NOT EXISTS shron_coop_battle157_a ON public.shron_coop_battle157 (a_id, created_at DESC);
CREATE INDEX IF NOT EXISTS shron_coop_battle157_b ON public.shron_coop_battle157 (b_id, created_at DESC);
ALTER TABLE public.shron_coop_battle157 ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.shron_coop_battle_actor157 ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.shron_coop_battle157, public.shron_coop_battle_actor157 FROM PUBLIC;
DO $roles$
DECLARE r text;
BEGIN
  FOREACH r IN ARRAY ARRAY['anon','authenticated','service_role'] LOOP
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname=r) THEN
      EXECUTE format('REVOKE ALL ON TABLE public.shron_coop_battle157, public.shron_coop_battle_actor157 FROM %I', r);
    END IF;
  END LOOP;
END
$roles$;
COMMIT;
