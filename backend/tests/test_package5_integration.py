from __future__ import annotations
import hashlib
import hmac
import json
import os
import asyncio
from datetime import datetime, timedelta, timezone
import time
import urllib.parse
import uuid
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from app.core.config import settings
from app.core.database import get_db
from app.models.game import Character
from sqlalchemy import update, select
from app.core.game_data import game_data_manager
from app.main import app
def _build_signed_init_data(tg_id: int, first_name: str, bot_token: str) -> str:
    user_json = json.dumps({"id": tg_id, "first_name": first_name}, separators=(",", ":"))
    params = {
        "auth_date": str(int(time.time())),
        "query_id": "AAHdF6IQAAAAAN0XohDhrOrc",
        "user": user_json,
    }
    data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(params.items()))
    secret_key = hmac.new(b"WebAppData", bot_token.encode("utf-8"), hashlib.sha256).digest()
    signature = hmac.new(
        secret_key, data_check_string.encode("utf-8"), hashlib.sha256
    ).hexdigest()
    params["hash"] = signature
    return urllib.parse.urlencode(params)
@pytest.fixture()
def fresh_hut_per_test(monkeypatch):
    """Use a real native hut allocation, scoped to this test's actors.

    The native auth intentionally shares huts across accounts. In combined QA
    suites that made a previous warm-hearth fixture leak into a later cold
    recovery test. Each opted-in test now starts a new native hut and shares
    it only among its own synthetic characters. No destructive DB cleanup,
    runtime patch, changed production allocator or altered recovery formula.
    """
    from app.domains.hut import service
    from app.models.game import Hut
    original = service._allocate_hut_with_lock
    own = []

    async def isolated(db, max_players):
        import sqlalchemy as sa
        for hid in own:
            found = await db.get(Hut, hid)
            if found is None:
                continue
            count = await db.scalar(sa.select(sa.func.count(Character.id)).where(Character.hut_id == hid))
            if int(count or 0) < max_players:
                return found
        # Native constructor, with no eligible previous hut. Auth still holds
        # the same transaction advisory lock; only pytest allocation is scoped.
        found = await original(db, 0)
        own.append(found.id)
        return found

    monkeypatch.setattr(service, '_allocate_hut_with_lock', isolated)

@pytest.fixture()
async def test_client(monkeypatch):
    url = os.getenv("SHRON_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Укажите SHRON_TEST_DATABASE_URL для отдельной тестовой базы PostgreSQL с миграциями")
    engine = create_async_engine(settings.use_async_postgres_driver(url))
    sessions = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    monkeypatch.setattr("app.domains.narrative.handlers.AsyncSessionLocal", sessions)
    async def override_get_db():
        async with sessions() as session:
            yield session
    app.dependency_overrides[get_db] = override_get_db
    await game_data_manager.reload(trigger="pytest")
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
            yield client, sessions
    finally:
        app.dependency_overrides.clear()
        await engine.dispose()


@pytest.mark.asyncio
async def test_telegram_auth_signature_and_persistence(test_client, monkeypatch) -> None:
    test_client, _ = test_client
    tg_id = uuid.uuid4().int % 2**52
    monkeypatch.setattr(settings, "bot_token", "123456:TEST_BOT_TOKEN")
    monkeypatch.setattr(settings, "app_env", "production")
    # 1. Поддельный initData должен быть отклонён
    bad_res = await test_client.post(
        "/auth/telegram",
        json={"init_data": "auth_date=1700000000&user=%7B%22id%22%3A777%7D&hash=deadbeef"},
    )
    assert bad_res.status_code in (401, 403)
    # 2. Валидный подписанный initData создаёт игрока и избу
    signed = _build_signed_init_data(tg_id, "Добрыня", "123456:TEST_BOT_TOKEN")
    ok_res = await test_client.post("/auth/telegram", json={"init_data": signed})
    assert ok_res.status_code == 200
    body = ok_res.json()
    token = body["access_token"]
    assert body["snapshot"]["me"]["name"] == "Добрыня"
    assert body["snapshot"]["me"]["onboarding_step"] == 0
    # 3. Повторный вход того же игрока восстанавливает сохранённое состояние, а не создаёт дубль
    second_res = await test_client.post("/auth/telegram", json={"init_data": signed})
    assert second_res.status_code == 200
    assert second_res.json()["snapshot"]["me"]["id"] == body["snapshot"]["me"]["id"]
    snap_res = await test_client.get(
        "/hut/snapshot", headers={"Authorization": f"Bearer {token}"}
    )
    assert snap_res.status_code == 200
