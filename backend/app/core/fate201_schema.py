"""One shared candidate startup/ready gate; custody remains enforced with flag off."""
CHECK_SQL="""
SELECT to_regclass('public.shron_fate201_run') IS NOT NULL AND
       to_regclass('public.shron_fate201_operation') IS NOT NULL AND
       to_regclass('public.shron_fate201_grant') IS NOT NULL AND
       to_regclass('public.shron_item_custody090') IS NOT NULL AND
       (SELECT count(*) FROM pg_trigger WHERE NOT tgisinternal AND tgenabled IN ('O','A') AND
           ((tgname='shron_custody090_validate' AND tgrelid=to_regclass('public.shron_item_custody090'))
            OR (tgname IN ('shron_custody090_item_write_guard','shron_custody090_owner_transfer') AND tgrelid=to_regclass('public.items'))))=3 AND
       (SELECT count(*) FROM pg_class WHERE relrowsecurity AND oid IN (
           to_regclass('public.shron_fate201_run'),to_regclass('public.shron_fate201_operation'),
           to_regclass('public.shron_fate201_grant'),to_regclass('public.shron_item_custody090')))=4 AND
       NOT EXISTS (SELECT 1 FROM pg_class c CROSS JOIN LATERAL aclexplode(COALESCE(c.relacl,acldefault('r',c.relowner))) x
                     WHERE c.oid IN (to_regclass('public.shron_fate201_run'),to_regclass('public.shron_fate201_operation'),
              to_regclass('public.shron_fate201_grant'),to_regclass('public.shron_item_custody090'))
              AND (x.grantee=0 OR x.grantee IN (SELECT oid FROM pg_roles WHERE rolname IN ('anon','authenticated','service_role')))) AND
       NOT EXISTS (SELECT 1 FROM pg_class c CROSS JOIN pg_roles r WHERE
              c.oid IN (to_regclass('public.shron_fate201_run'),to_regclass('public.shron_fate201_operation'),
                  to_regclass('public.shron_fate201_grant'),to_regclass('public.shron_item_custody090'))
              AND r.rolname IN ('anon','authenticated','service_role')
              AND has_table_privilege(r.oid,c.oid,'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER'))
"""
# Any new persisted progress or receipt, even completed, keeps the compatible
# runtime and secret mandatory. These are aggregate existence checks only.
# Used after CHECK_SQL, also while considering a manual legacy downgrade.
PERSISTED_SQL="""
SELECT EXISTS(SELECT 1 FROM public.shron_fate201_run)
    OR EXISTS(SELECT 1 FROM public.shron_fate201_operation)
    OR EXISTS(SELECT 1 FROM public.shron_fate201_grant)
    OR EXISTS(SELECT 1 FROM public.shron_item_custody090)
    OR EXISTS(SELECT 1 FROM public.characters WHERE
        narrative ?| ARRAY['fate201Presence','fate201Conditions','ferry209Oath','relic209Debt','lastFerry210','felix212','scribeRelic213','taleDiscovery215','npcReactions215']
        OR skills ? 'fate090')
    OR EXISTS(SELECT 1 FROM public.items WHERE
        genetics ?| ARRAY['incantation090','relic209Binding','scribeRelic213Binding']
        OR genetics->>'equipment160'='209_last_bank_oar')
"""
FERRY_HISTORY_SQL="""
SELECT EXISTS(SELECT 1 FROM public.shron_fate201_run WHERE
        state->>'story' = 'ADV_209_FERRY' OR (state->'_taleArchive209') ? 'ADV_209_FERRY')
    OR EXISTS(SELECT 1 FROM public.characters WHERE
        narrative->'fate201Presence'->>'story' = 'ADV_209_FERRY'
        OR (narrative->'fate201Presence'->'saved') ? 'ADV_209_FERRY'
        OR narrative ?| ARRAY['ferry209Oath','relic209Debt','lastFerry210'])
"""

FELIX_HISTORY_SQL="""
SELECT EXISTS(SELECT 1 FROM public.shron_fate201_run WHERE
        state->>'story' IN ('ADV_212_FUNERAL','ADV_212_MAP') OR (state->'_taleArchive209') ?| ARRAY['ADV_212_FUNERAL','ADV_212_MAP'])
    OR EXISTS(SELECT 1 FROM public.characters WHERE narrative ? 'felix212')
"""
