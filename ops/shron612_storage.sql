-- SHR-659/662: exact Item membership. This file is also local Alembic
-- migration DDL. Bound production requires an explicitly approved operator
-- transaction with matching immutable marker digest; never runtime DDL.
DO $$
DECLARE bound record; old_names text[]; actual_digest text; tbl text; n bigint; d text; owner_role name;
BEGIN
  IF to_regclass('shron_campaign228.world') IS NULL THEN
    -- Explicit bound operator invocation must never silently fall through
    -- to the unbound local Alembic path on the wrong database.
    IF coalesce(current_setting('shron.storage659_authorized',true),'')<>'' OR
       coalesce(current_setting('shron.storage659_marker_digest',true),'')<>'' THEN
      RAISE EXCEPTION 'Bound storage migration target has no campaign marker';
    END IF;
    RETURN;
  END IF;
  IF current_setting('shron.storage659_authorized',true) IS DISTINCT FROM 'storage659-release' THEN
    RAISE EXCEPTION 'Explicit operator approval for bound storage migration is required';
  END IF;
  PERFORM pg_advisory_xact_lock(228202612);
  SELECT * INTO STRICT bound FROM shron_campaign228.world WHERE singleton;
  SELECT encode(sha256(convert_to(coalesce(string_agg(to_jsonb(x)::text,E'\n' ORDER BY to_jsonb(x)::text),''),'UTF8')),'hex')
    INTO actual_digest FROM shron_campaign228.world x;
  IF bound.state<>'active' OR bound.database_name::text<>current_database()
     OR current_setting('shron.storage659_marker_digest',true) IS DISTINCT FROM actual_digest
     OR current_user::text=bound.writer_role::text OR session_user::text=bound.writer_role::text
     OR NOT has_schema_privilege(current_user,'public','CREATE')
     OR NOT EXISTS(SELECT 1 FROM pg_roles r WHERE r.rolname=bound.writer_role::text AND r.rolcanlogin
         AND NOT (r.rolsuper OR r.rolbypassrls OR r.rolcreaterole OR r.rolcreatedb)
         AND NOT EXISTS(SELECT 1 FROM pg_auth_members m WHERE m.member=r.oid))
     OR NOT has_table_privilege(bound.writer_role,'public.alembic_version','SELECT')
     OR has_table_privilege(bound.writer_role,'public.alembic_version','INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER')
     OR has_schema_privilege(bound.writer_role,'public','CREATE')
     OR (SELECT array_agg(version_num::text) FROM public.alembic_version) IS DISTINCT FROM ARRAY['0005_fate201']::text[]
     OR NOT EXISTS(SELECT 1 FROM pg_class WHERE oid='public.alembic_version'::regclass AND pg_has_role(current_user,relowner,'USAGE'))
     OR NOT EXISTS(SELECT 1 FROM pg_proc WHERE oid='shron_campaign228.guard_write()'::regprocedure AND prosecdef)
  THEN RAISE EXCEPTION 'Bound storage migration marker/revision/role mismatch'; END IF;
  SELECT array_agg(c.relname::text ORDER BY c.relname) INTO old_names FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
       WHERE n.nspname='public' AND c.relkind IN ('r','p');
  IF old_names IS DISTINCT FROM ARRAY['alembic_version','characters','hut_rooms','huts','items','shron_chronicle_entry158','shron_chronicle_epoch158','shron_chronicle_state158','shron_coop156','shron_coop_actor156','shron_coop_battle157','shron_coop_battle_actor157','shron_fate201_grant','shron_fate201_operation','shron_fate201_run','shron_item_custody090','shron_memory196','shron_memory_operation196','shron_owner_reset211a','shron_owner_reset211b','shron_remains155','users']::text[]
     OR EXISTS(SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public' AND c.relkind IN ('r','p')
          AND (NOT c.relrowsecurity OR NOT EXISTS(SELECT 1 FROM pg_trigger t WHERE t.tgrelid=c.oid AND NOT t.tgisinternal
              AND t.tgname='campaign228_fence' AND t.tgenabled='A' AND t.tgtype=62
              AND t.tgfoid='shron_campaign228.guard_write()'::regprocedure)))
  THEN RAISE EXCEPTION 'Bound storage migration inventory/fence mismatch'; END IF;
  -- Row hashes only. Do not export old rows; compare inside the same locked transaction.
  CREATE TEMP TABLE storage659_preserve(name text PRIMARY KEY,n bigint,digest text) ON COMMIT DROP;
  FOREACH tbl IN ARRAY old_names LOOP
    IF tbl='alembic_version' THEN CONTINUE; END IF;
    EXECUTE format($q$SELECT count(*),encode(sha256(convert_to(coalesce(string_agg(to_jsonb(x)::text,E'\n' ORDER BY to_jsonb(x)::text),''),'UTF8')),'hex') FROM public.%I x$q$,tbl) INTO n,d;
    INSERT INTO pg_temp.storage659_preserve VALUES(tbl,n,d);
  END LOOP;
  INSERT INTO pg_temp.storage659_preserve VALUES('campaign_marker',1,actual_digest);
