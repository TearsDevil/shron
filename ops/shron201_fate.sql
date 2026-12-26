-- 0.9.0 candidate: additive private control ledger, no existing saves rewritten.
-- Caller-owned transaction. Install only on isolated/explicitly authorized DB.
CREATE TABLE IF NOT EXISTS public.shron_fate201_run (
    character_id uuid PRIMARY KEY REFERENCES public.characters(id) ON DELETE CASCADE,
    revision bigint NOT NULL CHECK(revision>=0),
    state jsonb CHECK(state IS NULL OR state='null'::jsonb OR jsonb_typeof(state)='object')
);
CREATE TABLE IF NOT EXISTS public.shron_fate201_operation (
    character_id uuid NOT NULL REFERENCES public.characters(id) ON DELETE CASCADE,
    operation uuid NOT NULL,
    digest text NOT NULL CHECK(length(digest)=64),
    response jsonb NOT NULL CHECK(jsonb_typeof(response)='object'),
    PRIMARY KEY(character_id,operation)
);
CREATE TABLE IF NOT EXISTS public.shron_fate201_grant (
    character_id uuid NOT NULL REFERENCES public.characters(id) ON DELETE CASCADE,
    grant_key text NOT NULL,
    amount integer NOT NULL CHECK(amount>0 AND amount<=24500),
    PRIMARY KEY(character_id,grant_key)
);
ALTER TABLE public.shron_fate201_run ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.shron_fate201_operation ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.shron_fate201_grant ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.shron_fate201_run,public.shron_fate201_operation,public.shron_fate201_grant FROM PUBLIC;
DO $private$
DECLARE r text;
BEGIN
  FOREACH r IN ARRAY ARRAY['anon','authenticated','service_role'] LOOP
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname=r) THEN
      EXECUTE format('REVOKE ALL ON TABLE public.shron_fate201_run,public.shron_fate201_operation,public.shron_fate201_grant FROM %I',r);
    END IF;
  END LOOP;
END
$private$;
