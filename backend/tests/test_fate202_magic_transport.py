"""Remaining native routes, signed/real ASGI+isolated PostgreSQL only."""
import asyncio
import uuid

import pytest
from sqlalchemy import select
from app.core.config import settings
from app.domains.world import fate201, mire063
from app.models.game import Character, CharacterStatus, Hut, HutRoom, HutPhase, Item
from app.ws.manager import ws_manager
from .test_fate201_magic_transport import arm, facts, SECRET
from .test_package5_integration import test_client
from .test_hunt087 import local, actor, get as hunt_get, go as hunt_go, send as hunt_send
from .test_ridge067_integration import isolated
from .test_mire063 import player, get as mire_get, post as mire_post, until_bolotnik
from .test_mire060 import make_hero
from .test_coop156_integration import BackSocket

pytestmark=pytest.mark.asyncio

def enabled(mp):
    for key,value in dict(enable_fate201=True,enable_gear160=True,enable_equipment160=True,fate201_secret=SECRET,mire063_mode="on",enable_coop157=True).items():mp.setattr(settings,key,value)

@pytest.mark.parametrize("surface",["mire","mire_hunt"])
async def test_actual_mire_magic(local,monkeypatch,surface):
    enabled(monkeypatch); c,ss=local
    if surface=="mire":
        cid,h=await player(c,ss)
        wid,mid=await arm(ss,cid)
        get=mire_get;submit=mire_post
        v=await until_bolotnik(c,h,await get(c,h))
        receipt=lambda x:x["combat"]["magicReceipt201"]
    else:
        cid,h=await actor(c,ss)
        wid,mid=await arm(ss,cid)
        get=hunt_get;submit=hunt_send
        v=await hunt_go(c,h,await get(c,h),"start",enemyId="bog_wraith")
        v=await hunt_go(c,h,v,"ambush")
        receipt=lambda x:x["magicReceipt201"]
    before=await facts(ss,cid,wid,mid)
    assert any(x["id"]=="incantation" for x in v["combat"]["actions"]),v["combat"]
    rs=await asyncio.gather(submit(c,h,v,"incantation"),submit(c,h,v,"incantation"))
    assert sorted(r.status_code for r in rs)==[200,200],[r.text for r in rs]
    current=await get(c,h); after=await facts(ss,cid,wid,mid)
    assert current["revision"]==v["revision"]+1 and current["combat"]["revision"]==v["combat"]["revision"]+1
    assert after[3]==before[3]-1 and after[2]<=before[2]-4
    assert receipt(current)["nativeAction"]=="heavy" and receipt(current)["resources"]=={"iron_strip":1}
    assert "cold_blood" in after[4]["curses"]

async def isolate_group(ss, rows):
    """Separate synthetic group so test collection order/old huts cannot
    split participants across the seven-person admission cap."""
    from app.domains.hut.service import DEFAULT_ROOMS_ORDER
    async with ss() as db:
        source=await db.get(Character,rows[0][0])
        base=await db.get(Hut,source.hut_id)
        hut=Hut(name="Private QA208 group",phase=base.phase,day_number=base.day_number,
                season_chapter=base.season_chapter,door_hp=100,door_max_hp=250,tunnel_level=1,
                shared_storage={},peddler_stock={},world_flags={})
        db.add(hut);await db.flush()
        for code in DEFAULT_ROOMS_ORDER:
            db.add(HutRoom(hut_id=hut.id,room_code=code,is_unlocked=code=="cellar_1",
                           unlock_progress={},stations={}))
        for ident,_ in rows:
            char=await db.get(Character,ident);char.hut_id=hut.id
            for item in (await db.scalars(select(Item).where(Item.owner_char_id==ident))).all():
                item.hut_id=hut.id
        await db.commit()

async def test_duo_paid_round(local,monkeypatch):
    enabled(monkeypatch);c,ss=local
    rows=[await make_hero(c,ss,hp=100) for _ in range(2)]
    await isolate_group(ss,rows)
    cid,h=rows[0];wid,mid=await arm(ss,cid)
    sockets=[]
    try:
        async with ss() as db:
            for i,(ident,_) in enumerate(rows):
                char=await db.get(Character,ident);char.status=CharacterStatus.EXPEDITION
                state=mire063.initial();state.update(status="prepare",atHut=False,episode="backwater",activeEnemy="bog_wraith",gear160=True)
                char.narrative={**char.narrative,mire063.KEY:state}
                sock=BackSocket();sockets.append((char.hut_id,char.id,await ws_manager.connect(char.hut_id,char.id,sock)))
            await db.commit()
        assert sockets[0][0]==sockets[1][0]
        response=await c.post("/coop157/invite",headers=h,json={"targetId":str(rows[1][0])}); assert response.status_code==200,response.text
        sid=response.json()["session"]["id"]
        async def act(i,r,a):return await c.post("/coop157/command",headers=rows[i][1],json={"sessionId":sid,"round":r,"action":a})
        r=await act(1,0,"accept");assert r.status_code==200,r.text
        get=await c.get("/coop157",headers=h);assert "incantation" in get.json()["session"]["canAct"],get.json()
        before=await facts(ss,cid,wid,mid)
        pending=await act(0,1,"incantation");assert pending.status_code==200,pending.text
        assert (await facts(ss,cid,wid,mid))[:4]==before[:4]
        r=await act(1,1,"defend");assert r.status_code==200,r.text
        replay=await act(0,1,"incantation");assert replay.status_code==200,replay.text
        s=replay.json()["session"];assert s["round"]==2 and s["magicReceipt201"]["nativeAction"]=="attack",s
        after=await facts(ss,cid,wid,mid)
        assert after[3]==before[3]-1 and after[2]==before[2]-4
        assert "cold_blood" in after[4]["curses"]
        assert await act(0,2,"retreat");assert (await act(1,2,"retreat")).status_code==200
        assert (await facts(ss,cid,wid,mid))[3]==after[3]
    finally:
        for a,b,sid in sockets:await ws_manager.disconnect(a,b,sid)