@pytest.mark.asyncio
async def test_anti_duplication_and_onboarding_flow(test_client, monkeypatch) -> None:
    test_client, sessions = test_client
    monkeypatch.setattr(settings, "app_env", "development")
    auth = await test_client.post(
        "/auth/telegram",
        json={"init_data": "", "dev_tg_id": uuid.uuid4().int % 2**52, "dev_name": "Ратибор"},
    )
    assert auth.status_code == 200
    headers = {"Authorization": f"Bearer {auth.json()['access_token']}"}
    # Шаг 0 -> 1: Растопка печи снимает Озноб и начисляет черту характера
    stove_1 = await test_client.post(
        "/hut/onboarding/stoke-stove", json={"choice": "DARING"}, headers=headers
    )
    assert stove_1.status_code == 200
    me_after_stove = stove_1.json()["snapshot"]["me"]
    assert me_after_stove["has_chill"] is False
    assert me_after_stove["onboarding_step"] == 1
    daring_before = me_after_stove["traits"]["DARING"]
    # Повторная растопка печи не должна повторно продвигать шаг или накручивать черту
    stove_dup = await test_client.post(
        "/hut/onboarding/stoke-stove", json={"choice": "DARING"}, headers=headers
    )
    assert stove_dup.status_code in (400, 409)
    snap_check = await test_client.get("/hut/snapshot", headers=headers)
    assert snap_check.json()["me"]["traits"]["DARING"] == daring_before
    # Попытка забрать награду за разведку до старта разведки должна блокироваться
    early_claim = await test_client.post("/hut/onboarding/claim-scout", headers=headers)
    assert early_claim.status_code in (400, 409)

    assert daring_before == 1
    assert (await test_client.post("/hut/onboarding/start-scout", headers=headers)).status_code == 200
    assert (await test_client.post("/hut/onboarding/claim-scout", headers=headers)).status_code == 400
    async with sessions() as session:
        await session.execute(update(Character).where(
            Character.id == uuid.UUID(me_after_stove["id"])
        ).values(expedition_ends_at=datetime.now(timezone.utc) - timedelta(seconds=1)))
        await session.commit()
    claims = await asyncio.gather(*[
        test_client.post("/hut/onboarding/claim-scout", headers=headers) for _ in range(2)
    ])
    assert sorted(r.status_code for r in claims) == [200, 400]
    assert (await test_client.post("/hut/onboarding/unlock-hatch", headers=headers)).json()["snapshot"]["me"]["onboarding_step"] == 3
    crafts = await asyncio.gather(*[
        test_client.post("/hut/onboarding/first-craft", headers=headers) for _ in range(2)
    ])
    assert sorted(r.status_code for r in crafts) == [200, 409]
    crafted = next(r.json() for r in crafts if r.status_code == 200)
    assert crafted["result"]["item"]["template_code"] == "knotted_cudgel"
    assert crafted["snapshot"]["me"]["onboarding_step"] == 4
    contribution = await test_client.post("/hut/onboarding/contribute", headers=headers, json={"target": "DOOR"})
    assert contribution.status_code == 200
    assert contribution.json()["snapshot"]["me"]["onboarding_step"] == 5
    assert (await test_client.post("/hut/onboarding/start-scout", headers=headers)).status_code == 400


