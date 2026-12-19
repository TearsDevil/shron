-- Equivalent to Alembic 0004 downgrade: keep all bestiary JSONB data.
-- Do not run until all application writers are stopped and verified.
BEGIN;
SET LOCAL statement_timeout = '15s';
SET LOCAL lock_timeout = '3s';
LOCK TABLE public.alembic_version, public.characters IN ACCESS EXCLUSIVE MODE;
DO $release$
BEGIN
    IF (SELECT count(*) FROM public.alembic_version) <> 1
        OR (SELECT version_num FROM public.alembic_version LIMIT 1) IS DISTINCT FROM '0004_bestiary084' THEN
        RAISE EXCEPTION '086 down requires exactly one 0004_bestiary084 marker';
    END IF;
    IF NOT EXISTS (
        SELECT 1 FROM pg_attribute WHERE attrelid = 'public.characters'::regclass
          AND attname = 'bestiary084' AND NOT attisdropped AND atttypid = 'jsonb'::regtype
          AND NOT attnotnull AND NOT atthasdef AND attgenerated = '' AND attidentity = ''
    ) THEN
        RAISE EXCEPTION '086 down found unexpected bestiary column';
    END IF;
    UPDATE public.alembic_version SET version_num = '0003_last_hearth'
    WHERE version_num = '0004_bestiary084';
    IF NOT FOUND THEN
        RAISE EXCEPTION '086 down did not update revision';
    END IF;
END
$release$;
COMMIT;
