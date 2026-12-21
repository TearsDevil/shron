-- Additive extension of 0004; 0.8.2 ignores the table and remains a safe rollback.
-- Run as the migration owner. No production save rows are rewritten.
BEGIN;
SET LOCAL lock_timeout = '3s';
SET LOCAL statement_timeout = '30s';
CREATE TABLE IF NOT EXISTS public.shron_remains155 (
  owner_id uuid NOT NULL,
  death_key text NOT NULL,
  loc text NOT NULL,
  event_key text,
  happened bigint NOT NULL,
  expires bigint NOT NULL,
  alias text NOT NULL,
  gender text NOT NULL,
  cause text NOT NULL,
  epitaph text NOT NULL,
  enemy text,
  loot jsonb NOT NULL CHECK (jsonb_typeof(loot) = 'array'),
  claimed boolean NOT NULL DEFAULT false,
  PRIMARY KEY (owner_id, death_key),
  CHECK (expires = happened + 259200)
);
CREATE INDEX IF NOT EXISTS shron_remains155_location
  ON public.shron_remains155 (loc, event_key, expires DESC);
CREATE INDEX IF NOT EXISTS shron_remains155_expiry ON public.shron_remains155 (expires);
ALTER TABLE public.shron_remains155 ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.shron_remains155 FROM PUBLIC;
DO $roles$
DECLARE r text;
BEGIN
  FOREACH r IN ARRAY ARRAY['anon','authenticated','service_role']
  LOOP
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = r) THEN
      EXECUTE format('REVOKE ALL ON TABLE public.shron_remains155 FROM %I', r);
    END IF;
  END LOOP;
END
$roles$;
COMMIT;
