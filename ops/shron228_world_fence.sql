-- 228 physical-world control plane. Requires a NEW, isolated database and
-- a separate non-login-owner / operator, never the existing runtime DB.
-- This file adds only a private schema. No reset, copy, activation, drop, or
-- production operation is performed. Operator must use a reviewed procedure.
-- Explicit operator binding. Refuse even a partially initialized game world.
-- Set these transaction-local variables ONLY after reviewed account-only
-- import into a fresh 0005 database. The test runner supplies ephemeral values.
DO $$
DECLARE
  writer name := current_setting('shron.prepare228_writer',true);
  expected_relations text[] := ARRAY['alembic_version','characters','hut_rooms','huts','items','shron_chronicle_entry158','shron_chronicle_epoch158','shron_chronicle_state158','shron_coop156','shron_coop_actor156','shron_coop_battle157','shron_coop_battle_actor157','shron_fate201_grant','shron_fate201_operation','shron_fate201_run','shron_item_custody090','shron_memory196','shron_memory_operation196','shron_owner_reset211a','shron_owner_reset211b','shron_remains155','users'];
  actual_relations text[];
  rel text;
  nonempty boolean;
BEGIN
  IF current_setting('shron.prepare228_expected_database',true) IS DISTINCT FROM current_database()
     OR writer IS NULL OR writer::text IN ('postgres','anon','authenticated','service_role')
     OR writer=current_user
     OR NOT EXISTS(SELECT 1 FROM pg_roles WHERE rolname=writer
             AND rolcanlogin AND NOT (rolsuper OR rolcreaterole OR rolcreatedb OR rolbypassrls))
     OR EXISTS(SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
               WHERE n.nspname='public' AND c.relkind IN ('r','p','S') AND pg_has_role(writer,c.relowner,'MEMBER'))
     OR pg_has_role(writer,(SELECT datdba FROM pg_database WHERE datname=current_database()),'MEMBER')
     OR EXISTS(SELECT 1 FROM pg_auth_members m JOIN pg_roles r ON r.oid=m.member WHERE r.rolname=writer)

  THEN RAISE EXCEPTION 'new world preparation requires explicit isolated database and dedicated role'; END IF;
  IF EXISTS(SELECT 1 FROM pg_namespace WHERE nspname LIKE 'shron_recovery_%' OR nspname LIKE 'snapshot_%') THEN
    RAISE EXCEPTION 'historical archive schema in new world: do not import old generations into active DB';
  END IF;
  SELECT array_agg(tablename::text ORDER BY tablename::text COLLATE "C") INTO actual_relations
      FROM pg_tables WHERE schemaname='public';
  IF actual_relations IS DISTINCT FROM expected_relations THEN
    RAISE EXCEPTION 'unexpected schema or unclassified tables, stop migration';
  END IF;
  IF EXISTS(SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
             WHERE n.nspname='public' AND c.relkind IN ('v','m','f'))
     OR EXISTS(SELECT 1 FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace
               WHERE n.nspname='public' AND p.prosecdef)
     OR EXISTS(SELECT 1 FROM pg_policy p JOIN pg_class c ON c.oid=p.polrelid
                JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public')
  THEN RAISE EXCEPTION 'unexpected view, public privileged function or preexisting policy, stop migration'; END IF;
  IF (SELECT array_agg(version_num::text) FROM public.alembic_version) IS DISTINCT FROM ARRAY['0005_fate201'] THEN
    RAISE EXCEPTION 'requires compatible 0005 schema';
  END IF;
  FOREACH rel IN ARRAY actual_relations LOOP
    IF rel NOT IN ('users','alembic_version','shron_chronicle_epoch158') THEN
      EXECUTE format('SELECT EXISTS(SELECT 1 FROM public.%I)',rel) INTO nonempty;
      IF nonempty THEN RAISE EXCEPTION 'new world already contains game progress'; END IF;
    END IF;
  END LOOP;
END;
$$;
CREATE SCHEMA shron_campaign228;
REVOKE ALL ON SCHEMA shron_campaign228 FROM PUBLIC;
CREATE TABLE shron_campaign228.world (
  singleton boolean PRIMARY KEY DEFAULT true CHECK (singleton),
  campaign_id uuid NOT NULL CHECK (campaign_id <> '00000000-0000-0000-0000-000000000000'),
  epoch int NOT NULL CHECK (epoch > 0),
  starts_at bigint NOT NULL CHECK (starts_at > 0),
  state text NOT NULL CHECK (state IN ('prepared','active','archived')),
  writer_role name NOT NULL,
  database_name name NOT NULL,
  activated_at timestamptz,
  CHECK ((state='prepared' AND activated_at IS NULL) OR
         (state IN ('active','archived') AND activated_at IS NOT NULL))
);
REVOKE ALL ON shron_campaign228.world FROM PUBLIC;
ALTER TABLE shron_campaign228.world ENABLE ROW LEVEL SECURITY;

CREATE FUNCTION shron_campaign228.guard_marker()
RETURNS trigger LANGUAGE plpgsql SET search_path = pg_catalog,shron_campaign228
AS $$
BEGIN
  IF TG_OP='DELETE' OR TG_OP='TRUNCATE' THEN
    RAISE EXCEPTION 'campaign marker cannot be removed' USING ERRCODE='42501';
  END IF;
  IF TG_OP='INSERT' AND (NEW.state<>'prepared' OR NEW.database_name::text<>current_database()) THEN
    RAISE EXCEPTION 'marker must begin in prepared world' USING ERRCODE='42501';
  END IF;
  IF TG_OP='UPDATE' AND (
      NEW.singleton IS DISTINCT FROM OLD.singleton
      OR NEW.campaign_id IS DISTINCT FROM OLD.campaign_id
      OR NEW.epoch IS DISTINCT FROM OLD.epoch
      OR NEW.starts_at IS DISTINCT FROM OLD.starts_at
      OR NEW.writer_role IS DISTINCT FROM OLD.writer_role
      OR NEW.database_name IS DISTINCT FROM OLD.database_name
      OR NOT ((OLD.state='prepared' AND NEW.state='active' AND NEW.activated_at IS NOT NULL)
           OR (OLD.state='active' AND NEW.state='archived' AND NEW.activated_at IS NOT DISTINCT FROM OLD.activated_at))
  ) THEN
    RAISE EXCEPTION 'invalid campaign marker transition' USING ERRCODE='42501';
  END IF;
  PERFORM pg_advisory_xact_lock(228202612);
  RETURN NEW;
END;
$$;
REVOKE ALL ON FUNCTION shron_campaign228.guard_marker() FROM PUBLIC;
CREATE TRIGGER campaign228_marker_transition
BEFORE INSERT OR UPDATE OR DELETE ON shron_campaign228.world
FOR EACH ROW EXECUTE FUNCTION shron_campaign228.guard_marker();
CREATE TRIGGER campaign228_marker_no_truncate
BEFORE TRUNCATE ON shron_campaign228.world
FOR EACH STATEMENT EXECUTE FUNCTION shron_campaign228.guard_marker();

CREATE FUNCTION shron_campaign228.guard_write()
RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER
SET search_path = pg_catalog,shron_campaign228
AS $$
DECLARE
  bound shron_campaign228.world%ROWTYPE;
BEGIN
  PERFORM pg_advisory_xact_lock_shared(228202612);
  SELECT * INTO bound FROM shron_campaign228.world WHERE singleton;
  IF NOT FOUND OR bound.state <> 'active'
     OR session_user::text <> bound.writer_role::text
     OR current_database() <> bound.database_name::text
     OR current_setting('shron.campaign228',true) IS DISTINCT FROM
        (bound.campaign_id::text || ':' || bound.epoch::text) THEN
    RAISE EXCEPTION 'campaign write fence closed' USING ERRCODE='42501';
  END IF;
  RETURN NULL; -- statement trigger
END;
$$;
REVOKE ALL ON FUNCTION shron_campaign228.guard_write() FROM PUBLIC;
-- Installed after account-only migration and before activation. Any additional
-- table after a later migration must receive the same trigger; readiness
-- validates all public ordinary/partitioned tables in the active runtime.
DO $$
DECLARE rel record;
BEGIN
  FOR rel IN SELECT c.relname FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
             WHERE n.nspname='public' AND c.relkind IN ('r','p')
  LOOP
    EXECUTE format('CREATE TRIGGER campaign228_fence BEFORE INSERT OR UPDATE OR DELETE OR TRUNCATE ON public.%I FOR EACH STATEMENT EXECUTE FUNCTION shron_campaign228.guard_write()',rel.relname);
    EXECUTE format('ALTER TABLE public.%I ENABLE ALWAYS TRIGGER campaign228_fence',rel.relname);
  END LOOP;
END;
$$;

-- Only the explicitly named backend runtime role can read/write game rows.
-- Existing owner-reset archives stay empty and non-writable in the new world.
DO $$
DECLARE rel record; api_role name; writer name:=current_setting('shron.prepare228_writer',true);
BEGIN
  EXECUTE format('REVOKE CONNECT ON DATABASE %I FROM PUBLIC',current_database());
  EXECUTE format('GRANT CONNECT ON DATABASE %I TO %I',current_database(),writer);
  REVOKE CREATE ON SCHEMA public FROM PUBLIC;
  EXECUTE format('REVOKE CREATE ON SCHEMA public FROM %I',writer);
  EXECUTE format('GRANT USAGE ON SCHEMA public, shron_campaign228 TO %I',writer);
  EXECUTE format('GRANT SELECT ON shron_campaign228.world TO %I',writer);
  EXECUTE format('CREATE POLICY campaign228_marker_select ON shron_campaign228.world FOR SELECT TO %I USING (true)',writer);
  -- Hosted Supabase default privileges can make newly migrated public tables
  -- reachable by PostgREST roles (service_role may bypass RLS). A dedicated
  -- game project is backend-only: remove these grants explicitly.
  REVOKE ALL PRIVILEGES ON ALL TABLES IN SCHEMA public FROM PUBLIC;
  REVOKE ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public FROM PUBLIC;
  FOREACH api_role IN ARRAY ARRAY['anon','authenticated','service_role','authenticator']::name[]
  LOOP
    IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname=api_role) THEN
      EXECUTE format('REVOKE ALL PRIVILEGES ON ALL TABLES IN SCHEMA public FROM %I',api_role);
      EXECUTE format('REVOKE ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public FROM %I',api_role);
      EXECUTE format('REVOKE CREATE ON SCHEMA public FROM %I',api_role);
      EXECUTE format('REVOKE ALL PRIVILEGES ON SCHEMA shron_campaign228 FROM %I',api_role);
      EXECUTE format('REVOKE ALL PRIVILEGES ON shron_campaign228.world FROM %I',api_role);
      EXECUTE format('REVOKE ALL PRIVILEGES ON FUNCTION shron_campaign228.guard_marker(), shron_campaign228.guard_write() FROM %I',api_role);
    END IF;
  END LOOP;

  FOR rel IN SELECT c.relname,c.relrowsecurity FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
             WHERE n.nspname='public' AND c.relkind IN ('r','p')
  LOOP
    EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY',rel.relname);
    EXECUTE format('GRANT SELECT ON public.%I TO %I',rel.relname,writer);
    IF rel.relname NOT IN ('alembic_version','shron_owner_reset211a','shron_owner_reset211b','shron_chronicle_epoch158') THEN
      EXECUTE format('GRANT INSERT,UPDATE,DELETE ON public.%I TO %I',rel.relname,writer);
    END IF;
    IF rel.relname NOT IN ('shron_owner_reset211a','shron_owner_reset211b') THEN
      EXECUTE format('CREATE POLICY campaign228_runtime ON public.%I TO %I USING (true) WITH CHECK (true)',rel.relname,writer);
    END IF;
  END LOOP;
  EXECUTE format('GRANT USAGE,SELECT ON ALL SEQUENCES IN SCHEMA public TO %I',writer);
  INSERT INTO shron_campaign228.world(campaign_id,epoch,starts_at,state,writer_role,database_name)
    VALUES(current_setting('shron.prepare228_id')::uuid,current_setting('shron.prepare228_epoch')::int,
           current_setting('shron.prepare228_started_at')::bigint,'prepared',writer,current_database());
END;
$$;