END $$;
CREATE TABLE public.shron_storage612_chest (
    hut_id uuid NOT NULL REFERENCES public.huts(id) ON DELETE RESTRICT,
    slot integer NOT NULL CHECK(slot BETWEEN 1 AND 10),
    owner_char_id uuid NOT NULL UNIQUE REFERENCES public.characters(id) ON DELETE RESTRICT,
    PRIMARY KEY(hut_id,slot)
);
CREATE TABLE public.shron_storage612_item (
    item_id uuid PRIMARY KEY REFERENCES public.items(id) ON DELETE RESTRICT,
    hut_id uuid NOT NULL,
    slot integer NOT NULL,
    display_position integer CHECK(display_position BETWEEN 1 AND 5),
    FOREIGN KEY(hut_id,slot) REFERENCES public.shron_storage612_chest(hut_id,slot) ON DELETE RESTRICT,
    UNIQUE(hut_id,slot,display_position)
);
CREATE TABLE public.shron_storage612_receipt (
    owner_char_id uuid NOT NULL,
    request_id uuid NOT NULL,
    payload jsonb NOT NULL CHECK(jsonb_typeof(payload)='object'),
    PRIMARY KEY(owner_char_id,request_id)
);

CREATE FUNCTION public.shron612_validate_chest() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog, public AS $$
BEGIN
    IF TG_OP='UPDATE' THEN RAISE EXCEPTION 'Chest identity cannot change' USING ERRCODE='23514'; END IF;
    IF NOT EXISTS(SELECT 1 FROM public.characters WHERE id=NEW.owner_char_id AND hut_id=NEW.hut_id) THEN
        RAISE EXCEPTION 'Chest owner is not a resident' USING ERRCODE='23514';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER shron612_chest_validate BEFORE INSERT OR UPDATE ON public.shron_storage612_chest
FOR EACH ROW EXECUTE FUNCTION public.shron612_validate_chest();

CREATE FUNCTION public.shron612_validate_item() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog, public AS $$
DECLARE own uuid; actual public.items%ROWTYPE;
BEGIN
    IF TG_OP='UPDATE' AND (OLD.item_id,OLD.hut_id,OLD.slot) IS DISTINCT FROM (NEW.item_id,NEW.hut_id,NEW.slot) THEN
        RAISE EXCEPTION 'Chest membership is immutable' USING ERRCODE='23514';
    END IF;
    SELECT owner_char_id INTO own FROM public.shron_storage612_chest
        WHERE hut_id=NEW.hut_id AND slot=NEW.slot FOR NO KEY UPDATE;
    SELECT * INTO actual FROM public.items WHERE id=NEW.item_id FOR UPDATE;
    IF NOT FOUND OR own IS NULL OR actual.owner_char_id IS DISTINCT FROM own
       OR actual.hut_id IS DISTINCT FROM NEW.hut_id OR actual.quantity<=0 OR actual.equipped_slot IS NOT NULL
       OR actual.category::text IN ('QUEST','RIDDLE')
       OR actual.template_code IN ('rune_key','starosta_key','ancient_heartwood','wire')
       OR COALESCE(actual.genetics->>'unique','false') NOT IN ('false','0','null','')
       OR COALESCE(actual.genetics->>'storyReward','false') NOT IN ('false','0','null','')
       OR COALESCE(actual.genetics->>'protected','false') NOT IN ('false','0','null','')
       OR COALESCE(actual.genetics->>'concealed','false') NOT IN ('false','0','null','')
       OR COALESCE(actual.genetics->'equipment160Meta'->>'protected','false') NOT IN ('false','0','null','')
       OR EXISTS(SELECT 1 FROM public.shron_item_custody090 WHERE item_id=NEW.item_id AND state IN ('held','left','lost')) THEN
        RAISE EXCEPTION 'Item UUID unavailable or owner mismatch' USING ERRCODE='23514';
    END IF;
    IF TG_OP='INSERT' AND (SELECT count(*) FROM public.shron_storage612_item WHERE hut_id=NEW.hut_id AND slot=NEW.slot)>=30 THEN
        RAISE EXCEPTION 'Chest is full' USING ERRCODE='23514';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER shron612_membership_validate BEFORE INSERT OR UPDATE ON public.shron_storage612_item
FOR EACH ROW EXECUTE FUNCTION public.shron612_validate_item();

