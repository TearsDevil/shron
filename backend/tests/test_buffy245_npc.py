"""Private SHR245: cat projection and authoritative signed interaction receipts."""
import asyncio
import uuid
from copy import deepcopy
from types import SimpleNamespace
import pytest
from sqlalchemy import select
from app.core.config import settings
from app.domains.world import buffy245, life153
from app.models.game import Character, Hut, Item, ItemCategory
from app.domains.hut.service import _add_item_stack
from app.core.game_data import game_data_manager
from tests.test_package5_integration import test_client, fresh_hut_per_test, _build_signed_init_data


@pytest.fixture
def admitted(monkeypatch):
    for name in ("enable_buffy245","enable_road_content232","enable_adventure164","five_sparks153_enabled"):
        monkeypatch.setattr(settings, name, True)


def resident():
    from app.models.game import CharacterStatus
    return SimpleNamespace(
        id=uuid.uuid4(), hut_id=uuid.uuid4(),
        narrative={"resident":True,"roadStories164":{buffy245.MEET:{"endings":["E_first"]}}},
        hp=100, max_hp=100, stamina=100, max_stamina=100,
        room_location="izba", onboarding_step=5, status=CharacterStatus.IDLE, biography_log=[]
    )


def test_personal_ledger_bounded_and_idempotent(admitted):
    original={"unrelated": {"old": True}}
    own=buffy245.adjust(original,2,"first")
    assert original == {"unrelated": {"old": True}}
    assert buffy245.read(own)["trust"]==2
    assert buffy245.adjust(own,2,"first")==own
    own=buffy245.adjust(own,-4,"insult")
    assert buffy245.read(own)["trust"]==-2 and buffy245.read(own)["grudges"]==4
    own=buffy245.adjust(own,1,"peace")
    assert buffy245.read(own)["grudges"]==3
    for i in range(80):
        own=buffy245.adjust(own,1,"play"+str(i))
    assert buffy245.read(own)["trust"]==15
    assert len(buffy245.read(own)["memory"])==40


def test_constellation_clock_and_no_offline_penalty(admitted, monkeypatch):
    a=resident(); b=resident(); b.hut_id=a.hut_id
    hut=SimpleNamespace(id=a.hut_id,world_flags={})
    raw=deepcopy(a.narrative)
    one=buffy245.project(hut,a,stamp=100000)
    two=buffy245.project(hut,b,stamp=100000)
    assert (one["place"],one["activity"])==(two["place"],two["activity"])
    assert one["revision"]==0 and one["nextPlace"]
    # Months away do not decay relationships, drain inventory or write time.
    later=buffy245.project(hut,a,stamp=9000000)
    assert later["relation"]==one["relation"] and a.narrative==raw and not hut.world_flags
    a.narrative={"resident":True}
    assert buffy245.project(hut,a) is None
    a.narrative=raw
    monkeypatch.setattr(settings,"enable_buffy245",False)
    assert buffy245.project(hut,a) is None


