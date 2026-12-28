"""Directed native combat adapter regression, exact owner-bound 250B kit."""
from copy import deepcopy
import pytest
from app.core.config import settings
from app.domains.world import relic252 as r, fate201
from app.domains.combat import gear_062 as gear, ridge_067 as ridge, fate201_magic as magic
from app.models.game import Character
from .test_relic252 import row_for
from .test_mire060 import make_hero
from .test_package5_integration import test_client, fresh_hut_per_test
pytestmark=pytest.mark.usefixtures("fresh_hut_per_test")

@pytest.mark.asyncio
async def test_four_relics_native_boss_and_pinned_local_codes(monkeypatch,test_client):
    monkeypatch.setattr(settings,"enable_relic252",True)
    c,dbs=test_client
    cid,_=await make_hero(c,dbs,roads=9)
    async with dbs() as db:
        ch=await db.get(Character,cid)
        items=[row_for(ch,code) for code in r.DATA]
        for x in items:x.equipped_slot=r.DATA[r.code_of(x)]["slot"]
        maps={r.code_of(x):x for x in items}
        rows={("weapon" if x.equipped_slot=="MAIN_HAND" else x.equipped_slot):str(x.id) for x in items}
        kit=gear.build_loadout(items,gear160=True,preparation166=True)
        assert kit['power']>0 and kit['armorPoints']>0
        for foe in (ridge.BOSS,ridge.LESHY,ridge.KEEPER,ridge.SCRIBE,"boundary_guard"):
            for x in items:r.update(x,uses=0,phase="quiet",seq=0)
            for seed in range(12):
                b=ridge.start(foe,hp=100,stamina=100,seed=seed,gear_loadout=kit,weapon_condition=maps["250_axe"].durability)
                if ridge._INTENTS[ridge._intent(b)][2]>0:break
            b["gearRows"]=rows
            out=await magic.advance_locked(db,ch,{},items,b,"guard")
            assert r.state(maps["250_shield"])["uses"]==1, foe
            assert r.state(maps["250_axe"])["uses"]==0
            assert r.state(maps["250_boots"])["uses"]==r.state(maps["250_ward"])["uses"]==0
            if foe in (ridge.BOSS,ridge.LESHY,ridge.KEEPER,ridge.SCRIBE):
                out=await magic.advance_locked(db,ch,{},items,b,"attack")
                assert r.state(maps["250_shield"])["uses"]==1, foe
            for seed in range(12):
                a=ridge.start(foe,hp=100,stamina=100,seed=seed,gear_loadout=kit,weapon_condition=maps["250_axe"].durability)
                if ridge._intent(a)=="rest":break
            a["gearRows"]=rows;a["opening"]=True
            old=r.state(maps["250_axe"])["uses"]
            out=await magic.advance_locked(db,ch,{},items,a,"attack")
            assert out["enemyHp"]<a["enemyHp"]
            assert r.state(maps["250_axe"])["uses"]==old+1
        for x in items:r.update(x,uses=3,seq=3,phase="awake")
        b=ridge.start("boundary_guard",hp=100,stamina=100,seed=3,gear_loadout=kit,weapon_condition=maps["250_axe"].durability)
        b["gearRows"]=rows
        assert set(r.local_codes(ch,r.combat_effect_items(ch,items,b)))=={"ash_thirst","rust_breath","sleepless","cold_blood"}
        empty={**b,"gearRows":{}}
        assert not r.combat_effect_items(ch,items,empty)
        before=deepcopy(b)
        base=await magic.advance_locked(db,ch,{},items,b,"attack")
        cs=fate201.condition_state(ch)
        for code in ("ash_thirst","rust_breath","sleepless","cold_blood"):
            cs["curses"][code]={"until_at":cs["now"]+3600,"until_step":cs["step"]+100}
        fate201.save_condition_state(ch,cs)
        # Actual duplicate global conditions persisted through the native adapter.
        q=next(x for x in magic.choice_rows(ch,items,b) if x["id"]=="attack")
        assert q["cost"]==ridge._cost(b,"attack")+1
        duplicate=await magic.advance_locked(db,ch,{},items,b,"attack")
        assert base==duplicate
        assert set(fate201.condition_state(ch)["curses"])==set(cs["curses"])
        assert b==before
        monkeypatch.setattr(settings,"enable_relic252",False)
        assert not r.combat_effect_items(ch,items,b) and not r.combat_snapshot(ch,items,b)
        assert base["revision"]==1
        await db.rollback()

@pytest.mark.asyncio
@pytest.mark.parametrize("boss,room",[("zharovnik","butchery_2"),("leshy_bonebreaker","herbalist_4")])
async def test_four_relics_native_raid_replay(monkeypatch,test_client,boss,room):
    import uuid
    from sqlalchemy import select
    from app.models.game import Item,Hut,HutRoom,HutPhase
    from .test_fate202_magic_transport import enabled,isolate_group
    enabled(monkeypatch);monkeypatch.setattr(settings,"enable_relic252",True)
    c,dbs=test_client
    participants=[await make_hero(c,dbs,hp=100) for _ in range(3)]
    await isolate_group(dbs,participants)
    cid,h=participants[0]
    async with dbs() as db:
        ch=await db.get(Character,cid)
        hut=await db.get(Hut,ch.hut_id);hut.phase=HutPhase.NIGHT
        unlocked=await db.scalar(select(HutRoom).where(HutRoom.hut_id==hut.id,HutRoom.room_code==room));unlocked.is_unlocked=True
        for item in (await db.scalars(select(Item).where(Item.owner_char_id==cid))).all():item.equipped_slot=None
        raw=deepcopy(ch.narrative); ledger=r.mutable(raw)
        for code in r.DATA:
            row=row_for(ch,code);row.equipped_slot=r.DATA[code]["slot"]
            ledger["claims"][code]=str(row.id);db.add(row)
        ch.narrative=raw
        await db.commit()
    for _,headers in participants:
        ans=await c.post("/night/raid-ready",headers=headers,json={"ready":True});assert ans.status_code==200,ans.text
    req={"boss_code":boss,"participant_char_ids":[str(x[0]) for x in participants],"operation_id":str(uuid.uuid4())}
    ans=await c.post("/night/raid",headers=h,json=req);assert ans.status_code==200,ans.text
    replay=await c.post("/night/raid",headers=h,json=req);assert replay.status_code==200,replay.text
    assert replay.json()["result"]==ans.json()["result"]
    async with dbs() as db:
        for code in r.DATA:
            row=await db.get(Item,r.item_id(cid,code))
            assert row and row.quantity==1 and row.owner_char_id==cid
            assert r.state(row)["uses"]==(1 if code=="250_axe" else 0), code