-- Native character reassignment must not strand a reserved chest in another
-- hut. Explicitly release the empty chest first; deceased/inactive ownership
-- remains locked pending a separately approved disposition policy.
CREATE FUNCTION public.shron612_guard_resident() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog, public AS $$
BEGIN
    IF OLD.hut_id IS DISTINCT FROM NEW.hut_id AND EXISTS(
        SELECT 1 FROM public.shron_storage612_chest WHERE owner_char_id=OLD.id) THEN
        RAISE EXCEPTION 'Release personal storage before changing huts' USING ERRCODE='23514';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER shron612_resident_guard BEFORE UPDATE OF hut_id ON public.characters
FOR EACH ROW EXECUTE FUNCTION public.shron612_guard_resident();

CREATE FUNCTION public.shron612_guard_item() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog, public AS $$
BEGIN
    IF EXISTS(SELECT 1 FROM public.shron_storage612_item WHERE item_id=OLD.id) THEN
        RAISE EXCEPTION 'Item UUID is in personal storage' USING ERRCODE='23514';
    END IF;
    IF TG_OP='DELETE' THEN RETURN OLD; END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER shron612_item_write_guard BEFORE UPDATE OR DELETE ON public.items
FOR EACH ROW EXECUTE FUNCTION public.shron612_guard_item();

CREATE FUNCTION public.shron612_guard_custody() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog, public AS $$
BEGIN
    PERFORM id FROM public.items WHERE id=NEW.item_id FOR UPDATE;
    IF NEW.state IN ('held','left','lost') AND EXISTS(SELECT 1 FROM public.shron_storage612_item WHERE item_id=NEW.item_id) THEN
        RAISE EXCEPTION 'Personal storage cannot be confiscated' USING ERRCODE='23514';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER shron612_custody_guard BEFORE INSERT OR UPDATE ON public.shron_item_custody090
FOR EACH ROW EXECUTE FUNCTION public.shron612_guard_custody();

CREATE FUNCTION public.shron612_guard_receipt() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog, public AS $$
BEGIN
    RAISE EXCEPTION 'Storage receipt is immutable' USING ERRCODE='23514';
END $$;
CREATE TRIGGER shron612_receipt_guard BEFORE UPDATE OR DELETE ON public.shron_storage612_receipt
FOR EACH ROW EXECUTE FUNCTION public.shron612_guard_receipt();


-- Independent row guards remain active even OFF. Operator must not disable
-- these or the pre-existing campaign write fence.
ALTER TABLE public.shron_storage612_chest ENABLE ALWAYS TRIGGER shron612_chest_validate;
ALTER TABLE public.shron_storage612_item ENABLE ALWAYS TRIGGER shron612_membership_validate;
ALTER TABLE public.shron_storage612_receipt ENABLE ALWAYS TRIGGER shron612_receipt_guard;
ALTER TABLE public.items ENABLE ALWAYS TRIGGER shron612_item_write_guard;
ALTER TABLE public.characters ENABLE ALWAYS TRIGGER shron612_resident_guard;
ALTER TABLE public.shron_item_custody090 ENABLE ALWAYS TRIGGER shron612_custody_guard;

DO $$
DECLARE tbl text; f text; gr record; writer name; bound boolean;
BEGIN
  bound:=to_regclass('shron_campaign228.world') IS NOT NULL;
  IF bound THEN
    SELECT writer_role INTO STRICT writer FROM shron_campaign228.world WHERE singleton;
  END IF;
  FOREACH tbl IN ARRAY ARRAY['shron_storage612_chest','shron_storage612_item','shron_storage612_receipt'] LOOP
    EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY',tbl);
    EXECUTE format('REVOKE ALL ON TABLE public.%I FROM PUBLIC',tbl);
    -- Supabase default ACLs may grant more than the four common API roles.
    -- Revoke only new relations, preserving every existing relation grant.
    FOR gr IN SELECT DISTINCT r.rolname FROM pg_class c CROSS JOIN LATERAL
       aclexplode(coalesce(c.relacl,acldefault('r',c.relowner))) a JOIN pg_roles r ON r.oid=a.grantee
       WHERE c.oid=to_regclass('public.'||tbl) AND a.grantee<>c.relowner
    LOOP
      EXECUTE format('REVOKE ALL ON TABLE public.%I FROM %I CASCADE',tbl,gr.rolname);
    END LOOP;
    IF bound THEN
      EXECUTE format('CREATE TRIGGER campaign228_fence BEFORE INSERT OR UPDATE OR DELETE OR TRUNCATE ON public.%I FOR EACH STATEMENT EXECUTE FUNCTION shron_campaign228.guard_write()',tbl);
      EXECUTE format('ALTER TABLE public.%I ENABLE ALWAYS TRIGGER campaign228_fence',tbl);
      IF tbl='shron_storage612_receipt' THEN
        EXECUTE format('GRANT SELECT,INSERT ON public.%I TO %I',tbl,writer);
      ELSE
        EXECUTE format('GRANT SELECT,INSERT,UPDATE,DELETE ON public.%I TO %I',tbl,writer);
      END IF;
      EXECUTE format('CREATE POLICY campaign228_runtime ON public.%I TO %I USING (true) WITH CHECK (true)',tbl,writer);
    END IF;
  END LOOP;
  FOREACH f IN ARRAY ARRAY['validate_chest','validate_item','guard_item','guard_resident','guard_custody','guard_receipt'] LOOP
    EXECUTE format('REVOKE ALL ON FUNCTION public.%I() FROM PUBLIC','shron612_'||f);
    FOR gr IN SELECT DISTINCT r.rolname FROM pg_proc p CROSS JOIN LATERAL
      aclexplode(coalesce(p.proacl,acldefault('f',p.proowner))) a JOIN pg_roles r ON r.oid=a.grantee
      WHERE p.oid=to_regprocedure('public.shron612_'||f||'()') AND a.grantee<>p.proowner
    LOOP
      EXECUTE format('REVOKE ALL ON FUNCTION public.%I() FROM %I CASCADE','shron612_'||f,gr.rolname);
    END LOOP;
  END LOOP;
