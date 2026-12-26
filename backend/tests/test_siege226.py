"""Directed 226C/D/E real HTTP/SQL checks; clock and initial cohorts synthetic."""
import asyncio
import copy
from datetime import datetime
import pytest
from app.core.config import settings
from app.models.game import Character,Hut,HutPhase,NightDuty,Item
from app.domains.hut import siege226,service
from app.domains.combat.service import resolve_siege_wave_for_hut
from .test_package5_integration import test_client,fresh_hut_per_test
from .test_mire060 import make_hero

def test_group_scaling():
    for count in (0,1,2,5,10,40):
        book=siege226.fresh(1)
        for hour in siege226.HOURS:
            result=siege226.wave(book,hour=hour,members={str(i):{"power":28} for i in range(count)},population=max(1,count),
                door=100,maximum=250,base=55,rooms=0,power_per_room=28,multiplier=1)
            assert result["active"]==count
            assert result["damage"]<=12
            assert siege226.wave(book,hour=hour,members={},door=1,maximum=250,base=55,
                rooms=0,power_per_room=28,multiplier=1)["skipped"]
        assert all(w["held"] for w in book["waves"].values()) if count else all(w["damage"]==12 for w in book["waves"].values())

def test_weak_door_not_destroyed_and_dormant_safe():
    for door in (0,1,89,250):
        book=siege226.fresh(1)
        for h in siege226.HOURS:
            r=siege226.wave(book,hour=h,members={"weak":{"power":1}},door=door,
                maximum=250,base=55,rooms=5,power_per_room=28,multiplier=1.25)
            assert r["damage"]<=12
            assert r["doorAfter"]>=min(door,88)
            door=r["doorAfter"]
    # No old progress resets, no duplicated wave receipt on rotation.
    flags={siege226.KEY:book}
    new=siege226.ensure(flags,2)
    assert new["waves"]=={} and new["members"]=={}
    assert new["last"]["day"]==1
    with pytest.raises(ValueError):siege226.ensure(flags,1)

def test_wood_alternatives_and_donation_never_power():
    from types import SimpleNamespace
    char=SimpleNamespace(id="actor",name="Тест")
    flags={}
    siege226.record_materials(flags, 1, char,"deposit_bulk",{"raw_firewood":1,"wood_chips":3,"dry_branch":2})
    member=flags[siege226.KEY]["members"]["actor"]
    assert member["given"]==6 and member["fuel"]==0 and member["spent"]=={}
    siege226.record_materials(flags, 1, char,"fuel_wood",{"raw_firewood":-1})
    siege226.record_materials(flags, 1, char,"fuel_chips",{"wood_chips":-3})
    member=flags[siege226.KEY]["members"]["actor"]
    assert member["given"]==6 and member["fuel"]==2 and member["spent"]=={"raw_firewood":1,"wood_chips":3}


