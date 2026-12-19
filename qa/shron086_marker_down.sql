-- Exact operational equivalent for 0004_bestiary084 -> 0003_last_hearth only:
-- migration downgrade() is a no-op, leaving the bestiary JSONB column in place.
-- STOP AND VERIFY ALL APPLICATION WRITERS FIRST; this transaction cannot enforce
-- quiescence past COMMIT. Never substitute this for an arbitrary Alembic downgrade.
-- Execute as ONE transaction, and only in a DB independently verified as intended.
BEGIN;
SET LOCAL statement_timeout = '12s';
SET LOCAL lock_timeout = '2s';
SET LOCAL search_path = pg_catalog, public;
LOCK TABLE public.alembic_version IN ACCESS EXCLUSIVE MODE;
LOCK TABLE public.characters IN SHARE MODE;
DO $gate$
DECLARE
  altered integer;
BEGIN
  IF (SELECT count(*) FROM public.alembic_version) <> 1
     OR NOT EXISTS (SELECT 1 FROM public.alembic_version WHERE version_num='0004_bestiary084')
     OR NOT EXISTS (
          SELECT 1 FROM pg_attribute
          WHERE attrelid='public.characters'::regclass
            AND attname='bestiary084' AND NOT attisdropped AND NOT attnotnull
            AND atttypid='pg_catalog.jsonb'::regtype
     ) THEN
    RAISE EXCEPTION 'Unexpected revision or bestiary shape; no changes made';
  END IF;
  UPDATE public.alembic_version SET version_num='0003_last_hearth'
    WHERE version_num='0004_bestiary084';
  GET DIAGNOSTICS altered = ROW_COUNT;
  IF altered <> 1 THEN RAISE EXCEPTION 'Expected exactly one revision marker change'; END IF;
END $gate$;
COMMIT;
SELECT version_num FROM public.alembic_version;
