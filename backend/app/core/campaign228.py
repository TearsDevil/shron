"""Fixed-world release fence; no automatic cutover, reset, or DDL.

A world is a physical database. The engine stamps and verifies the binding
inside every transaction, including jobs and WebSocket callbacks. Independent
database triggers reject writes from older binaries that omit this stamp.
"""
from __future__ import annotations

import os
import time
import uuid
from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo
from fastapi import HTTPException
from sqlalchemy import text
from app.core.config import settings

PROTOCOL = 228
LOCK = 228202612  # independent of per-character and hut advisory locks
SCHEMA = "shron_campaign228"
UNAVAILABLE = "Мир временно закрыт. Откройте игру позже."
RELOAD = "Началась новая глава мира. Закройте игру и откройте её заново через Telegram."

@dataclass(frozen=True)
class World:
    id: str
    epoch: int
    starts_at: int
    @property
    def binding(self) -> str:
        return f"{self.id}:{self.epoch}"
    @property
    def date(self):
        return datetime.fromtimestamp(self.starts_at, ZoneInfo(settings.tz)).date()

def configured() -> World | None:
    raw, epoch, starts = settings.campaign228_id, settings.campaign228_epoch, settings.campaign228_started_at
    if not raw and not epoch and not starts:
        return None
    try:
        ident = str(uuid.UUID(raw))
        if ident != raw or uuid.UUID(raw).int == 0 or not 1 <= epoch < 2**31 or not 0 < starts <= int(time.time()) or len(settings.secret_key.strip()) < 32 or settings.secret_key == "skhron_dev_secret_key_change_in_prod":
            raise ValueError()
    except (ValueError, TypeError, OverflowError):
        raise HTTPException(503,UNAVAILABLE)
    return World(ident,epoch,starts)

# All mandatory admissions on an actual new-world Production deployment. The
# earlier 225 and old-mode local QA remain independently runnable; admission
# cannot be accidentally enabled on a public old world.
REQUIRED_RELEASE_FLAGS=(
    "enable_first_evening224","enable_origin222","enable_world_progression222",
    "five_sparks153_enabled","legacy155_enabled","enable_adventure164",
    "enable_decision_memory196","enable_chronicle158","enable_fate201",
    "enable_fate201_new_tales","enable_fate209","enable_fate212","enable_fate213",
    "enable_fate215_discovery","enable_equipment160","enable_gear160",
    "enable_combat_062_inventory","enable_wear222","enable_needs170",
    "enable_coop156","enable_coop157","enable_mire063_live",
    "enable_ridge067","enable_ridge067_live","enable_grave173","enable_floor172",
    "enable_floor174","enable_memory175","enable_floor176","enable_starosta177",
    "enable_shrine178","enable_leshy179","enable_leshy179_art_ready","enable_rune193",
    "enable_floor194","enable_floor194_charge",
    "enable_stove222","enable_wood226","enable_siege226","enable_elite226","enable_world_stories227",
    "enable_preparation166","enable_traits169","enable_peddler168","enable_duo_balance159","hunt087_accept_new",
)

def release_requirements(*, require_bound=False):
    world=configured()
    if world is None:
        if require_bound:
            raise HTTPException(503,"Новая кампания 228 не подготовлена")
        return
    if settings.app_env.strip().lower()=="production":
        # Docker starts Uvicorn without --workers; WEB_CONCURRENCY is its
        # worker count override. Each process would have its own pool and
        # MSK scheduler, and a free project does not have that headroom.
        try:
            if int(os.environ.get("WEB_CONCURRENCY", "1")) != 1:
                raise ValueError()
            settings.database_pool_options()
        except (ValueError,TypeError):
            raise HTTPException(503,"Новая кампания требует один runtime с ограниченным пулом БД")
        if (any(not getattr(settings, name, False) for name in REQUIRED_RELEASE_FLAGS)
            or settings.mire063_mode!="on" or settings.ridge067_mode!="on"
            or settings.enable_fate210_last_ferry or settings.enable_fate213_relic
            or settings.enable_owner_reset211a or settings.enable_owner_reset211b
            or not settings.bot_token or settings.bot_token.startswith("0000000000:")
            or len(settings.fate201_secret.strip())<32):
            raise HTTPException(503,"Обязательные механики новой кампании не готовы")