@pytest.mark.asyncio
async def test_real_native_preparation_restart_morning(test_client,fresh_hut_per_test,monkeypatch):
    client,sessions=test_client
    monkeypatch.setattr(settings,"enable_siege226",True)
    monkeypatch.setattr(settings,"app_env","development")
    clock=[HutPhase.DAY,235,"12:00"]
    monkeypatch.setattr(service,"compute_msk_cycle",lambda:tuple(clock))
    actor,headers=await make_hero(client,sessions,arm=True)
    other,other_headers=await make_hero(client,sessions,arm=False)
    async with sessions() as db:
        char=await db.get(Character,actor)
        hut=await db.get(Hut,char.hut_id)
        hid=hut.id
        hut.phase=HutPhase.DAY;hut.day_number=235
        hut.door_hp=100
        hut.shared_storage={"dry_branch":6,"bast":2}
        hut.world_flags={}
        stranger=await db.get(Character,other)
        # A dormant resident contributes no personal role score or reward.
        stranger.night_duty=NightDuty.WATCH_GUARD
        await db.commit()
    # Missing/old order does not mutate a fresh day.
    for day in (None,234):
        res=await client.post("/night/duty",headers=headers,json={"duty":"WATCH_GUARD",**({} if day is None else {"day":day})})
        assert res.status_code==409,res.text
    report=await client.post("/night/duty",headers=headers,json={"duty":"WATCH_GUARD","day":235,"revision":0})
    assert report.status_code==200,report.text
    snap=report.json()["snapshot"]
    assert snap["hut"]["night226"]["role"]=="WATCH_GUARD"
    assert siege226.KEY not in snap["hut"]["world_flags"]
    # Exact replay is harmless. A different stale order cannot replace it.
    replay=await client.post("/night/duty",headers=headers,json={"duty":"WATCH_GUARD","day":235,"revision":0})
    assert replay.status_code==200 and replay.json()["snapshot"]["hut"]["world_flags"]["community_rev"]==1
    conflict=await client.post("/night/duty",headers=headers,json={"duty":"DOOR_TRAPS","day":235,"revision":0})
    assert conflict.status_code==409
    # Real existing community repair: exactly one branch charge and contribution.
    rev=snap["hut"]["world_flags"]["community_rev"]
    res=await asyncio.gather(*[client.post("/hut/community",headers=headers,json={"code":"reinforce","revision":rev}) for _ in range(2)])
    assert sorted(x.status_code for x in res)==[200,409],[(x.status_code,x.text) for x in res]
    snap=next(x.json()["snapshot"] for x in res if x.status_code==200)
    assert snap["hut"]["shared_storage"]["dry_branch"]==5
    assert snap["hut"]["night226"]["repair"]==15
    # Change of phase is native, under row lock; no synthetic presence or ws.
    clock[0]=HutPhase.NIGHT
    async with sessions() as db:
        house=await db.get(Hut,hid,with_for_update=True)
        service.synchronize_hut_phase(house);await db.commit()
    async def read():
        async with sessions() as db:
            c=await db.get(Character,actor);d=await db.get(Character,other)
            h=await db.get(Hut,hid); weapon=(await db.scalars(__import__('sqlalchemy').select(Item).where(Item.owner_char_id==actor,Item.equipped_slot=="MAIN_HAND"))).one()
            return (c.hp,c.stamina,copy.deepcopy(c.narrative.get("sparks153")),weapon.durability,
                    d.hp,d.stamina,copy.deepcopy(h.shared_storage),h.door_hp)
    original=await read()
    async def resolve(h):
        async with sessions() as db:return await resolve_siege_wave_for_hut(db,hid,h)
    concurrent=await asyncio.gather(resolve(3),resolve(3))
    assert sum(not r.get("skipped") for r in concurrent)==1
    for hour in (13,21):
        assert (await resolve(hour))["active"]==1
        assert (await resolve(hour))["skipped"]
    after=await read()
    assert after[:7]==original[:7],"offline character/weapon/communal storage changed"
    assert after[7]>=88
    # Advance to the next day and check report via native snapshot after restart.
    clock[:]=[HutPhase.DAY,236,"12:00"]
    async with sessions() as db:
        h=await db.get(Hut,hid,with_for_update=True)
        assert service.synchronize_hut_phase(h);await db.commit()
    morning=(await client.get("/hut/snapshot",headers=headers)).json()["hut"]["night226"]
    assert morning["role"]=="SLEEP" and morning["morning"]["day"]==235
    assert len(morning["morning"]["waves"])==3
    assert morning["morning"]["participants"][0]["id"]==str(actor)
    assert morning["morning"]["spent"]=={"dry_branch":1}
    assert morning["community"]["activeHuts"]==1
    assert morning["community"]["activePeople"]==1
    # Expired old duty request cannot attach to the new day.
    stale=await client.post("/night/duty",headers=headers,json={"duty":"WATCH_GUARD","day":235})
    assert stale.status_code==409

@pytest.mark.asyncio
async def test_inactive_hut_no_damage_or_gain(test_client,fresh_hut_per_test,monkeypatch):
    client,sessions=test_client
    monkeypatch.setattr(settings,"enable_siege226",True)
    monkeypatch.setattr(settings,"app_env","development")
    actor,headers=await make_hero(client,sessions)
    async with sessions() as db:
        char=await db.get(Character,actor);hut=await db.get(Hut,char.hut_id)
        hid=hut.id;hut.phase=HutPhase.NIGHT;hut.day_number=71;hut.door_hp=1
        hut.shared_storage={"dry_branch":1,"bast":6};hut.world_flags={}
        char.night_duty=NightDuty.WATCH_GUARD
        before=char.hp,char.stamina
        await db.commit()
        result=await resolve_siege_wave_for_hut(db,hid,21)
        assert result["active"]==0 and result["door_hp"]==1
        assert hut.shared_storage=={"dry_branch":1,"bast":6}
        assert (char.hp,char.stamina)==before
        assert not result["plundered"]
        assert (await resolve_siege_wave_for_hut(db,hid,21))["skipped"]

