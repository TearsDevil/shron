"""Private 211 readiness/legacy rollback guard on a dedicated local DB only."""
import os, subprocess, sys, uuid
from pathlib import Path
from urllib.parse import urlsplit
import pytest
from fastapi import HTTPException
from sqlalchemy import text
from app.core.config import settings
from app.core.database import engine, AsyncSessionLocal
from app.models.game import User, Hut, Character, HutRoom
from app.core.fate201_schema import CHECK_SQL, PERSISTED_SQL, FERRY_HISTORY_SQL
from app.domains.world import fate201, last_ferry210
from app.main import ready, fate_release_readiness, health_check
from app.core.game_data import game_data_manager


def test_last_ferry_production_switch_refuses_even_if_other_flags_on(monkeypatch):
    monkeypatch.setattr(settings,"enable_fate201",True)
    monkeypatch.setattr(settings,"five_sparks153_enabled",True)
    monkeypatch.setattr(settings,"enable_fate210_last_ferry",True)
    monkeypatch.setattr(settings,"app_env","production")
    assert not last_ferry210.enabled()
    with pytest.raises(HTTPException) as exc:fate_release_readiness()
    assert exc.value.status_code==503
    monkeypatch.setattr(settings,"enable_fate210_last_ferry",False)
    fate_release_readiness();assert not last_ferry210.enabled()
    monkeypatch.setattr(settings,"app_env","development")
    monkeypatch.setattr(settings,"enable_fate210_last_ferry",True)
    fate_release_readiness();assert last_ferry210.enabled()


@pytest.mark.asyncio
async def test_real_private_schema_detects_inherited_permission_and_completed_progress(monkeypatch):
    url=urlsplit(settings.database_url)
    assert url.hostname in {"127.0.0.1","localhost"} and url.path=="/shron_candidate211_release" and not url.query
    assert settings.app_env=="development" and not settings.bot_token
    monkeypatch.setattr(settings,"enable_fate201",False)
    monkeypatch.setattr(settings,"enable_fate209",False)
    monkeypatch.setattr(settings,"enable_fate210_last_ferry",False)
    monkeypatch.setattr(settings,"fate201_secret","")
    monkeypatch.setattr(settings,"five_sparks153_enabled",True)
    monkeypatch.setattr(settings,"enable_decision_memory196",True)
    await game_data_manager.reload(trigger="test211")
    try:
        async with engine.begin() as conn:
            assert await conn.scalar(text(CHECK_SQL)) and not await conn.scalar(text(PERSISTED_SQL))
        assert (await ready())["database_revision"]=="0005_fate201"
        h=await health_check();assert h["lastFerry210"] is False and h["fate201"] is False
        async with engine.begin() as conn:
            await conn.execute(text("CREATE ROLE shron_test211_inherited NOLOGIN"))
            await conn.execute(text("GRANT SELECT ON public.shron_fate201_run TO shron_test211_inherited"))
            await conn.execute(text("GRANT shron_test211_inherited TO anon"))
            assert not await conn.scalar(text(CHECK_SQL))
        with pytest.raises(HTTPException) as exc:await ready()
        assert exc.value.status_code==503
        async with engine.begin() as conn:
            await conn.execute(text("REVOKE shron_test211_inherited FROM anon"))
            await conn.execute(text("REVOKE SELECT ON public.shron_fate201_run FROM shron_test211_inherited"))
            await conn.execute(text("DROP ROLE shron_test211_inherited"))
            assert await conn.scalar(text(CHECK_SQL))
        # Synthetic completed receipt, not a held/active character: guard must
        # still require stable secret and compatible runtime/read-only history.
        uid=uuid.uuid4();hid=uuid.uuid4();cid=uuid.uuid4()
        async with AsyncSessionLocal() as db:
            db.add_all([User(id=uid,tg_id=211,first_name="Synthetic"),Hut(id=hid,name="Synthetic")]);await db.flush()
            db.add_all([HutRoom(hut_id=hid,room_code=room) for room in ("izba","cellar_1")])
            db.add(Character(id=cid,user_id=uid,hut_id=hid,name="Synthetic",narrative={}));await db.flush()
            await db.execute(text("""INSERT INTO public.shron_fate201_run(character_id,revision,state) VALUES(:cid,2,'{"story":"ADV_200_WOLFSKINS","_taleArchive209":{"ADV_209_FERRY":{"story":"ADV_209_FERRY"}}}'::jsonb)"""),{"cid":cid})
            await db.commit()
        async with engine.begin() as conn:
            assert await conn.scalar(text(PERSISTED_SQL)) and await conn.scalar(text(FERRY_HISTORY_SQL))
        with pytest.raises(HTTPException) as exc:await ready()
        assert exc.value.status_code==503
        monkeypatch.setattr(settings,"fate201_secret","local-211-closed-test-stable-secret-0000")
        calls=[];original=fate201.catalogue
        monkeypatch.setattr(fate201,"catalogue",lambda story=fate201.STORY:(calls.append(story),original(story))[1])
        assert (await ready())["database_revision"]=="0005_fate201"
        assert fate201.FERRY in calls
        monkeypatch.setattr(settings,"five_sparks153_enabled",False)
        with pytest.raises(HTTPException) as exc:await ready()
        assert exc.value.status_code==503
        monkeypatch.setattr(settings,"five_sparks153_enabled",True)
        # Real migration runner may not simply rewind the revision marker now.
        result=subprocess.run([sys.executable,"-m","alembic","downgrade","0004_bestiary084"],cwd=Path(__file__).resolve().parents[1],env=os.environ.copy(),capture_output=True,text=True,timeout=40)
        assert result.returncode!=0 and "saved 0.9.0 progress remains" in result.stderr
        async with engine.begin() as conn:
            assert await conn.scalar(text("SELECT version_num FROM public.alembic_version"))=="0005_fate201"
            assert await conn.scalar(text("SELECT EXISTS(SELECT 1 FROM public.shron_fate201_run WHERE character_id=:cid)"),{"cid":cid})
    finally:await engine.dispose()