@pytest.mark.asyncio
async def test_native_buffy_multi_session_and_spirit(test_client, fresh_hut_per_test, admitted, monkeypatch):
    client,sessions=test_client
    monkeypatch.setattr(settings, "bot_token", "123456:TEST_BOT_TOKEN")
    monkeypatch.setattr(settings, "app_env", "production")
    accounts=[]
    for i in range(2):
        signed=_build_signed_init_data(uuid.uuid4().int % 2**51, f"Испытатель{i}",settings.bot_token)
        r=await client.post("/auth/telegram",json={"init_data":signed})
        assert r.status_code==200,r.text
        accounts.append(r.json())
    ids=[uuid.UUID(a["snapshot"]["me"]["id"]) for a in accounts]
    headers=[{"Authorization":"Bearer "+a["access_token"]} for a in accounts]
    async with sessions() as db:
        for actor in ids:
            c=await db.get(Character,actor)
            c.onboarding_step=5
            c.narrative={"resident":True,"roadStories164":{buffy245.MEET:{"endings":["E_first"]}}}
            await _add_item_stack(db,c,game_data_manager.current,"fresh_fish",ItemCategory.RESOURCE,2)
            await _add_item_stack(db,c,game_data_manager.current,"starosta_key",ItemCategory.QUEST,1)
        await db.commit()
    stamp=1000000
    monkeypatch.setattr(buffy245,"now",lambda:stamp)

    async def current(i):
        s=await client.get("/hut/snapshot",headers=headers[i])
        assert s.status_code==200,s.text
        return s.json()
    async def post(i,action,revision):
        return await client.post("/hut/buffy/action",headers=headers[i],json={"action":action,"revision":revision})

    a,b=await current(0),await current(1)
    assert a["hut"]["id"]==b["hut"]["id"]
    assert a["hut"]["buffy245"]["activity"]==b["hut"]["buffy245"]["activity"]
    assert buffy245.HUT_KEY not in a["hut"]["world_flags"]
    # Two concurrent requests, one debit; another character sees same cat full.
    one,two=await asyncio.gather(post(0,"feed",0),post(0,"feed",0))
    assert one.status_code==two.status_code==200,(one.text,two.text)
    assert one.json()["result"]==two.json()["result"]
    assert one.json()["result"]["changes"][0]["delta"]==-1
    assert (await post(1,"feed",0)).status_code==409
    assert (await post(0,"play",0)).status_code==409 # same revision different action
    async with sessions() as db:
        a_char,b_char=[await db.get(Character,i) for i in ids]
        assert buffy245.read(a_char.narrative)["trust"]==2
        assert buffy245.read(b_char.narrative)["trust"]==0
        row=(await db.scalars(select(Item).where(Item.owner_char_id==ids[0],Item.template_code=="fresh_fish"))).one()
        assert row.quantity==1
        key=(await db.scalars(select(Item).where(Item.owner_char_id==ids[0],Item.template_code=="starosta_key"))).one()
        assert key.quantity==1
        c=a_char
        c.narrative={**c.narrative,"sparks153":{"sparks":0}}
        await db.commit()
    stamp += 10000000
    a=await current(0)
    assert life153.spirit({"sparks153":{"sparks":0}})
    actions={x["id"] for x in a["hut"]["buffy245"]["actions"]}
    assert actions=={"pet","observe"}
    pet=await post(0,"pet",1)
    assert pet.status_code==200,pet.text
    assert pet.json()["result"]["changes"]==[]
    assert (await post(0,"feed",2)).status_code==409
    async with sessions() as db:
        actor=await db.get(Character,ids[0])
        assert buffy245.read(actor.narrative)["trust"]==3
        assert actor.narrative["sparks153"]["sparks"]==0
        # physical hut record is shared, no duplicate cat row or hidden
        # per-character private state from the other account.
        house=await db.get(Hut,actor.hut_id)
        assert house.world_flags[buffy245.HUT_KEY]["attentionOwner"]==str(actor.id)
        assert buffy245.KEY not in house.world_flags

@pytest.mark.asyncio
async def test_voluntary_bite_and_gift_once_safe_floor(admitted, monkeypatch):
    await game_data_manager.reload(trigger="pytest")
    from app.domains.hut import service
    a=resident();a.hp=1
    hut=SimpleNamespace(id=a.hut_id,world_flags={})
    # Fixed scenario coverage only: deterministic clock/mood and server RNG
    # are not user inputs and production uses the original hash.
    monkeypatch.setattr(buffy245,"_roll",lambda *a:0)
    monkeypatch.setattr(buffy245,"_pose",lambda h,s,t:("bed","sleep","floor","wander",t+90))
    class DB:
        async def delete(self,row):
            raise AssertionError("Mischief may never remove any gear")
    db=DB()
    a.narrative[buffy245.KEY]={"trust":0}
    stamp=900000
    bite=await buffy245.apply(db,hut,a,action="pet",revision=0,items=[],stamp=stamp)
    assert a.hp==1 and bite["changes"]==[]
    assert buffy245.read(a.narrative)["trust"]==-1
    assert "зубами" in bite["text"]
    old=deepcopy(a.narrative)
    assert await buffy245.apply(db,hut,a,action="pet",revision=0,items=[],stamp=stamp)==bite
    assert a.narrative==old
    grants=[]
    async def award(*args):
        grants.append(args[3:6])
    monkeypatch.setattr(service,"_add_item_stack",award)
    a.narrative=buffy245.adjust(a.narrative,8,"близкие")
    stamp+=buffy245.ATTENTION_INTERVAL
    gift=await buffy245.apply(db,hut,a,action="play",revision=1,items=[],stamp=stamp)
    assert gift["changes"][0]["code"]==buffy245.GIFT and gift["changes"][0]["delta"]==1
    assert len(grants)==1
    again=await buffy245.apply(db,hut,a,action="play",revision=1,items=[],stamp=stamp)
    assert again==gift and len(grants)==1
    stamp+=buffy245.ATTENTION_INTERVAL
    next_play=await buffy245.apply(db,hut,a,action="play",revision=2,items=[],stamp=stamp)
    assert next_play["changes"]==[] and len(grants)==1
