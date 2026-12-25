-- Additive private generations 2+. Never rewrites original 211A archive.
BEGIN;
SET LOCAL lock_timeout='3s';
SET LOCAL statement_timeout='30s';
CREATE TABLE IF NOT EXISTS public.shron_owner_reset211b (
    id uuid PRIMARY KEY,
    user_id uuid NOT NULL,
    character_id uuid NOT NULL,
    ordinal bigint NOT NULL CHECK(ordinal>=2),
    prior_generation uuid NOT NULL UNIQUE,
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    before_state jsonb NOT NULL,
    after_state jsonb NOT NULL,
    UNIQUE(user_id,ordinal),
    CHECK(id<>prior_generation AND jsonb_typeof(before_state)='object' AND jsonb_typeof(after_state)='object')
);
CREATE OR REPLACE FUNCTION public.shron_owner_reset211b_append() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog,public AS $body$
DECLARE prior uuid;
BEGIN
    IF TG_OP <> 'INSERT' THEN RAISE EXCEPTION 'Owner reset generations are append-only'; END IF;
    IF NEW.ordinal=2 THEN
        SELECT id INTO prior FROM public.shron_owner_reset211a
        WHERE user_id=NEW.user_id AND character_id=NEW.character_id FOR SHARE;
    ELSE
        SELECT id INTO prior FROM public.shron_owner_reset211b
        WHERE user_id=NEW.user_id AND character_id=NEW.character_id AND ordinal=NEW.ordinal-1 FOR SHARE;
    END IF;
    IF prior IS NULL OR prior<>NEW.prior_generation OR EXISTS(SELECT 1 FROM public.shron_owner_reset211a WHERE id=NEW.id) THEN
        RAISE EXCEPTION 'Invalid owner reset generation chain';
    END IF;
    RETURN NEW;
END $body$;
DROP TRIGGER IF EXISTS shron_owner_reset211b_append ON public.shron_owner_reset211b;
CREATE TRIGGER shron_owner_reset211b_append BEFORE INSERT OR UPDATE OR DELETE
ON public.shron_owner_reset211b FOR EACH ROW EXECUTE FUNCTION public.shron_owner_reset211b_append();
ALTER TABLE public.shron_owner_reset211b ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.shron_owner_reset211b FROM PUBLIC;
REVOKE ALL ON FUNCTION public.shron_owner_reset211b_append() FROM PUBLIC;
DO $private$ DECLARE r text; BEGIN
    FOREACH r IN ARRAY ARRAY['anon','authenticated','service_role'] LOOP
        IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname=r) THEN
            EXECUTE format('REVOKE ALL ON public.shron_owner_reset211b FROM %I',r);
            EXECUTE format('REVOKE ALL ON FUNCTION public.shron_owner_reset211b_append() FROM %I',r);
        END IF;
    END LOOP;
END $private$;
COMMIT;