@pytest.mark.parametrize("count",[2,5,10])
@pytest.mark.asyncio
async def test_multiple_prepared_players_native(test_client,fresh_hut_per_test,monkeypatch,count):
    client,sessions=test_client
    monkeypatch.setattr(settings,"enable_siege226",True)
    monkeypatch.setattr(settings,"app_env","development")
    day=75+count
    clock=[HutPhase.DAY,day,"12:00"]
    monkeypatch.setattr(service,"compute_msk_cycle",lambda:tuple(clock))
    group=[await make_hero(client,sessions,arm=True) for _ in range(count)]
    async with sessions() as db:
        leader=await db.get(Character,group[0][0]); hid=leader.hut_id
        house=await db.get(Hut,hid); house.day_number=day; house.phase=HutPhase.DAY
        house.world_flags={};house.door_hp=100
        for cid,_ in group:
            assert (await db.get(Character,cid)).hut_id==hid
        await db.commit()
    for rev,(cid,headers) in enumerate(group):
        res=await client.post("/night/duty",headers=headers,json={"day":day,"revision":rev,"duty":"DOOR_TRAPS"})
        assert res.status_code==200,res.text
    clock[0]=HutPhase.NIGHT
    async with sessions() as db:
        house=await db.get(Hut,hid,with_for_update=True)
        service.synchronize_hut_phase(house);await db.commit()
    # Disable admission after acceptance. Stored commitments drain using
    # the safe rule rather than suddenly applying legacy offline attrition.
    monkeypatch.setattr(settings,"enable_siege226",False)
    async with sessions() as db:
        result=await resolve_siege_wave_for_hut(db,hid,3)
        assert result["active"]==count and result["plundered"]=={}
        house=await db.get(Hut,hid)
        for cid,_ in group:
            assert (await db.get(Character,cid)).night_duty==NightDuty.SLEEP
    denied=await client.post("/night/duty",headers=group[0][1],json={"day":day,"duty":"WATCH_GUARD"})
    assert denied.status_code==409
    # Roles cannot leak into the next cycle, across either flag state.
    clock[:]=[HutPhase.DAY,day+1,"12:00"]
    async with sessions() as db:
        house=await db.get(Hut,hid,with_for_update=True)
        assert service.synchronize_hut_phase(house)
        await db.commit()
        assert house.world_flags[siege226.KEY]["last"]["waves"][0]["active"]==count
        assert house.world_flags[siege226.KEY]["members"]=={}
    report=(await client.get("/hut/snapshot",headers=group[0][1])).json()["hut"]["night226"]
    assert report["community"]["activePeople"]==count and report["canPrepare"] is False

@pytest.mark.asyncio
async def test_real_tunnel_sabotage_counts_once(test_client,fresh_hut_per_test,monkeypatch):
    from app.models.game import HutRoom
    from app.domains.expedition import tunnel
    from sqlalchemy import select
    client,sessions=test_client
    monkeypatch.setattr(settings,"app_env","development")
    monkeypatch.setattr(settings,"enable_siege226",True)
    actor,headers=await make_hero(client,sessions,arm=False)
    monkeypatch.setattr(tunnel.random,"random",lambda:0.0)
    monkeypatch.setattr(tunnel.random,"uniform",lambda a,b:.30)
    async with sessions() as db:
        c=await db.get(Character,actor);h=await db.get(Hut,c.hut_id);hid=h.id
        h.phase=HutPhase.NIGHT;h.day_number=91;h.world_flags={}
        cell=await db.scalar(select(HutRoom).where(HutRoom.hut_id==hid,HutRoom.room_code=="cellar_1"))
        cell.is_unlocked=True
        await db.commit()
    import uuid
    monkeypatch.setattr(service,"compute_msk_cycle",lambda:(HutPhase.NIGHT,91,"12:00"))
    body={"action":"SABOTAGE_LEADER","day":91,"operation_id":str(uuid.uuid4())}
    response=await client.post("/night/tunnel",headers=headers,json=body)
    assert response.status_code==200,response.text
    assert response.json()["result"]["success"]
    replay=await client.post("/night/tunnel",headers=headers,json=body)
    assert replay.status_code==200 and replay.json()["result"]==response.json()["result"]
    different=await client.post("/night/tunnel",headers=headers,json={**body,"action":"FORAGE_NIGHT"})
    assert different.status_code==409
    async with sessions() as db:
        h=await db.get(Hut,hid)
        assert h.world_flags[siege226.KEY]["pendingSabotage"]=={str(actor):30}
        result=await resolve_siege_wave_for_hut(db,hid,3)
        assert result["active"]==1 and result["defense"]==0
        wave=h.world_flags[siege226.KEY]["waves"]["3"]
        assert wave["sabotagePercent"]==30
        assert h.world_flags[siege226.KEY].get("pendingSabotage",{})=={}
        assert (await resolve_siege_wave_for_hut(db,hid,3))["skipped"]
        assert (await resolve_siege_wave_for_hut(db,hid,13))["active"]==0
