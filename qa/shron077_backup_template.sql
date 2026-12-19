-- SHR-DEV-077: audited template; DO NOT run before all pre-deploy checks.
-- Set the single backup prefix below (UTC timestamp and unique suffix).
-- Execute AS ONE SQL request. Never export copied rows or use this as live restore.
BEGIN ISOLATION LEVEL REPEATABLE READ;
SET LOCAL statement_timeout = '45s';
SET LOCAL lock_timeout = '3s';
SET LOCAL search_path = pg_catalog, pg_temp;
CREATE TEMP TABLE backup077_proof (
  table_name text PRIMARY KEY, row_count bigint NOT NULL,
  restored_exactly boolean NOT NULL, private_to_client_roles boolean NOT NULL
) ON COMMIT DROP;

DO $backup$
DECLARE
  p text := 'REPLACE_ME';
  s constant text := 'shron_recovery_064';
  t text;
  dst text;
  tmp text;
  n bigint;
  source_diff boolean;
  restore_diff boolean;
  closed boolean;
BEGIN
  IF p !~ '^b077_[0-9]{8}_[0-9]{6}_[a-f0-9]{6}$' THEN
    RAISE EXCEPTION 'Set unique UTC backup prefix before running';
  END IF;
  IF (SELECT array_agg(version_num ORDER BY version_num) FROM public.alembic_version)
         IS DISTINCT FROM ARRAY['0003_last_hearth']::varchar[]
     OR NOT EXISTS (SELECT 1 FROM pg_namespace WHERE nspname = s)
     OR has_schema_privilege('anon', s, 'USAGE')
     OR has_schema_privilege('authenticated', s, 'USAGE') THEN
    RAISE EXCEPTION 'Unexpected schema revision or recovery schema access';
  END IF;

  FOREACH t IN ARRAY ARRAY['alembic_version','users','huts','hut_rooms','characters','items']
  LOOP
    dst := p || '_' || t;
    tmp := 'restore077_' || t;
    -- No IF NOT EXISTS: a collision aborts instead of reusing a stale copy.
    EXECUTE format('CREATE TABLE %I.%I AS TABLE public.%I', s,dst,t);
    EXECUTE format('ALTER TABLE %I.%I ENABLE ROW LEVEL SECURITY',s,dst);
    EXECUTE format('REVOKE ALL ON TABLE %I.%I FROM PUBLIC, anon, authenticated, service_role',s,dst);
    -- No defaults, sequences, FK references to live tables, or writes outside pg_temp.
    EXECUTE format('CREATE TEMP TABLE %I (LIKE public.%I) ON COMMIT DROP',tmp,t);
    EXECUTE format('INSERT INTO pg_temp.%I SELECT * FROM %I.%I',tmp,s,dst);
    EXECUTE format('SELECT count(*) FROM pg_temp.%I',tmp) INTO n;
    EXECUTE format(
       'SELECT EXISTS ((SELECT to_jsonb(x) FROM public.%1$I x EXCEPT ALL SELECT to_jsonb(y) FROM %2$I.%3$I y) UNION ALL (SELECT to_jsonb(y) FROM %2$I.%3$I y EXCEPT ALL SELECT to_jsonb(x) FROM public.%1$I x))',t,s,dst)
       INTO source_diff;
    EXECUTE format(
       'SELECT EXISTS ((SELECT to_jsonb(x) FROM %1$I.%2$I x EXCEPT ALL SELECT to_jsonb(y) FROM pg_temp.%3$I y) UNION ALL (SELECT to_jsonb(y) FROM pg_temp.%3$I y EXCEPT ALL SELECT to_jsonb(x) FROM %1$I.%2$I x))',s,dst,tmp)
       INTO restore_diff;
    SELECT c.relrowsecurity
        AND NOT has_table_privilege('anon',c.oid,'SELECT')
        AND NOT has_table_privilege('authenticated',c.oid,'SELECT')
      INTO closed FROM pg_class c JOIN pg_namespace ns ON ns.oid=c.relnamespace
      WHERE ns.nspname=s AND c.relname=dst;
    IF source_diff OR restore_diff OR closed IS DISTINCT FROM true THEN
      RAISE EXCEPTION 'Backup failed verification on %',t;
    END IF;
    INSERT INTO pg_temp.backup077_proof VALUES (t,n,true,closed);
  END LOOP;

  -- Logical linkage checks are solely between restored temp copies.
  IF EXISTS (SELECT 1 FROM pg_temp.restore077_characters c LEFT JOIN pg_temp.restore077_users u ON u.id=c.user_id WHERE u.id IS NULL)
     OR EXISTS (SELECT 1 FROM pg_temp.restore077_characters c LEFT JOIN pg_temp.restore077_huts h ON h.id=c.hut_id WHERE h.id IS NULL)
     OR EXISTS (SELECT 1 FROM pg_temp.restore077_hut_rooms x LEFT JOIN pg_temp.restore077_huts h ON h.id=x.hut_id WHERE h.id IS NULL)
     OR EXISTS (SELECT 1 FROM pg_temp.restore077_items i LEFT JOIN pg_temp.restore077_huts h ON h.id=i.hut_id WHERE h.id IS NULL)
     OR EXISTS (SELECT 1 FROM pg_temp.restore077_items i LEFT JOIN pg_temp.restore077_characters c ON c.id=i.owner_char_id WHERE i.owner_char_id IS NOT NULL AND c.id IS NULL) THEN
    RAISE EXCEPTION 'Restore failed relationship checks';
  END IF;
  RAISE NOTICE 'verified closed backup % at this transaction snapshot; temp restoration passed 6/6', p;
END $backup$;
SELECT table_name,row_count,restored_exactly,private_to_client_roles
FROM pg_temp.backup077_proof ORDER BY table_name;
COMMIT;