@pytest.mark.asyncio
async def test_last_hearth(test_client, monkeypatch):
    client, _ = test_client
    monkeypatch.setattr(settings, "app_env", "development")
    auth = await client.post("/auth/telegram", json={"dev_tg_id": uuid.uuid4().int % 2**50})
    headers = {"Authorization": "Bearer " + auth.json()["access_token"]}
    assert (await client.get("/v030/snapshot")).status_code in (401, 403)
    async def send(action, revision):
        return await client.post("/v030/command", headers=headers,
                                 json=dict(action=action, revision=revision, name="Арина"))
    assert (await send("first_night_survived", 0)).status_code == 400
    for rev in range(45):
        state = (await client.get("/v030/snapshot", headers=headers)).json()
        if state["done"]:
            break
        assert state["revision"] == rev
        if state["edge"]:
            e=state["edge"]
            action="strike" if e.get("enemy") else "fight_shishiga_for_key" if e["event"] else "home" if e["key"] else "starosta_cart"
        elif "presets" in state:
            action = "preset_f_scout_0"
        elif "dialogue" in state:
            action = state["dialogue"]["choices"][0]["id"]
        else:
            action = state["action"]
        if rev == 1:
            assert (await send("stove_lit", rev)).status_code == 409
        replies = await asyncio.gather(send(action, rev), send(action, rev))
        for response in replies:
            assert response.status_code == 200, response.text
            assert response.json()["revision"] == rev + 1
    assert state["done"] and len([e for e in state["journal"] if e["type"] == "STAGE_COMPLETED"]) == 8
    me = (await client.get("/hut/snapshot", headers=headers)).json()["me"]
    assert me["name"] == "Арина" and me["onboarding_step"] == 5
    assert len([i for i in me["inventory"] if i["template_code"] == "knotted_cudgel"]) == 1


@pytest.mark.asyncio
async def test_returning_player_keeps_progress(test_client, monkeypatch):
    client, _ = test_client
    monkeypatch.setattr(settings, "app_env", "development")
    auth = await client.post("/auth/telegram", json={"dev_tg_id": uuid.uuid4().int % 2**50})
    headers = {"Authorization": "Bearer " + auth.json()["access_token"]}
    before = (await client.post("/hut/onboarding/stoke-stove", headers=headers,
                                json={"choice":"DARING"})).json()["snapshot"]["me"]
    for _ in range(45):
        st = (await client.get("/v030/snapshot", headers=headers)).json()
        if st["done"]:
            break
        action = st.get("action") or st.get("edge") or st["dialogue"]["choices"][0]["id"]
        if st["edge"]:
            e=st["edge"]
            action="snatch_key_and_slip" if e["event"] else "home" if e["key"] else "starosta_cart"
        response = await client.post("/v030/command", headers=headers,
                                     json=dict(revision=st["revision"], action=action))
        assert response.status_code == 200
    assert st["done"]
    after = (await client.get("/hut/snapshot", headers=headers)).json()["me"]
    for field in ("name","onboarding_step","unlocked_recipes"):
        assert before[field] == after[field]


@pytest.mark.asyncio
async def test_workshop_duplicate_and_repair(test_client,monkeypatch):
    from app.models.game import Item,ItemCategory,HutRoom
    client,sessions=test_client
    monkeypatch.setattr(settings,"app_env","development")
    a=(await client.post("/auth/telegram",json={"dev_tg_id":uuid.uuid4().int%2**51})).json()
    headers={"Authorization":"Bearer "+a["access_token"]}
    async with sessions() as db:
        char=await db.get(Character,uuid.UUID(a["snapshot"]["me"]["id"]))
        char.onboarding_step=5
        room=await db.scalar(select(HutRoom).where(HutRoom.hut_id==char.hut_id,HutRoom.room_code=="cellar_1"))
        room.is_unlocked=True
        body={}
        for slot,code in [("base","dry_branch"),("binding","bast")]:
            item=await db.scalar(select(Item).where(Item.owner_char_id==char.id,Item.template_code==code))
            if not item:
                item=Item(owner_char_id=char.id,hut_id=char.hut_id,category=ItemCategory.RESOURCE,template_code=code)
                db.add(item)
            item.quantity=4
            await db.flush()
            body[slot+"_item_id"]=str(item.id)
        await db.commit()
    book=(await client.get("/crafting/book",headers=headers)).json()
    assert len(book["catalog"]) == 29
    assert len({r["code"] for r in book["catalog"]}) == 25
    assert len(book["jobs"]) == 7
    body["version"]=book["inventory_version"]
    async def twice(path,payload):
        replies=await asyncio.gather(*[client.post("/crafting/"+path,headers=headers,json=payload) for _ in range(2)])
        assert sorted(r.status_code for r in replies)==[200,404 if path=="salvage" else 409]
        return next(r.json() for r in replies if r.status_code==200)
    made=await twice("craft",body)
    key=made["result"]["item"]["id"]
    refreshed=(await client.get("/crafting/book", headers=headers)).json()
    assert next(j for j in refreshed["jobs"] if j["id"]=="carpenter")["xp"]==4
    for equip in (True,False):
        response=await client.post("/crafting/equip",headers=headers,json=dict(item_id=key,equip=equip))
        assert response.status_code==200
        assert response.json()["result"]["equipped_slot"] == ("MAIN_HAND" if equip else None)
    async with sessions() as db:
        item=await db.get(Item,uuid.UUID(key))
        item.durability=1
        await db.commit()
    await twice("maintain",dict(item_id=key))
    await twice("salvage",dict(item_id=key))


