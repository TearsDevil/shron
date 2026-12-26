-- Read-only check for proposed rollback to a runtime without custody protection.
-- Execute under a maintenance fence (all writes/commands stopped), before any
-- downgrade of 0005_fate201. Never delete unavailable rows or restore stale data.
DO $$ BEGIN
    IF EXISTS (SELECT 1 FROM public.shron_item_custody090 WHERE state IN ('held','left','lost')) THEN
        RAISE EXCEPTION 'Unsafe legacy rollback: unavailable Item UUIDs remain';
    END IF;
END $$;
-- Completed new runs and receipts are progress too. A successful check is
-- only a precondition for an independently authorized legacy marker reversal.
DO $$ BEGIN
    IF EXISTS(SELECT 1 FROM public.shron_fate201_run)
       OR EXISTS(SELECT 1 FROM public.shron_fate201_operation)
       OR EXISTS(SELECT 1 FROM public.shron_fate201_grant)
       OR EXISTS(SELECT 1 FROM public.shron_item_custody090)
       OR EXISTS(SELECT 1 FROM public.characters WHERE
           narrative ?| ARRAY['fate201Presence','fate201Conditions','ferry209Oath','relic209Debt','lastFerry210','felix212','scribeRelic213','taleDiscovery215','npcReactions215'] OR skills ? 'fate090')
       OR EXISTS(SELECT 1 FROM public.items WHERE
           genetics ?| ARRAY['incantation090','relic209Binding','scribeRelic213Binding'] OR genetics->>'equipment160'='209_last_bank_oar') THEN
        RAISE EXCEPTION 'Unsafe legacy rollback: saved 0.9.0 progress remains; use compatible drain';
    END IF;
END $$;