def generation(world: World, user: uuid.UUID) -> str:
    # Stable across auth, two sessions, new-character creation, and restart.
    return str(uuid.uuid5(uuid.UUID(world.id), f"epoch={world.epoch}:account={user}"))

def claims_for(user: uuid.UUID) -> dict:
    world=configured()
    return {} if world is None else {"campaign228": world.id, "campaignEpoch228":world.epoch, "generation228":generation(world,user)}

def validate_claims(claims: dict):
    world=configured()
    if world is None:
        # Never accept a token from a new physical world in an old-mode runtime
        # even if an operator accidentally reuses the same signing secret.
        if any(k in claims for k in ("campaign228","campaignEpoch228","generation228")):
            raise HTTPException(401,RELOAD)
        return
    try:
        user=uuid.UUID(str(claims["sub"]))
    except (KeyError,ValueError,TypeError):
        raise HTTPException(401,RELOAD)
    if type(claims.get("campaignEpoch228")) is not int or any(claims.get(k)!=v for k,v in claims_for(user).items()):
        raise HTTPException(401,RELOAD)

def admit(protocol: int | None):
    if configured() is not None and protocol != PROTOCOL:
        raise HTTPException(426,RELOAD)

def validate_init_date(auth_date: int):
    world=configured()
    if world and auth_date < world.starts_at:
        raise HTTPException(401,RELOAD)

def namespace(name: str) -> str:
    world=configured()
    return name if world is None else f"shron:{world.binding}:{name}"

# Verify marker and shared cutover lock before any ORM/SQL operation. The
# database trigger also takes this lock before each actual DML statement.
# Do NOT use a Python check that can race an already admitted transaction.
BIND_SQL=text(f"""
    SELECT campaign_id::text, epoch, starts_at, state, current_user::text AS role,
           writer_role::text, current_database() AS actual_db, database_name::text AS bound_db,
           r.rolsuper OR r.rolbypassrls OR r.rolcreaterole OR r.rolcreatedb AS privileged,
           has_table_privilege(current_user,'{SCHEMA}.world','INSERT,UPDATE,DELETE,TRUNCATE,TRIGGER,REFERENCES') AS can_change,
           has_schema_privilege(current_user,'{SCHEMA}','CREATE') AS can_create,
           pg_has_role(current_user, c.relowner, 'MEMBER') AS can_own,
           EXISTS(SELECT 1 FROM pg_auth_members m WHERE m.member=r.oid) AS has_membership
      FROM {SCHEMA}.world w
      JOIN pg_roles r ON r.rolname=current_user
      JOIN pg_class c ON c.oid='{SCHEMA}.world'::regclass
     WHERE singleton
""")

def begin_fence(connection):
    world=configured()
    if world is None:
        return
    try:
        connection.execute(text("SELECT pg_advisory_xact_lock_shared(:key)"),{"key":LOCK})
        row=connection.execute(BIND_SQL).mappings().one_or_none()
        if (row is None or row["campaign_id"] != world.id or row["epoch"] != world.epoch
            or row["starts_at"] != world.starts_at or row["state"]!="active"
            or row["role"]!=row["writer_role"] or row["actual_db"]!=row["bound_db"]
            or row["privileged"] or row["can_change"] or row["can_create"] or row["can_own"] or row["has_membership"]):
            raise HTTPException(503,UNAVAILABLE)
        connection.execute(text("SELECT set_config('shron.campaign228', :binding, true)"),{"binding":world.binding})
    except HTTPException:
        raise
    except Exception as exc:
        # Do not silently fall back to the legacy world if configuration/table
        # is wrong, privileges have drifted, or DB is inaccessible.
        raise HTTPException(503,UNAVAILABLE) from exc