@pytest.mark.asyncio
async def test_admission_only_drain_preserves_mechanics_captive_and_oath(monkeypatch):
    """Native signed dev HTTP: only admission flag toggles, not master effects."""
    from httpx import AsyncClient,ASGITransport
    from app.main import app
    from app.domains.world import fate199, xp203
    from app.domains.combat import fate201_magic
    from app.models.game import CharacterStatus
    from .test_fate203_recovery_transport import actor, call, capture, choose, command
    from app.core.database import AsyncSessionLocal
    from app.domains.world import life153
    import json,time
    u=urlsplit(settings.database_url)
    assert u.hostname in {"127.0.0.1","localhost"} and u.path=="/shron_candidate211_release" and not u.query
    assert settings.app_env=="development" and not settings.bot_token
    monkeypatch.setattr(settings,"enable_fate201",True)
    monkeypatch.setattr(settings,"enable_fate209",True)
    monkeypatch.setattr(settings,"enable_fate201_new_tales",True)
    monkeypatch.setattr(settings,"enable_fate210_last_ferry",False)
    monkeypatch.setattr(settings,"fate201_secret","local-211-closed-test-stable-secret-0000")
    monkeypatch.setattr(settings,"five_sparks153_enabled",True)
    monkeypatch.setattr(settings,"enable_decision_memory196",True)
    await game_data_manager.reload(trigger="test211-admission")
    try:
        async with AsyncClient(transport=ASGITransport(app=app),base_url="http://test") as c:
            passive,h_new=await actor(c,AsyncSessionLocal)
            captive,h_captive=await actor(c,AsyncSessionLocal,gear=True)
            ferry,h_ferry=await actor(c,AsyncSessionLocal)
            active,h_active=await actor(c,AsyncSessionLocal)
            async with AsyncSessionLocal() as db:
                for cid in (passive,ferry,active):
                    char=await db.get(Character,cid)
                    char.narrative={**char.narrative,"road_count":20}
                    char.skills={**char.skills,"fate090":{"schema":2,"rules_version":fate201.VERSION,"xp":fate199.THRESHOLDS[24],"allocated":{s:8 for s in fate199.STATS},"milestones":[]}}
                await db.commit()
            # Native captive stage-less ending, actual preserved item UUIDs.
            held,held_body=await capture(c,h_captive)
            assert held["active"] and held["canStart"]
            v=await call(c,h_ferry,"/v201/tale?story="+fate201.FERRY)
            v,_=await command(c,h_ferry,v,"start",story=fate201.FERRY)
            route=json.loads((Path(__file__).resolve().parents[2]/"docs/SHRON_209_A_DIRECTED_ROUTES.json").read_text())["routes"]["END_209_22"]["route"]
            for row in route:
                v,_=await choose(c,h_ferry,v,row["choice"])
            assert v["ending"]["id"]=="END_209_22" and any(r["code"]=="dead_grip" for r in v["curses"])
            existing=await call(c,h_active,"/v201/tale?story="+fate201.FERRY)
            existing,startbody=await command(c,h_active,existing,"start",story=fate201.FERRY)
            # Toggle only the administrative entry flag, leave mechanics on.
            monkeypatch.setattr(settings,"enable_fate201_new_tales",False)
            assert fate201.enabled() and fate201.ferry_enabled()
            assert not fate201.new_tales_enabled() and not fate201.new_tales_enabled(fate201.FERRY)
            h=await health_check();assert h["fate201"] and h["fate209"] and not h["fate201NewTales"] and not h["fate209NewTales"]
            for story in (fate201.STORY,fate201.FERRY):
                fresh=await call(c,h_new,"/v201/tale?story="+story);assert not fresh["canStart"]
                await call(c,h_new,"/v201/tale/start",{"revision":fresh["revision"],"operation":str(uuid.uuid4()),"story":story},expect=404)
            assert await call(c,h_active,"/v201/tale/start",startbody)==existing
            # Existing real story decision remains accepted, with stable replay.
            v1,b1=await choose(c,h_active,existing,"V3_S01_4")
            assert await call(c,h_active,"/v201/tale/choice",b1)==v1 and v1["active"]
            # Existing XP path remains enabled. Native boss magic uses master,
            # which is unchanged, and is still pinned for new active battle.
            async with AsyncSessionLocal() as db:
                char=await db.get(Character,active,with_for_update=True)
                xp=await xp203.award(db,char,"boss","test211_keeper")
                assert xp>0;await db.commit()
            battle={"status":"active","revision":0,"gearKit":{"weapon":"test"}};fate201_magic.pin_battle(battle,fate201.enabled());assert battle[fate201_magic.FLAG]==1
            # Stage-less captive cannot be stranded by the entry-only drain.
            held_after,_=await command(c,h_captive,held,"start")
            assert held_after["active"] and held_after["stage"]
            # Oath created by the actual previous END_209_22, narrow recovery
            # even though global mechanics are still on.
            v=await call(c,h_ferry,"/v201/tale?story="+fate201.FERRY);assert v["canStart"]
            old_profile=await call(c,h_ferry,"/v201/character")
            v,_=await command(c,h_ferry,v,"start",story=fate201.FERRY)
            assert [x["id"].split(":")[-1] for x in v["stage"]["choices"]]==["V3_S01_6"]
            v,_=await choose(c,h_ferry,v,"V3_S01_6")
            v,_=await choose(c,h_ferry,v,"V3_S21_4")
            v,_=await choose(c,h_ferry,v,"C210_R01_A")
            assert not any(x["code"]=="dead_grip" for x in v["curses"]) and not v["active"] and not v["canStart"]
            assert (await call(c,h_ferry,"/v201/character"))["xp"]==old_profile["xp"]
    finally:await engine.dispose()
