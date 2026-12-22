"""Native provisions transaction at the new physical station (disposable DB)."""
import asyncio
import time
import uuid
from sqlalchemy import select
from app.core.config import settings
from app.domains.world import floor172, mire063
from app.models.game import Character,HutRoom,Item,ItemCategory,ItemRarity
from .test_package5_integration import test_client


async def test_tanning_only_at_station_with_replay_protection(test_client,monkeypatch):
    client,ss=test_client
    monkeypatch.setattr(settings,"app_env","development")
    monkeypatch.setattr(settings,"enable_floor172",True)
    auth=await client.post("/auth/telegram",json={"dev_tg_id":uuid.uuid4().int%2**51})
    assert auth.status_code==200
    data=auth.json();cid=uuid.UUID(data['snapshot']['me']['id']);headers={"Authorization":"Bearer "+data['access_token']}
    from app.domains.world.navigation_030 import DEFAULT_BUTCHERY_2_NAVMESH
    point=DEFAULT_BUTCHERY_2_NAVMESH.waypoints['wp_vat172']
    async with ss() as db:
        char=await db.get(Character,cid)
        char.onboarding_step=5;char.customization_completed=True
        mire=mire063.initial();mire.update(status="complete",readyForNext=True,atHut=True,decision="restore",defeated=[mire063.BOSS],rewardStatus="granted")
        char.narrative={"resident":True,"room":"cellar_1","narrative":{"chapter_completed":True,"server_flags":["hatch_unlocked","first_night_survived"]},"floor172":{"briefed":True,"marked":True,"visited":True},mire063.KEY:mire}
        char.room_location="cellar_1"
        rows=(await db.scalars(select(HutRoom).where(HutRoom.hut_id==char.hut_id))).all()
        for room in rows:
            if room.room_code in ('cellar_1','butchery_2'):room.is_unlocked=True
        for code,qty,category,genetics in [('hunt_trophy_wolf_pelt',2,ItemCategory.QUEST,{'huntTrophy':'slope_wolf','huntRarity':'rare'}),('ash_dust',2,ItemCategory.RESOURCE,{}),('ash_dust',4,ItemCategory.RESOURCE,{'unique':True})]:
            db.add(Item(owner_char_id=cid,hut_id=char.hut_id,template_code=code,quantity=qty,rarity=ItemRarity.COMMON,category=category,genetics=genetics))
        await db.commit()
    async def book():
        r=await client.get('/crafting/book',headers=headers);assert r.status_code==200,r.text;return r.json()
    async def make(v):return await client.post('/crafting/provisions',headers=headers,json={'recipe_id':'floor172_tan_pelt','version':v})
    before=await book()
    assert not any(r['id']=='floor172_tan_pelt' for r in before['workshop125']['recipes'])
    assert (await make(before['inventory_version'])).status_code==409
    async with ss() as db:
        char=await db.get(Character,cid);char.room_location='butchery_2';char.narrative={**char.narrative,'room':'butchery_2','position':list(point),'arrive_at':0};await db.commit()
    b=await book();recipe=next(r for r in b['workshop125']['recipes'] if r['id']=='floor172_tan_pelt')
    assert recipe['ready'] and recipe['quantity']==2
    responses=await asyncio.gather(make(b['inventory_version']),make(b['inventory_version']))
    assert sorted(r.status_code for r in responses)==[200,409],[(r.status_code,r.text[:300]) for r in responses]
    success=next(r.json() for r in responses if r.status_code==200)
    out=success['result']['items'][0]
    assert out['template_code']=='rawhide_strap' and out['category']=='RESOURCE' and out['quantity']==2
    assert (await make(b['inventory_version'])).status_code==409
    monkeypatch.setattr(settings,'enable_floor172',False)
    assert (await make((await book())['inventory_version'])).status_code==409
    async with ss() as db:
        assert await floor172.evacuate_all(db)>=1
        char=await db.get(Character,cid)
        assert char.room_location=="cellar_1" and char.narrative["floor172"]["visited"]
        assert (await db.scalar(select(HutRoom).where(HutRoom.hut_id==char.hut_id,HutRoom.room_code=="butchery_2"))).is_unlocked
        items=(await db.scalars(select(Item).where(Item.owner_char_id==cid))).all()
        assert sum(i.quantity for i in items if i.template_code=='hunt_trophy_wolf_pelt')==1
        assert sum(i.quantity for i in items if i.template_code=='ash_dust' and (i.genetics or {}).get('unique'))==4