async def readiness(connection):
    release_requirements()
    world=configured()
    found=bool(await connection.scalar(text("SELECT to_regclass('shron_campaign228.world') IS NOT NULL")))
    if found != (world is not None):
        raise HTTPException(503,UNAVAILABLE)
    if world is None:
        return
    # Guard each *mutable* public relation and all sequences: the runtime must
    # not own them or be able to disable the trigger. Unknown new tables fail
    # closed until the migration operator includes their statement guard.
    result=await connection.scalar(text("""
      SELECT NOT EXISTS(
        SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
        WHERE n.nspname='public' AND c.relkind IN ('r','p','S') AND
          (pg_has_role(current_user,c.relowner,'MEMBER')
           OR (c.relkind IN ('r','p') AND NOT c.relrowsecurity)
           OR (c.relkind IN ('r','p') AND NOT EXISTS(
               SELECT 1 FROM pg_trigger t WHERE t.tgrelid=c.oid AND NOT t.tgisinternal
                 AND t.tgname='campaign228_fence' AND t.tgenabled='A'
                 AND t.tgfoid='shron_campaign228.guard_write()'::regprocedure
                 AND t.tgtype=62)))
      )
        AND NOT EXISTS (
          SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
          WHERE n.nspname='public' AND c.relkind IN ('v','m','f')
        )
        AND NOT EXISTS(SELECT 1 FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace
                        WHERE n.nspname='public' AND p.prosecdef)
        -- Effective API privileges must stay absent even if inherited from a
        -- different role. Every explicit non-owner/non-writer direct grant,
        -- including PUBLIC (grantee 0), is unclassified and stops release.
        AND NOT EXISTS (
          SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
          CROSS JOIN LATERAL aclexplode(coalesce(c.relacl,acldefault(
            CASE WHEN c.relkind='S' THEN 's'::"char" ELSE 'r'::"char" END,c.relowner))) a
          WHERE n.nspname IN ('public','shron_campaign228') AND c.relkind IN ('r','p','S')
            AND a.grantee NOT IN (c.relowner,(SELECT oid FROM pg_roles WHERE rolname=current_user))
        )
        AND NOT EXISTS (
          SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
          CROSS JOIN pg_roles r
          WHERE n.nspname IN ('public','shron_campaign228') AND c.relkind IN ('r','p','S')
            AND r.rolname IN ('anon','authenticated','service_role','authenticator') AND
            CASE WHEN c.relkind='S' THEN has_sequence_privilege(r.oid,c.oid,'USAGE,SELECT,UPDATE')
                 ELSE has_table_privilege(r.oid,c.oid,'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER') END
        )
        AND NOT EXISTS(SELECT 1 FROM pg_roles WHERE rolname IN ('anon','authenticated','service_role','authenticator')
                       AND has_schema_privilege(oid,'public','CREATE'))
        AND (SELECT relrowsecurity FROM pg_class WHERE oid='shron_campaign228.world'::regclass)
        AND EXISTS(SELECT 1 FROM pg_policy p WHERE p.polrelid='shron_campaign228.world'::regclass
                    AND p.polname='campaign228_marker_select' AND p.polcmd='r'
                    AND p.polroles=ARRAY[(SELECT oid FROM pg_roles WHERE rolname=current_user)])
        AND NOT EXISTS(SELECT 1 FROM pg_policy p WHERE p.polrelid='shron_campaign228.world'::regclass
                        AND p.polname<>'campaign228_marker_select')
        AND NOT has_schema_privilege(current_user,'public','CREATE')
        AND NOT pg_has_role(current_user,(SELECT datdba FROM pg_database WHERE datname=current_database()),'MEMBER')
        AND NOT EXISTS (
          SELECT 1 FROM pg_class r JOIN pg_namespace n ON n.oid=r.relnamespace
          WHERE n.nspname='public' AND r.relrowsecurity
           AND r.relname NOT IN ('shron_owner_reset211a','shron_owner_reset211b')
           AND (NOT EXISTS(SELECT 1 FROM pg_policy p WHERE p.polrelid=r.oid
                            AND p.polname='campaign228_runtime' AND p.polroles=ARRAY[(SELECT oid FROM pg_roles WHERE rolname=current_user)])
             OR EXISTS(SELECT 1 FROM pg_policy p WHERE p.polrelid=r.oid
                         AND p.polroles IS DISTINCT FROM ARRAY[(SELECT oid FROM pg_roles WHERE rolname=current_user)]))
        )
    """))
    if not result:
        raise HTTPException(503,UNAVAILABLE)