END $$;

-- Explicit bound operator only. Local Alembic writes its own revision.
-- The sole fence suspension is metadata-only and transaction-local under
-- the exclusive campaign lock; re-enable ALWAYS before releasing it.
DO $$
DECLARE row record; n bigint; d text; changed integer; writer name;
BEGIN
 IF to_regclass('shron_campaign228.world') IS NULL THEN RETURN; END IF;
 IF to_regclass('pg_temp.storage659_preserve') IS NULL THEN RAISE EXCEPTION 'Missing exclusive migration preflight'; END IF;
 SELECT writer_role INTO STRICT writer FROM shron_campaign228.world WHERE singleton;
 FOR row IN SELECT * FROM pg_temp.storage659_preserve LOOP
   IF row.name='campaign_marker' THEN
     SELECT count(*),encode(sha256(convert_to(coalesce(string_agg(to_jsonb(x)::text,E'\n' ORDER BY to_jsonb(x)::text),''),'UTF8')),'hex')
       INTO n,d FROM shron_campaign228.world x;
   ELSE
     EXECUTE format($q$SELECT count(*),encode(sha256(convert_to(coalesce(string_agg(to_jsonb(x)::text,E'\n' ORDER BY to_jsonb(x)::text),''),'UTF8')),'hex') FROM public.%I x$q$,row.name) INTO n,d;
   END IF;
   IF n IS DISTINCT FROM row.n OR d IS DISTINCT FROM row.digest THEN RAISE EXCEPTION 'Old game row preservation failed'; END IF;
 END LOOP;
 IF EXISTS(SELECT 1 FROM public.shron_storage612_chest) OR EXISTS(SELECT 1 FROM public.shron_storage612_item)
     OR EXISTS(SELECT 1 FROM public.shron_storage612_receipt)
     OR EXISTS(SELECT 1 FROM pg_class c CROSS JOIN pg_roles r WHERE c.oid IN
        ('public.shron_storage612_chest'::regclass,'public.shron_storage612_item'::regclass,'public.shron_storage612_receipt'::regclass)
       AND r.rolname IN ('anon','authenticated','service_role','authenticator')
       AND has_table_privilege(r.oid,c.oid,'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER'))
 THEN RAISE EXCEPTION 'New storage not empty or rights invalid'; END IF;
 ALTER TABLE public.alembic_version DISABLE TRIGGER campaign228_fence;
 UPDATE public.alembic_version SET version_num='0006_storage612' WHERE version_num='0005_fate201';
 GET DIAGNOSTICS changed=ROW_COUNT;
 IF changed<>1 THEN RAISE EXCEPTION 'Unexpected Alembic metadata transition'; END IF;
 ALTER TABLE public.alembic_version ENABLE ALWAYS TRIGGER campaign228_fence;
 IF NOT EXISTS(SELECT 1 FROM pg_trigger WHERE tgrelid='public.alembic_version'::regclass AND tgname='campaign228_fence'
    AND tgenabled='A' AND tgtype=62 AND tgfoid='shron_campaign228.guard_write()'::regprocedure)
 THEN RAISE EXCEPTION 'Alembic metadata fence not restored'; END IF;
 RAISE NOTICE 'storage659 verified: 21 unchanged old public tables, unchanged campaign marker, 3 empty protected tables, revision 0006_storage612';
END $$;