@pytest.mark.asyncio
async def test_communal_deposit_and_old_resident(test_client,monkeypatch):
    from app.models.game import Item,ItemCategory
    client,sessions=test_client
    monkeypatch.setattr(settings,"app_env","development")
    a=(await client.post("/auth/telegram",json={"dev_tg_id":uuid.uuid4().int%2**51})).json()
    headers={"Authorization":"Bearer "+a["access_token"]}
    async with sessions() as db:
        char=await db.get(Character,uuid.UUID(a["snapshot"]["me"]["id"]))
        char.onboarding_step=5
        db.add(Item(owner_char_id=char.id,hut_id=char.hut_id,category=ItemCategory.RESOURCE,template_code="dry_branch",quantity=3))
        await db.commit()
    old=a["snapshot"]["hut"]
    body={"code":"dry_branch","revision":old["world_flags"].get("community_rev",0)}
    results=await asyncio.gather(*[client.post("/hut/community",headers=headers,json=body) for _ in range(2)])
    assert sorted(r.status_code for r in results)==[200,409]
    house=next(r.json()["snapshot"]["hut"] for r in results if r.status_code==200)
    assert house["shared_storage"]["dry_branch"]==old["shared_storage"].get("dry_branch",0)+1
    for rev,action in enumerate(["depart","home"]):
        state=(await client.post("/v030/command",headers=headers,json={"revision":rev,"action":action})).json()
        assert state["done"] and state["revision"]==rev+1

    assert (await client.post("/v030/command",headers=headers,json={"revision":2,"action":"walk","goal":[40,50]})).status_code==409
    from app.domains.world.navigation_030 import LIVING_IZBA_NAVMESH
    chest_footprint=[329,613]
    assert not LIVING_IZBA_NAVMESH.is_point_walkable(tuple(chest_footprint))
    assert (await client.post("/v030/command",headers=headers,json={"revision":2,"action":"walk","goal":chest_footprint})).status_code==409

    # E2 moved the chest toward the rear wall, deliberately clearing this
    # previously blocked aisle. Keep testing the authoritative walk, not a detour.
    goal=[385,620]
    assert LIVING_IZBA_NAVMESH.is_point_walkable(tuple(goal))
    result=await client.post("/v030/command",headers=headers,json={"revision":2,"action":"walk","goal":goal})
    assert result.status_code==200
    path=result.json()["route"]
    assert len(path)>=2 and path[-1]==goal
    assert all(LIVING_IZBA_NAVMESH.segment_clear(tuple(a),tuple(b)) for a,b in zip(path,path[1:]))
    assert (await client.get("/v030/snapshot",headers=headers)).json()["position"]==goal
    import math
    await asyncio.sleep(sum(math.dist(x,y) for x,y in zip(path,path[1:]))*.0035+.01)
    deposit={"code":"dry_branch","revision":house["world_flags"]["community_rev"]}
    house=(await client.post("/hut/community",headers=headers,json=deposit)).json()["snapshot"]["hut"]
    for code,phase in [("fuel","prepared"), ("ignite","burning")]:
        change={"code":code,"revision":house["world_flags"]["community_rev"]}
        replies=await asyncio.gather(*(client.post("/hut/community",headers=headers,json=change) for _ in range(2)))
        assert sorted(r.status_code for r in replies)==[200,409]
        house=next(r.json()["snapshot"]["hut"] for r in replies if r.status_code==200)
        assert house["hearth"]["state"]==phase
        assert house["shared_storage"]["dry_branch"]==old["shared_storage"].get("dry_branch",0)
    import time
    async with sessions() as db:
        char=await db.get(Character,uuid.UUID(a["snapshot"]["me"]["id"]))
        char.hp=char.stamina=45
        char.narrative={**char.narrative,"rest":int(time.time())-70,"rest_s":0,"rest_h":0}
        await db.commit()
    body={"revision":3,"action":"bed_open"}
    replies=await asyncio.gather(*(client.post("/v030/command",headers=headers,json=body) for _ in range(2)))
    assert all(r.json()["revision"]==4 for r in replies)
    walked=next(r.json() for r in replies if r.json().get("arrived")=="bed_open")
    assert sum(r.json().get("arrived")=="bed_open" for r in replies)==1
    assert walked["position"]==[218,805]
    before=(await client.get("/hut/snapshot",headers=headers)).json()["me"]
    # 207 settles the already elapsed 70 seconds on opening the bed,
    # exactly once across both clients. No extra grant from merely opening.
    assert before["hp"]==47 and before["stamina"]==52
    await asyncio.sleep(sum(math.dist(x,y) for x,y in zip(walked["route"],walked["route"][1:]))*.0035+.02)
    # Model 30 more real seconds at rest instead of relying on wall-clock CI speed.
    async with sessions() as db:
        char=await db.get(Character,uuid.UUID(a["snapshot"]["me"]["id"]))
        char.narrative={**char.narrative,"rest":int(time.time())-30,"rest_s":0,"rest_h":0}
        await db.commit()
    rested=await client.post("/v030/command",headers=headers,json={"revision":4,"action":"rest"})
    assert rested.status_code==200
    after=(await client.get("/hut/snapshot",headers=headers)).json()["me"]
    assert after["hp"]==before["hp"]+1 and after["stamina"]==before["stamina"]+3


