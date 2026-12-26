-- SHR-DEV-201 custody: install on an isolated/authorized migration DB.
-- Independent of story flag. Must be applied before starting 201 runtime.
-- Standalone statements are transaction-safe/idempotent. Caller owns BEGIN/COMMIT.
CREATE TABLE IF NOT EXISTS public.shron_item_custody090 (
    item_id uuid PRIMARY KEY REFERENCES public.items(id) ON DELETE CASCADE,
    owner_char_id uuid NOT NULL,
    hut_id uuid NOT NULL,
    state varchar(8) NOT NULL,
    payload jsonb NOT NULL,
    CONSTRAINT custody090_state CHECK(state IN ('held','left','lost','returned')),
    CONSTRAINT custody090_payload CHECK(jsonb_typeof(payload) = 'object' AND COALESCE(payload->>'state','') = state)
);
CREATE INDEX IF NOT EXISTS ix_shron_item_custody090_owner_char_id
    ON public.shron_item_custody090(owner_char_id);
ALTER TABLE public.shron_item_custody090 ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.shron_item_custody090 FROM PUBLIC;
DO $$
DECLARE role_name text;
BEGIN
    FOREACH role_name IN ARRAY ARRAY['anon','authenticated','service_role'] LOOP
        IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname=role_name) THEN
            EXECUTE format('REVOKE ALL ON TABLE public.shron_item_custody090 FROM %I', role_name);
        END IF;
    END LOOP;
END $$;

-- Validate actual inventory row and legal transition, including raw internal SQL.
CREATE OR REPLACE FUNCTION public.shron_custody090_validate() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog, public AS $$
DECLARE held_item public.items%ROWTYPE;
BEGIN
    IF TG_OP = 'DELETE' THEN
        IF OLD.state IN ('held','left','lost') THEN
            RAISE EXCEPTION 'Unavailable Item UUID cannot be removed from custody' USING ERRCODE='23514';
        END IF;
        RETURN OLD;
    END IF;

    SELECT * INTO held_item FROM public.items
       WHERE id=NEW.item_id FOR UPDATE;
    IF NOT FOUND OR held_item.owner_char_id IS DISTINCT FROM NEW.owner_char_id
       OR held_item.hut_id IS DISTINCT FROM NEW.hut_id THEN
        RAISE EXCEPTION 'Custody owner does not match Item UUID' USING ERRCODE='23514';
    END IF;

    IF TG_OP = 'UPDATE' THEN
        IF OLD.item_id IS DISTINCT FROM NEW.item_id
           OR OLD.owner_char_id IS DISTINCT FROM NEW.owner_char_id
           OR OLD.hut_id IS DISTINCT FROM NEW.hut_id THEN
            RAISE EXCEPTION 'Custody identity is immutable' USING ERRCODE='23514';
        END IF;
        IF OLD.state='lost' AND (OLD.payload IS DISTINCT FROM NEW.payload OR NEW.state<>'lost') THEN
            RAISE EXCEPTION 'Permanently lost Item UUID cannot be returned' USING ERRCODE='23514';
        END IF;
        IF OLD.state='left' AND NEW.state NOT IN ('left','lost','returned') THEN
            RAISE EXCEPTION 'Left Item UUID must first be recovered' USING ERRCODE='23514';
        END IF;
        IF OLD.state IN ('held','left','lost') AND
           (OLD.payload->'slot' IS DISTINCT FROM NEW.payload->'slot'
            OR OLD.payload->'code' IS DISTINCT FROM NEW.payload->'code'
            OR OLD.payload->'quantity' IS DISTINCT FROM NEW.payload->'quantity'
            OR OLD.payload->'holder' IS DISTINCT FROM NEW.payload->'holder'
            OR OLD.payload->'capture_step' IS DISTINCT FROM NEW.payload->'capture_step') THEN
            RAISE EXCEPTION 'Custody capture facts are immutable while unavailable' USING ERRCODE='23514';
        END IF;
    END IF;

    IF NEW.state IN ('held','left','lost') THEN
        IF held_item.equipped_slot IS NOT NULL OR held_item.quantity<=0
           OR held_item.template_code IS DISTINCT FROM NEW.payload->>'code'
           OR held_item.quantity::text IS DISTINCT FROM NEW.payload->>'quantity'
           OR held_item.category::text IN ('QUEST','RIDDLE')
           OR held_item.template_code IN ('rune_key','starosta_key','ancient_heartwood','wire')
           OR COALESCE(held_item.genetics->>'unique','false') NOT IN ('false','0','null','')
           OR COALESCE(held_item.genetics->>'storyReward','false') NOT IN ('false','0','null','')
           OR COALESCE(held_item.genetics->>'protected','false') NOT IN ('false','0','null','')
           OR COALESCE(held_item.genetics->>'concealed','false') NOT IN ('false','0','null','')
           OR COALESCE(held_item.genetics->'equipment160Meta'->>'protected','false') NOT IN ('false','0','null','') THEN
            RAISE EXCEPTION 'Item UUID is protected or its capture facts do not match' USING ERRCODE='23514';
        END IF;
    END IF;
    RETURN NEW;
END $$;
DROP TRIGGER IF EXISTS shron_custody090_validate ON public.shron_item_custody090;
CREATE TRIGGER shron_custody090_validate
BEFORE INSERT OR UPDATE OR DELETE ON public.shron_item_custody090
FOR EACH ROW EXECUTE FUNCTION public.shron_custody090_validate();

-- Independent DB safeguard against stale identity maps, direct SQL, and old
-- code. Item slots, wear, quantity, quality, genetics, owner and hut remain
-- untouched while held/left/lost. Return must release ledger first, atomically.
CREATE OR REPLACE FUNCTION public.shron_custody090_item_write_guard() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog, public AS $$
BEGIN
    IF EXISTS (SELECT 1 FROM public.shron_item_custody090 c
               WHERE c.item_id=OLD.id AND c.state IN ('held','left','lost')) THEN
        RAISE EXCEPTION 'Item UUID is unavailable in custody' USING ERRCODE='23514';
    END IF;
    IF TG_OP='DELETE' THEN RETURN OLD; END IF;
    RETURN NEW;
END $$;
DROP TRIGGER IF EXISTS shron_custody090_item_write_guard ON public.items;
CREATE TRIGGER shron_custody090_item_write_guard
BEFORE UPDATE OR DELETE ON public.items
FOR EACH ROW EXECUTE FUNCTION public.shron_custody090_item_write_guard();

-- A returned Item is ordinary personal property again; its historical story
-- receipt remains in memory. If later transferred to another owner/hut, remove
-- the old owner's nonblocking ledger entry, not the Item itself.
CREATE OR REPLACE FUNCTION public.shron_custody090_owner_transfer() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog, public AS $$
BEGIN
    IF OLD.owner_char_id IS DISTINCT FROM NEW.owner_char_id OR
       OLD.hut_id IS DISTINCT FROM NEW.hut_id THEN
        DELETE FROM public.shron_item_custody090
           WHERE item_id=NEW.id AND state='returned';
    END IF;
    RETURN NEW;
END $$;
DROP TRIGGER IF EXISTS shron_custody090_owner_transfer ON public.items;
CREATE TRIGGER shron_custody090_owner_transfer
AFTER UPDATE OF owner_char_id,hut_id ON public.items
FOR EACH ROW EXECUTE FUNCTION public.shron_custody090_owner_transfer();
