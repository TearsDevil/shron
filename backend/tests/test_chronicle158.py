"""Isolated PostgreSQL checks; no migration or credentials for production."""
import asyncio
from uuid import UUID, uuid4

import pytest
from sqlalchemy import text

from app.core.config import settings
from app.core.game_data import game_data_manager
from app.domains.world import chronicle158, coop156
from app.models.game import Character, CharacterGender, Hut, HutRoom
from tests.test_package5_integration import _build_signed_init_data, test_client  # noqa: F401


@pytest.mark.asyncio
async def test_isolated_chronicle_concurrent_projection_and_profile(test_client, monkeypatch):
    client,sessions = test_client
    if not settings.enable_chronicle158:
        pytest.skip("SHR-DEV-158: run on the isolated database provisioned with ops/shron158_chronicle.sql")
    monkeypatch.setattr(settings,"bot_token","123456:LOCAL_TEST_BOT")
    published=[]
    async def indicate(hut,typ,payload):
        assert typ=="chronicle158:update" and not payload
        published.append(hut)
    monkeypatch.setattr(chronicle158.ws_manager,"broadcast_hut",indicate)

    async def identity(tg_name):
        signed=_build_signed_init_data(uuid4().int%2**51,tg_name,settings.bot_token)
        r=await client.post("/auth/telegram",json={"init_data":signed})
        assert r.status_code==200,r.text
        j=r.json()
        return UUID(j["snapshot"]["me"]["id"]),{"Authorization":"Bearer "+j["access_token"]}
    (a,ha),(b,hb),(c,hc)=[await identity(n) for n in ("TelegramA-private","TelegramB-private","TelegramC-private")]
    async with sessions() as db:
        h1,h2=Hut(name="Хроника Топи"),Hut(name="Хроника Кряжа")
        db.add_all([h1,h2]);await db.flush()
        for hut in (h1,h2):
            for room in game_data_manager.current.onboarding.starter_hut.rooms:
                db.add(HutRoom(hut_id=hut.id,room_code=room.room_code,
                               is_unlocked=room.is_unlocked_by_default,stations=dict(room.default_stations)))
        ca,cb,cc=[await db.get(Character,id) for id in (a,b,c)]
        ca.hut_id=cb.hut_id=h1.id
        cc.hut_id=h2.id
        ca.name="Яромир";ca.customization_completed=True;ca.gender=CharacterGender.MALE
        cb.name="Мирослава";cb.customization_completed=True;cb.gender=CharacterGender.FEMALE
        ca.appearance={"preset":"preset_m_hunter_0","ignored":"secret-profile"}
        cb.appearance={"preset":"preset_f_scout_0"}
        ca.biography_log=[{"ts":"old","text":"Личная старая запись"}]
        await db.commit()
        first_hut,second_hut=h1.id,h2.id

    async def write(kind,ids,source,landmark=None):
        async with sessions() as db:
            cs=[await db.get(Character,id) for id in ids]
            done=await chronicle158.record(db,kind,cs,source,landmark=landmark,subject="private-story-spoiler")
            await db.commit()
            return done
    assert (await client.get("/chronicle158")).status_code==401
    old=await client.get("/chronicle158",headers=ha)
    assert old.status_code==200 and old.json()["entries"]==[]
    assert old.json()["startedAt"] and old.json()["headId"]=="0"
    assert (await client.get(f"/chronicle158/profiles/{c}",headers=ha)).status_code==404
    r=await client.get(f"/chronicle158/profiles/{a}",headers=hb)
    assert r.json()=={"id":str(a),"name":"Яромир","gender":"MALE","appearance":{"preset":"preset_m_hunter_0"}}
    private=await client.get(f"/chronicle158/profiles/{c}",headers=hc)
    assert private.json()["name"]=="Выживший" and "Telegram" not in private.text
    assert not await write("victory",[a,c],"wrong-hut")
    # Same action retried, plus another action committed in parallel.
    a1,a2,b1=await asyncio.gather(write("boss",[a,b],"same","boss:story_gatekeeper"),
                                  write("boss",[a,b],"same","boss:story_gatekeeper"),
                                  write("boss",[b],"different","boss:story_gatekeeper"))
    assert [a1,a2,b1].count(True)==2
    assert await write("rescue",[b,a],"rescue-1","rescue")
    assert await write("death",[b],"death-1")
    assert await write("return",[b],"return-1","return")
    assert await write("arrival",[c],"arrival-1")
    async with sessions() as db:
        assert await chronicle158.record(db,"rare",[await db.get(Character,a)],"rollback-trial")
        await db.rollback()
    for i in range(18):
        await write("adventure",[a,b],f"adventure-qa-{i}")
    async def book(headers,params=None):
        res=await client.get("/chronicle158",headers=headers,params=params)
        assert res.status_code==200,res.text
        assert res.headers["cache-control"]=="private, no-store"
        assert not any(x in res.text for x in ("private-story-spoiler","Telegram","secret-profile","story_gatekeeper"))
        return res.json()
    p=await book(ha)
    assert p==await book(hb)
    assert p["hutId"]==str(first_hut) and p["headId"]=="23"
    assert p["nextCursor"] and len(p["entries"])==16
    q=await book(hb,{"before":p["nextCursor"]})
    all_ids=[int(x["id"]) for x in p["entries"]+q["entries"]]
    assert all_ids==list(range(23,0,-1)) and not q["nextCursor"]
    great=await book(ha,{"section":"great"})
    assert sorted(e["kind"] for e in great["entries"])==["boss","rescue","return"]
    assert {e["kind"] for e in (await book(hb,{"section":"fallen"}))["entries"]}=={"death","return"}
    assert (await book(hc))["hutId"]==str(second_hut) and len((await book(hc))["entries"])==1
    adventure=(await book(ha,{"kind":"adventure"}))["entries"]
    assert len({e["text"] for e in adventure[:7]})==7
    await asyncio.sleep(0)
    assert published.count(first_hut)==23 and published.count(second_hut)==1
    async with sessions() as db:
        assert (await db.get(Character,a)).biography_log==[{"ts":"old","text":"Личная старая запись"}]
        # UUID lexical order intentionally conflicts with creation order.
        start=1712345678
        params={"h":first_hut,"a":a,"b":b,"t":start}
        for id,status in [(UUID(int=2**128-1),"declined"),(uuid4(),"left")]:
            await db.execute(text("""
              INSERT INTO public.shron_coop156(id,hut_id,a_id,b_id,story,region,status,created_at,expires_at)
              VALUES (:id,:h,:a,:b,'stub','region',:st,:t,:t)
            """),{**params,"id":id,"st":status})
        await db.commit()
        async def projection(_db,_char,row,_catalogue):
            return row["status"]
        monkeypatch.setattr(coop156,"present",projection)
        assert await coop156.read(db,await db.get(Character,a),{})=="left"
        assert await coop156.read(db,await db.get(Character,b),{})=="left"


def test_public_copy_varieties_and_agreement():
    for gender in ("MALE","FEMALE",""):
        lines = [chronicle158.line(k,i,["Мирослава"],gender)
                 for k in chronicle158.KINDS for i in range(len(chronicle158.LINES[k]))]
        assert len(set(lines))==77
        assert all("{" not in t and "}" not in t for t in lines)
    assert "спасла" in chronicle158.line("rescue",0,["Мирослава","Яромир"],"FEMALE")