@pytest.mark.asyncio
async def test_road_resume_and_duplicates(test_client,monkeypatch):
    from app.domains.world import expedition
    from app.models.game import Item,ItemCategory
    client,sessions=test_client
    monkeypatch.setattr(settings,"app_env","development")
    auth=(await client.post("/auth/telegram",json={"dev_tg_id":uuid.uuid4().int%2**51})).json()
    headers={"Authorization":"Bearer "+auth["access_token"]}
    async with sessions() as db:
        char=await db.get(Character,uuid.UUID(auth["snapshot"]["me"]["id"]))
        char.onboarding_step=5
        char.hp=40
        char.stamina=80
        db.add(Item(owner_char_id=char.id,hut_id=char.hut_id,category=ItemCategory.CONSUMABLE,
                    template_code="field_wrap",quantity=1,genetics={"stats":{"heal":12}}))
        await db.commit()

    async def post(rev,action):
        return await client.post("/v030/command",headers=headers,json={"revision":rev,"action":action})

    async def twice(rev,action):
        a,b=await asyncio.gather(post(rev,action),post(rev,action))
        assert a.status_code==b.status_code==200,(a.text,b.text)
        assert a.json()["revision"]==b.json()["revision"]==rev+1
        return a.json()

    assert (await post(0,"depart:road:7:0")).status_code==409
    state=await twice(0,"depart:road:0:0")
    item=state["edge"]["supplies"][0]["id"]
    state=await twice(1,"use:"+item)
    assert state["edge"]["hp"]==52 and not state["edge"]["supplies"]
    assert (await post(2,"use:"+item)).status_code==409
    assert (await post(2,"path:7")).status_code==409
    monkeypatch.setattr(expedition.random,"random",lambda:0.99)
    state=await twice(2,"path:0")
    restored=(await client.get("/v030/snapshot",headers=headers)).json()
    assert restored["edge"]==state["edge"]
    assert "probability" not in str(restored["edge"])
    assert (await post(3,"forged")).status_code==409
    choice=next(c for c in state["edge"]["event"]["choices"] if not c["supplies"])
    state=await twice(3,choice["id"])
    assert state["edge"]["solved"]==1
    state=await twice(4,"home")
    assert not state["edge"] and state["roads"]["completed"]==0

    state=await twice(5,"depart:road:0:0")
    for rev in (6,8,10):
        state=await twice(rev,"path:0")
        choice=next(c for c in state["edge"]["event"]["choices"] if not c["supplies"])
        state=await twice(rev+1,choice["id"])
    assert state["edge"]["complete"] and not state["edge"]["paths"]
    assert (await post(12,"path:0")).status_code==409
    state=await twice(12,"home")
    assert state["roads"]["completed"]==1 and not state["roads"]["regions"][1]["lock"]

    # Same returning traveller. Force one night in this test database only.
    from app.domains.combat.service import resolve_siege_wave_for_hut
    from app.models.game import Hut, HutPhase, NightDuty
    hero_id=uuid.UUID(auth["snapshot"]["me"]["id"])
    async with sessions() as db:
        hero=await db.get(Character,hero_id)
        hut=await db.get(Hut,hero.hut_id)
        hut_id=hut.id
        before=(hut.phase,hut.day_number)
        hut.phase=HutPhase.NIGHT
        hut.day_number+=50
        hero.night_duty=NightDuty.DOOR_TRAPS
        await db.commit()
    async with sessions() as db:
        first=await resolve_siege_wave_for_hut(db,hut_id,3)
        assert first["wave_hour_msk"]==3
    async with sessions() as db:
        assert (await resolve_siege_wave_for_hut(db,hut_id,3))["skipped"]
        hut=await db.get(Hut,hut_id)
        assert "03:00" in hut.world_flags["chronicle"][0]
        assert len(hut.world_flags["chronicle"])<=12
        hero=await db.get(Character,hero_id)
        assert hero.narrative["road_count"]==1 and not hero.narrative["edge"]
        hut.phase,hut.day_number=before
        await db.commit()
    resumed=(await client.get("/v030/snapshot",headers=headers)).json()
    assert resumed["roads"]["completed"]==1 and resumed["revision"]==state["revision"]