@pytest.mark.parametrize("boss_code,room_code,count",[("zharovnik","butchery_2",3),("leshy_bonebreaker","herbalist_4",3)])
async def test_old_raid_explicit_cost_once(local,monkeypatch,boss_code,room_code,count):
    enabled(monkeypatch);c,ss=local
    rows=[await make_hero(c,ss,hp=100) for _ in range(count)]
    await isolate_group(ss,rows)
    cid,h=rows[0];wid,mid=await arm(ss,cid)
    async with ss() as db:
        chars=[await db.get(Character,k) for k,_ in rows]
        assert len({v.hut_id for v in chars})==1
        hut=await db.get(Hut,chars[0].hut_id);hut.phase=HutPhase.NIGHT
        room=await db.scalar(select(HutRoom).where(HutRoom.hut_id==hut.id,HutRoom.room_code==room_code));room.is_unlocked=True
        await db.commit()
    async with ss() as db:
        from app.models.game import ItemCategory
        ch=await db.get(Character,cid)
        boots=Item(id=uuid.uuid4(),owner_char_id=cid,hut_id=ch.hut_id,template_code="bast_lapti",
                   quantity=1,category=ItemCategory.ARMOR,equipped_slot="BOOTS",durability=31,max_durability=35)
        db.add(boots);boot_id=boots.id;await db.commit()
    q=(await c.get("/night/raid-magic",headers=h)).json()["offer"];assert q["code"]=="cold_iron"
    r=await c.post("/night/raid-ready",headers=h,json={"ready":True,"magicItemId":str(wid),"magicCode":"cold_iron"});assert r.status_code==200,r.text
    for _,headers in rows[1:]:
        r=await c.post("/night/raid-ready",headers=headers,json={"ready":True});assert r.status_code==200,r.text
    body={"boss_code":boss_code,"participant_char_ids":[str(x[0]) for x in rows],"operation_id":str(uuid.uuid4())}
    before=await facts(ss,cid,wid,mid)
    results=await asyncio.gather(*[c.post("/night/raid",headers=h,json=body) for _ in range(2)])
    assert all(r.status_code in (200,409) for r in results),[r.text for r in results]
    r=next(r for r in results if r.status_code==200)
    result=r.json()["result"];assert result["magicReceipts202"][0]["code"]=="cold_iron",result
    after=await facts(ss,cid,wid,mid);assert after[3]==before[3]-1 and after[2]<=before[2]-4
    replay=await c.post("/night/raid",headers=h,json=body);assert replay.status_code==200,replay.text
    assert replay.json()["result"]==result
    assert (await facts(ss,cid,wid,mid))[:4]==after[:4]
    async with ss() as db:assert (await db.get(Item,boot_id)).durability==31
    # Operation identity must remain valid after day switch and an
    # intervening raid, and never allow a different boss under the UUID.
    async with ss() as db:
        char=await db.get(Character,cid); hut=await db.get(Hut,char.hut_id)
        hut.day_number+=1;hut.phase=HutPhase.DAY
        await db.commit()
    replay=await c.post("/night/raid",headers=h,json=body)
    assert replay.status_code==200 and replay.json()["result"]==result
    collision=await c.post("/night/raid",headers=h,json={**body,"boss_code":"zharovnik" if boss_code!="zharovnik" else "leshy_bonebreaker"})
    assert collision.status_code==409
    async with ss() as db:
        for ident,_ in rows:
            char=await db.get(Character,ident);char.hp=char.max_hp;char.stamina=char.max_stamina;char.status=CharacterStatus.IDLE
        hut=await db.get(Hut,char.hut_id);hut.phase=HutPhase.NIGHT
        await db.commit()
    for _,headers in rows:
        r=await c.post("/night/raid-ready",headers=headers,json={"ready":True});assert r.status_code==200,r.text
    # Equipping the same sealed weapon is not consent to its paid activation.
    before_no_consent=await facts(ss,cid,wid,mid)
    ordinary=await c.post("/night/raid",headers=h,json={**body,"operation_id":str(uuid.uuid4())})
    assert ordinary.status_code==200,ordinary.text
    assert "magicReceipts202" not in ordinary.json()["result"]
    after_no_consent=await facts(ss,cid,wid,mid)
    assert after_no_consent[3]==before_no_consent[3]
    old=await c.post("/night/raid",headers=h,json=body)
    assert old.status_code==200 and old.json()["result"]==result
    assert (await facts(ss,cid,wid,mid))[:4]==after_no_consent[:4]
