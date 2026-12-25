-- Private one-time owner reset archive; no active rows modified; revision remains 0004.
BEGIN;
SET LOCAL lock_timeout='3s';
SET LOCAL statement_timeout='30s';
CREATE TABLE IF NOT EXISTS public.shron_owner_reset211a (
    id uuid PRIMARY KEY,
    user_id uuid NOT NULL UNIQUE,
    character_id uuid NOT NULL,
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    before_state jsonb NOT NULL,
    after_state jsonb NOT NULL,
    CHECK (jsonb_typeof(before_state)='object' AND jsonb_typeof(after_state)='object')
);
ALTER TABLE public.shron_owner_reset211a ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.shron_owner_reset211a FROM PUBLIC;
DO $private$ DECLARE r text; BEGIN
    FOREACH r IN ARRAY ARRAY['anon','authenticated','service_role'] LOOP
        IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname=r) THEN
            EXECUTE format('REVOKE ALL ON TABLE public.shron_owner_reset211a FROM %I',r);
        END IF;
    END LOOP;
END $private$;
COMMIT;