@pytest.mark.asyncio
async def test_shelter_choice_atomic(test_client,monkeypatch):
    from app.domains.hut import service
    from app.models.game import HutPhase
    client,sessions=test_client
    monkeypatch.setattr(settings,"app_env","development")
    auth=(await client.post("/auth/telegram",json={"dev_tg_id":uuid.uuid4().int%2**51})).json()
    headers={"Authorization":"Bearer "+auth["access_token"]}
    async with sessions() as db:
        char=await db.get(Character,uuid.UUID(auth["snapshot"]["me"]["id"]))
        char.onboarding_step=5
        char.narrative={"resident":True,"revision":9,"road_turn":4}
        await db.commit()
    monkeypatch.setattr(service,"compute_msk_cycle",lambda:(HutPhase.DAY,1))
    async def snapshot():
        return (await client.get("/v030/snapshot",headers=headers)).json()
    home=(await snapshot())["roads"]["home"]
    assert home and "probability" not in str(home)
    action=home[0]["choices"][0]["id"]
    async def send(rev):
        return await client.post("/v030/command",headers=headers,json={"revision":rev,"action":action})
    results=await asyncio.gather(send(9),send(9))
    assert all(r.status_code==200 and r.json()["revision"]==10 for r in results)
    assert (await send(10)).status_code==409
    assert (await snapshot())["roads"]["last"]


@pytest.mark.asyncio
async def test_atomic_final_and_isolation(test_client,monkeypatch):
    from app.domains.hut import service
    from app.domains.world import saga
    from app.models.game import HutPhase
    client,sessions=test_client
    monkeypatch.setattr(settings,"app_env","development")
    auths=[(await client.post("/auth/telegram",json={"dev_tg_id":uuid.uuid4().int%2**51})).json() for _ in range(2)]
    chain=list(saga.chains.values())[-1]
    scene=saga.scenes[chain["stages"][-1]["event_ref"]]
    ending=next(f for f in saga.endings.values() if f["trigger_event"]==scene["id"])
    params={"revision":44,"resident":True,"road_turn":20,"road_flags":ending["required_flags"],
            "fate":{"progress":{chain["id"]:[len(chain["stages"])-1,0]}}}
    async with sessions() as db:
        for a in auths:
            hero=await db.get(Character,uuid.UUID(a["snapshot"]["me"]["id"]))
            hero.onboarding_step=5
            hero.narrative=params
        await db.commit()
    phase=HutPhase.DAY if "day" in scene["spawn_conditions"]["time_of_day"] else HutPhase.NIGHT
    monkeypatch.setattr(service,"compute_msk_cycle",lambda:(phase,1))
    headers=[{"Authorization":"Bearer "+a["access_token"]} for a in auths]
    action="tale:"+scene["id"]+":"+ending["trigger_choice"]
    async def send(revision):
        return await client.post("/v030/command",headers=headers[0],json=dict(action=action,revision=revision))
    replies=await asyncio.gather(send(44),send(44))
    assert all(r.status_code==200 and r.json()["roads"]["finished"]==[ending["title"]] for r in replies)
    assert (await send(45)).status_code==409
    assert not (await client.get("/v030/snapshot",headers=headers[1])).json()["roads"]["finished"]
    async with sessions() as db:
        hero=await db.get(Character,uuid.UUID(auths[0]["snapshot"]["me"]["id"]))
        assert len(hero.narrative["fate"]["effects"])==len(ending["mods"])
        assert sum(ending["title"] in e.get("text","") for e in hero.biography_log)==1


