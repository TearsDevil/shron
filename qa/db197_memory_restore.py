"""Disposable PostgreSQL-only integration QA. Never point this at a live DB.

Run after Alembic and prerequisite ops on a FRESH, empty loopback database:
    PYTHONPATH=backend GAME_DATA_DIR=game_data APP_ENV=development \
    DATABASE_URL=postgresql+asyncpg://postgres@127.0.0.1:55497/shron197_memory_test \
    python qa/db197_memory_restore.py
"""
import asyncio
import json
from pathlib import Path
from urllib.parse import urlsplit
import uuid

import asyncpg
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text

from app.core.config import settings
from app.core.database import AsyncSessionLocal, engine
from app.core.game_data import game_data_manager
from app.domains.world import decision_memory196 as memory
from app.main import app
from app.models.game import Character, Item, ItemCategory

BASE = ("users", "characters", "huts", "hut_rooms", "items", "alembic_version")
MEMORY = ("shron_memory196", "shron_memory_operation196")
TABLES = BASE + MEMORY
ROLES = ("anon", "authenticated", "service_role", "db197_public_probe")
PRIVS = ("SELECT", "INSERT", "UPDATE", "DELETE", "TRUNCATE", "REFERENCES", "TRIGGER")
SCHEMA = "snapshot_197_local_test"
ROOT = Path(__file__).resolve().parents[1]


async def counts(conn, table_names, schema="public"):
    return {t: await conn.fetchval(f'SELECT count(*) FROM {schema}."{t}"') for t in table_names}


async def equal(conn, a, b):
    return await conn.fetchval(f"SELECT count(*) FROM (SELECT * FROM {a} EXCEPT ALL SELECT * FROM {b}) q") == 0 and await conn.fetchval(f"SELECT count(*) FROM (SELECT * FROM {b} EXCEPT ALL SELECT * FROM {a}) q") == 0


