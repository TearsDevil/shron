-- OFFLINE OPERATOR ONLY: stop all API/bot/scheduler writers, verify exact backup UUID,
-- set session variable shron.reset_backup_id to that UUID before executing this file.
-- Refuses any changed personal state or active co-op/raid. Keeps backup for audit.
BEGIN;
SET LOCAL lock_timeout='3s';
SET LOCAL statement_timeout='30s';
DO $restore$
DECLARE a public.shron_owner_reset211a%ROWTYPE;
DECLARE observed jsonb;
BEGIN
    IF (SELECT version_num FROM public.alembic_version) <> '0004_bestiary084' THEN
        RAISE EXCEPTION 'Owner reset restore is only supported by the 0.8 schema';
    END IF;
    SELECT * INTO STRICT a FROM public.shron_owner_reset211a
        WHERE id=current_setting('shron.reset_backup_id')::uuid FOR UPDATE;
    PERFORM pg_advisory_xact_lock(hashtextextended(a.user_id::text,211));
    IF to_regclass('public.shron_owner_reset211b') IS NOT NULL THEN
        DECLARE repeated boolean;
        BEGIN
            EXECUTE 'SELECT EXISTS(SELECT 1 FROM public.shron_owner_reset211b WHERE user_id=$1)' INTO repeated USING a.user_id;
            IF repeated THEN RAISE EXCEPTION 'This archive is no longer the latest generation'; END IF;
        END;
    END IF;
    PERFORM id FROM public.characters WHERE id=a.character_id AND user_id=a.user_id FOR UPDATE;
    IF NOT FOUND THEN RAISE EXCEPTION 'character missing'; END IF;
    IF EXISTS(SELECT 1 FROM public.shron_coop_actor156 WHERE char_id=a.character_id)
        OR EXISTS(SELECT 1 FROM public.shron_coop_battle_actor157 WHERE char_id=a.character_id)
        OR EXISTS(SELECT 1 FROM public.shron_coop156 WHERE (a_id=a.character_id OR b_id=a.character_id) AND status IN ('invited','active'))
        OR EXISTS(SELECT 1 FROM public.shron_coop_battle157 WHERE (a_id=a.character_id OR b_id=a.character_id) AND status IN ('invited','active'))
        THEN RAISE EXCEPTION 'active co-op'; END IF;
    SELECT jsonb_build_object(
        'character',(SELECT to_jsonb(c) FROM public.characters c WHERE c.id=a.character_id),
        'items',(SELECT COALESCE(jsonb_agg(to_jsonb(i) ORDER BY i.id),'[]') FROM public.items i WHERE owner_char_id=a.character_id),
        'shron_memory196',(SELECT COALESCE(jsonb_agg(to_jsonb(t) ORDER BY to_jsonb(t)::text),'[]') FROM public.shron_memory196 t WHERE user_id=a.user_id),
        'shron_memory_operation196',(SELECT COALESCE(jsonb_agg(to_jsonb(t) ORDER BY to_jsonb(t)::text),'[]') FROM public.shron_memory_operation196 t WHERE user_id=a.user_id)
    ) INTO observed;
    IF a.before_state IS NOT DISTINCT FROM a.after_state THEN
        RAISE EXCEPTION 'Archive contains no different personal state; no restore needed';
    END IF;
    IF observed IS DISTINCT FROM a.after_state THEN
        RAISE EXCEPTION 'post-reset state has progressed; keep both versions, no destructive restore';
    END IF;
    IF EXISTS(SELECT 1 FROM public.items i JOIN jsonb_populate_recordset(NULL::public.items,a.before_state->'items') j USING(id))
       THEN RAISE EXCEPTION 'item UUID collision; no destructive restore'; END IF;
    UPDATE public.characters c SET
      (name,gender,avatar_variant,appearance,customization_completed,room_location,pos_x,pos_y,hp,max_hp,stamina,max_stamina,has_chill,status,night_duty,skills,traits,unlocked_recipes,narrative,bestiary084,onboarding_step,expedition_ends_at,biography_log)
      = (SELECT j.name,j.gender,j.avatar_variant,j.appearance,j.customization_completed,j.room_location,j.pos_x,j.pos_y,j.hp,j.max_hp,j.stamina,j.max_stamina,j.has_chill,j.status,j.night_duty,j.skills,j.traits,j.unlocked_recipes,j.narrative,j.bestiary084,j.onboarding_step,j.expedition_ends_at,j.biography_log FROM jsonb_populate_record(NULL::public.characters,a.before_state->'character') j)
      WHERE c.id=a.character_id;
    INSERT INTO public.items SELECT * FROM jsonb_populate_recordset(NULL::public.items,a.before_state->'items');
    INSERT INTO public.shron_memory196 SELECT * FROM jsonb_populate_recordset(NULL::public.shron_memory196,a.before_state->'shron_memory196');
    INSERT INTO public.shron_memory_operation196 SELECT * FROM jsonb_populate_recordset(NULL::public.shron_memory_operation196,a.before_state->'shron_memory_operation196');
END $restore$;
COMMIT;