@pytest.mark.asyncio
async def test_public_bench_personal_cost_and_rest(test_client,monkeypatch):
    from app.models.game import Item, ItemCategory, Hut
    client,sessions=test_client
    monkeypatch.setattr(settings,"app_env","development")
    players=[(await client.post("/auth/telegram",json={"dev_tg_id":uuid.uuid4().int%2**51})).json() for _ in range(2)]
    ids=[uuid.UUID(p["snapshot"]["me"]["id"]) for p in players]
    async with sessions() as db:
        a,b=[await db.get(Character,i) for i in ids]
        b.hut_id=a.hut_id
        for char in (a,b):
            char.onboarding_step=5
            char.stamina=1
        hut=await db.get(Hut,a.hut_id)
        rev=hut.world_flags.get("community_rev",0)
        stock=dict(hut.shared_storage)
        db.add(Item(owner_char_id=a.id,hut_id=a.hut_id,category=ItemCategory.RESOURCE,template_code="dry_branch",quantity=4))
        await db.commit()
    async def call(i,code,r):
        return await client.post("/hut/community",headers={"Authorization":"Bearer "+players[i]["access_token"]},
                                 json={"code":code,"revision":r})
    assert (await call(1,"rest_bench",rev)).status_code==409
    for k in range(3):
        rs=await asyncio.gather(*(call(0,"build_bench",rev+k) for _ in range(2)))
        assert sorted(r.status_code for r in rs)==[200,409]
    assert (await call(0,"build_bench",rev+3)).status_code==409
    assert (await call(1,"rest_bench",rev+3)).status_code==200
    assert (await call(1,"rest_bench",rev+4)).status_code==409
    async with sessions() as db:
        a,b=[await db.get(Character,i) for i in ids]
        hut=await db.get(Hut,a.hut_id)
        assert (a.stamina,b.stamina)==(1,16)
        assert hut.shared_storage==stock and hut.world_flags["gifts"][str(a.id)]==3
        assert len(hut.world_flags["chronicle"])<=12
        assert "bench_day" not in (a.narrative or {})