async def main():
    url = settings.database_url.replace("postgresql+asyncpg://", "postgresql://")
    target = urlsplit(url)
    assert target.hostname in ("127.0.0.1", "localhost", "::1"), "Loopback only"
    assert target.path == "/shron197_memory_test", "Use only dedicated empty QA database"
    assert settings.app_env == "development"
    assert not settings.enable_decision_memory196
    conn = await asyncpg.connect(url)
    try:
        assert await conn.fetchval("SELECT version_num FROM public.alembic_version") == "0004_bestiary084"
        assert not await conn.fetchval("SELECT to_regclass('public.shron_memory196') IS NOT NULL")
        assert not await conn.fetchval("SELECT to_regclass('public.shron_memory_operation196') IS NOT NULL")
        assert (await counts(conn, BASE))["users"] == 0, "Fresh DB only"
        # An old save with actual existing signed player, backpack, parameters.
        await game_data_manager.reload(trigger="qa197")
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
            async def login():
                r = await client.post("/auth/telegram", json={"dev_tg_id": uuid.uuid4().int % (2**51 - 1) + 1})
                assert r.status_code == 200, r.text
                return uuid.UUID(r.json()["snapshot"]["me"]["id"]), {"Authorization": f"Bearer {r.json()['access_token']}"}
            hero1, h1 = await login()
            hero2, h2 = await login()
            async with AsyncSessionLocal() as db:
                char = await db.get(Character, hero1)
                char.narrative = {
                    "version":"0.3.0","resident":True,"room":"izba","road_count":8,
                    "position":[185,765],"revision":23,"rest":1798141563,
                    "narrative":{"chapter_completed":True,"active_stage":8,
                                 "completed_stages":list(range(1,9)),"server_flags":["first_night_survived"]}
                }
                char.hp = 84
                char.stamina = 6
                char.onboarding_step = 5
                db.add(Item(owner_char_id=hero1, hut_id=char.hut_id, category=ItemCategory.RESOURCE,
                            template_code="marsh_ore", quantity=7))
                await db.commit()
            old = await counts(conn, BASE)
            for t in BASE:
                await conn.execute(f'CREATE TEMP TABLE "old_{t}" AS TABLE public."{t}"')
            assert (await client.get("/ready")).status_code == 200
            assert (await client.get("/chronicle158/memory", headers=h1)).status_code == 404
            settings.enable_decision_memory196 = True
            assert (await client.get("/ready")).status_code == 503
            settings.enable_decision_memory196 = False

            # Realistic Supabase-like role defaults, including bypass-RLS service role.
            for role in ROLES:
                if not await conn.fetchval("SELECT EXISTS(SELECT 1 FROM pg_roles WHERE rolname=$1)", role):
                    await conn.execute(f'CREATE ROLE {role} NOLOGIN' + (" BYPASSRLS" if role == "service_role" else ""))
            for role in ROLES[:3]:
                await conn.execute(f"ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO {role}")
                await conn.execute(f"ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO {role}")
            sql = (ROOT/"ops/shron196_decision_memory.sql").read_text()
            await conn.execute(sql)
            for t in BASE:
                assert await equal(conn, f'public."{t}"', f'"old_{t}"'), t
            assert await counts(conn, MEMORY) == dict.fromkeys(MEMORY, 0)
            assert (await client.get("/ready")).status_code == 200
            settings.enable_decision_memory196 = True
            assert (await client.get("/ready")).status_code == 200
            for headers in (h1,h2):
                r = await client.get("/chronicle158/memory", headers=headers)
                assert r.status_code == 200 and r.json() == {"items": [], "next_cursor": None}, r.text
            assert (await client.get("/chronicle158/memory")).status_code == 401

            async def write(hero, source, result):
                async with AsyncSessionLocal() as db:
                    char = await db.get(Character, hero)
                    await memory.record(db,char,scope="qa197",location_id="road",location_label="Дорога",
                         story_id="qa197-story",story_label="Испытание",stage_id="1",stage_label="След",
                         decision_id="inspect",decision_label="Осмотреть",result=result,source=source,
                         changes=[{"kind":"hp","name":"Здоровье","delta":-5}])
                    await db.commit()
            await write(hero1, "one", "Первый исход")
            await write(hero1, "one", "Первый исход")  # retry
            await write(hero2, "two", "Второй исход")
            await write(hero1, "three", "Иной исход")
            assert await counts(conn, MEMORY) == {MEMORY[0]: 3, MEMORY[1]: 3}
            for headers, expected in ((h1, {"Первый исход","Иной исход"}),(h2,{"Второй исход"})):
                r=await client.get("/chronicle158/memory",headers=headers)
                assert r.status_code==200 and r.headers["cache-control"]=="private, no-store",r.text
                assert {v["result"] for row in r.json()["items"] for v in row["observed"]}==expected,r.text
                assert all(v["repeat_count"] == 1 for row in r.json()["items"] for v in row["observed"])
            # Real off mode: no writes or reads; reactivation restores personal knowledge.
            settings.enable_decision_memory196 = False
            assert (await client.get("/chronicle158/memory", headers=h1)).status_code==404
            await write(hero1,"off","Не должен записаться")
            assert await counts(conn, MEMORY) == {MEMORY[0]: 3, MEMORY[1]: 3}
            assert (await client.get("/ready")).status_code==200
            settings.enable_decision_memory196=True
            assert (await client.get("/chronicle158/memory", headers=h1)).status_code==200

            # Reapply after populated data and intentionally re-granted rights.
            for t in MEMORY:
                await conn.execute(f'CREATE TEMP TABLE "pre_{t}" AS TABLE public."{t}"')
                await conn.execute(f"GRANT ALL ON TABLE public.{t} TO PUBLIC, anon, authenticated, service_role")
            await conn.execute("GRANT ALL ON SEQUENCE public.shron_memory196_id_seq TO PUBLIC, anon, authenticated, service_role")
            await conn.execute(sql)
            for t in MEMORY:
                assert await equal(conn,f"public.{t}",f'"pre_{t}"'),t
                assert await conn.fetchval("SELECT relrowsecurity FROM pg_class WHERE oid=$1::regclass", f"public.{t}")
                assert not await conn.fetchval("SELECT EXISTS(SELECT 1 FROM pg_policies WHERE schemaname='public' AND tablename=$1)",t)
                for role in ROLES:
                    for privilege in PRIVS:
                        assert not await conn.fetchval("SELECT has_table_privilege($1,$2,$3)",role,f"public.{t}",privilege),(role,t,privilege)
                    await conn.execute(f"SET ROLE {role}")
                    try:
                        await conn.fetchval(f"SELECT count(*) FROM public.{t}")
                    except asyncpg.InsufficientPrivilegeError:
                        pass
                    else:
                        raise AssertionError((role,t,"SELECT not denied"))
                    finally:
                        await conn.execute("RESET ROLE")
            for role in ROLES:
                for privilege in ("USAGE","SELECT","UPDATE"):
                    assert not await conn.fetchval("SELECT has_sequence_privilege($1,'public.shron_memory196_id_seq',$2)",role,privilege)
            assert await conn.fetchval("SELECT version_num FROM public.alembic_version")=="0004_bestiary084"

            # Backup snapshot of eight tables; recreate exact values into independent temp tables.
            # No production table is deleted/replaced even in this disposable test.
            async with conn.transaction(isolation="repeatable_read"):
                await conn.execute(f"CREATE SCHEMA {SCHEMA}; REVOKE ALL ON SCHEMA {SCHEMA} FROM PUBLIC, anon, authenticated, service_role")
                original_counts=await counts(conn,TABLES)
                for t in TABLES:
                    await conn.execute(f'CREATE TABLE {SCHEMA}."{t}" AS TABLE public."{t}"; ALTER TABLE {SCHEMA}."{t}" ENABLE ROW LEVEL SECURITY; REVOKE ALL ON TABLE {SCHEMA}."{t}" FROM PUBLIC, anon, authenticated, service_role')
                seq=dict(await conn.fetchrow("SELECT last_value,is_called FROM public.shron_memory196_id_seq"))
                await conn.execute(f"CREATE TABLE {SCHEMA}.identity_state AS SELECT last_value,is_called FROM public.shron_memory196_id_seq; ALTER TABLE {SCHEMA}.identity_state ENABLE ROW LEVEL SECURITY; REVOKE ALL ON TABLE {SCHEMA}.identity_state FROM PUBLIC, anon, authenticated, service_role")
                for t in (*TABLES,"identity_state"):
                    for role in ROLES:
                        assert not await conn.fetchval("SELECT has_table_privilege($1,$2,'SELECT')",role,f'{SCHEMA}.{t}')
                assert await counts(conn,TABLES,SCHEMA)==original_counts
                restore={}
                for t in TABLES:
                    # Fresh independent identity; constraints copied where safe;
                    # LIKE does not copy FKs into the scratch tables.
                    await conn.execute(f'CREATE TEMP TABLE "restore_{t}" (LIKE public."{t}" INCLUDING ALL)')
                    await conn.execute(f'INSERT INTO "restore_{t}" SELECT * FROM {SCHEMA}."{t}"')
                    assert await equal(conn,f'public."{t}"',f'"restore_{t}"'),t
                    restore[t]=await conn.fetchval(f'SELECT count(*) FROM "restore_{t}"')
                restored_seq=await conn.fetchval("SELECT pg_get_serial_sequence('restore_shron_memory196','id')")
                await conn.fetchval("SELECT setval($1::regclass,$2,$3)",restored_seq,seq["last_value"],seq["is_called"])
                next_id=await conn.fetchval("SELECT nextval($1::regclass)",restored_seq)
                assert next_id>await conn.fetchval("SELECT max(id) FROM restore_shron_memory196")
                assert await conn.fetchval("SELECT last_value FROM public.shron_memory196_id_seq")==seq["last_value"]
            print(json.dumps({"server_version":await conn.fetchval("SHOW server_version"),"old_counts":old,
              "old_six_exactly_unchanged_after_install":True,"readiness_off_absent_200":True,"readiness_on_absent_503":True,
              "readiness_on_present_200":True,"owner_isolation":True,"retry_count_unchanged":True,
              "feature_off_404_no_write":True,"reinstall_preserved_data":True,"rls_tables":2,
              "role_table_privilege_negative_checks":len(ROLES)*len(MEMORY)*len(PRIVS),
              "actual_select_denials":len(ROLES)*len(MEMORY),
              "sequence_privilege_negative_checks":len(ROLES)*3,"snapshot_counts":original_counts,
              "restored_counts":restore,"except_all_differences_each_direction":0,"private_snapshot_tables":9,
              "sequence_original":seq,"sequence_restored_next_id":next_id,"alembic":"0004_bestiary084"},ensure_ascii=False,indent=2))
    finally:
        settings.enable_decision_memory196=False
        await conn.close()
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