@pytest.mark.asyncio
async def test_four_relics_native_duo_replay(monkeypatch,test_client):
    from sqlalchemy import select
    from app.models.game import Item,CharacterStatus
    from app.domains.world import mire063
    from app.ws.manager import ws_manager
    from .test_coop156_integration import BackSocket
    from .test_fate202_magic_transport import enabled,isolate_group
    enabled(monkeypatch);monkeypatch.setattr(settings,"enable_relic252",True)
    c,dbs=test_client
    participants=[await make_hero(c,dbs,hp=100) for _ in range(2)]
    await isolate_group(dbs,participants)
    cid,h=participants[0]
    sockets=[]
    try:
        async with dbs() as db:
            for i,(ident,_) in enumerate(participants):
                ch=await db.get(Character,ident);ch.status=CharacterStatus.EXPEDITION
                scene=mire063.initial();scene.update(status="prepare",atHut=False,episode="backwater",activeEnemy="bog_wraith",gear160=True)
                raw={**ch.narrative,mire063.KEY:scene}
                if i==0:
                    for item in (await db.scalars(select(Item).where(Item.owner_char_id==cid))).all():item.equipped_slot=None
                    ledger=r.mutable(raw)
                    for code in r.DATA:
                        row=row_for(ch,code);row.equipped_slot=r.DATA[code]["slot"]
                        ledger["claims"][code]=str(row.id);db.add(row)
                ch.narrative=raw
                sock=BackSocket();sockets.append((ch.hut_id,ch.id,await ws_manager.connect(ch.hut_id,ch.id,sock)))
            await db.commit()
        invite=await c.post("/coop157/invite",headers=h,json={"targetId":str(participants[1][0])});assert invite.status_code==200,invite.text
        sid=invite.json()["session"]["id"]
        async def act(i,n,a):return await c.post("/coop157/command",headers=participants[i][1],json={"sessionId":sid,"round":n,"action":a})
        ans=await act(1,0,"accept");assert ans.status_code==200,ans.text
        first=await act(0,1,"attack");assert first.status_code==200,first.text
        ans=await act(1,1,"defend");assert ans.status_code==200,ans.text
        replay=await act(0,1,"attack");assert replay.status_code==200,replay.text
        assert replay.json()["session"]["round"]==2
        async with dbs() as db:
            for code in r.DATA:
                row=await db.get(Item,r.item_id(cid,code))
                assert row and row.quantity==1 and row.owner_char_id==cid
                uses=r.state(row)["uses"];assert uses==(1 if code=="250_axe" else 0) or code=="250_shield" and uses==1
    finally:
        for a,b,sid in sockets:await ws_manager.disconnect(a,b,sid)

@pytest.mark.asyncio
async def test_four_relics_mire_boss_receipts(monkeypatch,test_client):
    from app.domains.combat import sandbox_061 as native, fate202_mire_magic as adapter
    monkeypatch.setattr(settings,"enable_relic252",True)
    c,dbs=test_client
    cid,_=await make_hero(c,dbs,roads=9)
    async with dbs() as db:
        ch=await db.get(Character,cid)
        items=[row_for(ch,code) for code in r.DATA]
        for x in items:x.equipped_slot=r.DATA[r.code_of(x)]["slot"]
        maps={r.code_of(x):x for x in items}
        rows={("weapon" if x.equipped_slot=="MAIN_HAND" else x.equipped_slot):str(x.id) for x in items}
        kit=gear.build_loadout(items,gear160=True,preparation166=True)
        for foe in ("story_gatekeeper","bog_wraith"):
            for x in items:r.update(x,uses=0,phase="quiet",seq=0)
            b=native.initial(kit,foe)
            b=native.advance(b,"start",loadout=kit,enemy_profile=foe)
            b.update(intent="strike",hp=90,stamina=100)
            snap=r.combat_snapshot(ch,items,b,rows)
            out=await adapter.advance(db,ch,{},items,b,"guard",rows=rows)
            r.combat_finish(ch,snap,b,out,action="guard")
            assert r.state(maps["250_shield"])["uses"]==1
            r.combat_finish(ch,snap,b,{"enemyHp":b["enemyHp"],"hp":b["hp"]-3,"turnEvents":[{"type":"damage","target":"player","source":"poison"}]},action="guard")
            assert r.state(maps["250_shield"])["uses"]==1
            snap=r.combat_snapshot(ch,items,b,rows)
            out=await adapter.advance(db,ch,{},items,b,"attack",rows=rows)
            r.combat_finish(ch,snap,b,out,action="attack")
            assert r.state(maps["250_axe"])["uses"]==1
            if foe=="story_gatekeeper":assert r.state(maps["250_shield"])["uses"]==1
        await db.rollback()