async def test_living_room_051(test_client, monkeypatch):
    """Ten independent ASGI WebSockets and a stranger, using the test database only."""
    from app.domains.hut.service import _allocate_hut_with_lock
    from app.domains.hut.hearth import COST
    from app.models.game import HutRoom, Hut
    from app.ws.manager import ws_manager

    client, sessions = test_client
    monkeypatch.setattr(settings, "app_env", "development")
    monkeypatch.setattr("app.api.ws_hut.AsyncSessionLocal", sessions)
    players = [(await client.post("/auth/telegram", json={"dev_tg_id": uuid.uuid4().int % 2**51})).json()
               for _ in range(11)]
    ids = [uuid.UUID(p["snapshot"]["me"]["id"]) for p in players]
    async with sessions() as db:
        hut = await _allocate_hut_with_lock(db, 0)
        hid = hut.id
        hut.shared_storage = {"dry_branch": COST}
        for uid in ids[:10]:
            c = await db.get(Character, uid)
            c.hut_id, c.onboarding_step = hid, 5
            c.narrative = {"resident": True, "position": [185,765], "revision": 0}
            c.pos_x,c.pos_y = 185/540,765/960
        room = await db.scalar(select(HutRoom).where(HutRoom.hut_id == hid, HutRoom.room_code=="cellar_1"))
        room.is_unlocked = True
        await db.commit()

    def auth(i):
        return {"Authorization":"Bearer "+players[i]["access_token"]}

    async def post(i, path, **payload):
        return await client.post(path, headers=auth(i), json=payload)

    tasks = []
    async def connect(i):
        inbound, outbound = asyncio.Queue(), asyncio.Queue()
        await inbound.put({"type":"websocket.connect"})
        scope = dict(type="websocket", path=f"/ws/hut/{hid}", headers=[], query_string=b"",
                     scheme="ws", subprotocols=["shron",players[i]["access_token"]])
        task = asyncio.create_task(app(scope, inbound.get, outbound.put))
        tasks.append((task,inbound))
        async def read(kind):
            async with asyncio.timeout(4):
                while True:
                    event = await outbound.get()
                    if event["type"] != "websocket.send":
                        assert event["type"] == kind
                        return event
                    msg = json.loads(event["text"])
                    if msg["type"] == kind:
                        return msg["payload"]
        return read

    path = f"/hut/{hid}/talk"
    try:
        stranger = await connect(10)
        assert (await stranger("websocket.close"))["code"] == 4403
        assert (await post(10,path,id=str(uuid.uuid4()),text="test")).status_code == 403
        readers = []
        for i in range(10):
            read = await connect(i)
            await read("websocket.accept")
            snap = await read("HUT_SNAPSHOT")
            assert sum(r["is_online"] for r in snap["residents"]) == i+1
            assert (await read("LETTERS"))["lines"] == []
            readers.append(read)
        a,b = readers[:2]
        assert (await post(0,"/v030/command",action="walk",revision=0,goal=[0,0])).status_code==409
        move = await post(0,"/v030/command",action="stove",revision=0)
        assert move.status_code==200
        delta = await b("WALK")
        assert delta["id"]==str(ids[0]) and delta["path"]==move.json()["route"]
        assert 0<delta["ms"]<3000 and len(json.dumps(delta).encode())<512
        assert (await post(0,"/v030/command",action="down",revision=1)).status_code==409
        await asyncio.sleep(delta["ms"]/1000)
        race = await asyncio.gather(*(post(i,"/hut/community",code="fuel",revision=0) for i in (0,1)))
        assert sorted(r.status_code for r in race)==[200,409]
        assert (await post(0,"/hut/community",code="ignite",revision=1)).status_code==200
        event = await b("ACTIVITY")
        if event["action"]=="fuel":
            event=await b("ACTIVITY")
        assert event["action"]=="ignite"
        assert (await post(0,"/v030/command",action="down",revision=1)).status_code==200
        assert (await b("WALK"))["room"]=="cellar_1"
        key=str(uuid.uuid4())
        assert (await post(0,path,id=key,text="Привет",sender=str(ids[1]))).status_code==422
        for _ in range(2):
            assert (await post(0,path,id=key,text="Привет")).status_code==200
        assert (await b("LETTER"))["sender"]==str(ids[0])
        assert (await post(0,path,id=str(uuid.uuid4()),text="Привет")).status_code==429
        assert (await post(1,path,id=str(uuid.uuid4()),text="Слышу")).status_code==200
        await a("LETTER")
        assert (await a("LETTER"))["sender"]==str(ids[1])
        assert (await post(1,path,kind="report",id=key)).status_code==200
        task,q=tasks[1]
        await q.put({"type":"websocket.disconnect","code":1000})
        await task
        assert (await b("PLAYER_OFFLINE"))["char_id"]==str(ids[0])
        back=await connect(0)
        await back("websocket.accept")
        snap=await back("HUT_SNAPSHOT")
        assert len(set(await ws_manager.get_online_char_ids(hid)))==10
        assert snap["me"]["room_location"]=="cellar_1"
        assert "_talk" not in snap["hut"]["world_flags"]
        assert [m["text"] for m in (await back("LETTERS"))["lines"]]==["Привет","Слышу"]
        async with sessions() as db:
            assert (await db.get(Hut,hid)).shared_storage["dry_branch"]==0
    finally:
        for task,q in tasks:
            if not task.done():
                await q.put({"type":"websocket.disconnect","code":1000})
        await asyncio.gather(*(task for task,q in tasks))
