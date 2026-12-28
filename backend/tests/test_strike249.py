"""Package 249: directed transactional cursed road strike, not a random-route claim."""
from copy import deepcopy
import time
import pytest
from sqlalchemy import select
from app.core.config import settings
from app.domains.world import expedition, life153, fate201
from app.models.game import Character, Item, ItemCategory
from .test_mire060 import make_hero, game_view, ok, command
from .test_package5_integration import test_client, fresh_hut_per_test
pytestmark=pytest.mark.usefixtures('fresh_hut_per_test')

@pytest.mark.asyncio
async def test_cursed_strike_cost_receipt_last_strike_and_replay(test_client,monkeypatch):
    c,dbs=test_client
    monkeypatch.setattr(settings,'app_env','development')
    monkeypatch.setattr(settings,'five_sparks153_enabled',True)
    cid,h=await make_hero(c,dbs)
    v=await ok(c,h,await game_view(c,h),'depart:road:0:0')
    async with dbs() as db:
        ch=await db.get(Character,cid)
        raw=deepcopy(ch.narrative)
        raw[fate201.CONDITIONS]={'step':0,'curses':{k:{'until_step':100,'until_at':int(time.time())+6000} for k in ('ash_thirst','cold_blood')},'cooldowns':{}}
        raw['edge'].update(foe=100)
        ch.narrative=raw;ch.stamina=2;ch.hp=70
        club=Item(owner_char_id=cid,hut_id=ch.hut_id,template_code='knotted_cudgel',category=ItemCategory.WEAPON,equipped_slot='MAIN_HAND',quantity=1,durability=35,max_durability=35,quality_score=50,genetics={'stats':{'dmg_max':9}})
        db.add(club);await db.flush();wid=club.id;await db.commit()
    v=await game_view(c,h)
    assert v['edge']['strikeCost']==3 and v['edge']['energy']==2
    failed=await command(c,h,v['revision'],'strike')
    assert failed.status_code==409,failed.text
    async with dbs() as db:
        ch=await db.get(Character,cid);w=await db.get(Item,wid)
        assert (ch.hp,ch.stamina,w.durability,ch.narrative['edge']['foe'])==(70,2,35,100)
        ch.stamina=6;await db.commit()
    v=await game_view(c,h);before=v['edge'];v=await ok(c,h,v,'strike');after=v['edge']
    assert after['energy']==3 and after['hp']<before['hp'] and after['enemy']<100
    changes=after['decisionResult163']['changes'];assert {x['kind']:x['delta'] for x in changes if x['kind'] in ('hp','stamina')}=={'hp':after['hp']-before['hp'],'stamina':-3}
    assert after['notice'].endswith('−'+str(before['hp']-after['hp']))
    assert (await command(c,h,v['revision']-1,'strike')).json()['edge']['decisionResult163']==after['decisionResult163']
    async with dbs() as db:
        ch=await db.get(Character,cid);w=await db.get(Item,wid);assert w.durability==34
        raw=deepcopy(ch.narrative);raw['edge']['foe']=1;ch.narrative=raw;await db.commit()
    v=await game_view(c,h);hp=v['edge']['hp'];v=await ok(c,h,v,'strike')
    assert v['edge'].get('enemy',0)==0 and v['edge']['hp']==hp and v['edge']['energy']==0
    assert v['edge']['battleOutcome153']['kind']=='victory'
    async with dbs() as db:assert (await db.get(Item,wid)).durability==33

@pytest.mark.asyncio
async def test_cursed_strike_defeat_preserves_native_death_recovery(test_client,monkeypatch):
    c,dbs=test_client
    monkeypatch.setattr(settings,'app_env','development')
    monkeypatch.setattr(settings,'five_sparks153_enabled',True)
    monkeypatch.setattr(life153,'randbelow',lambda _:0)  # exercise real defeat branch deterministically, no statistical claim
    cid,h=await make_hero(c,dbs)
    v=await ok(c,h,await game_view(c,h),'depart:road:0:0')
    async with dbs() as db:
        ch=await db.get(Character,cid);raw=deepcopy(ch.narrative)
        raw[fate201.CONDITIONS]={'step':0,'curses':{'cold_blood':{'until_step':100,'until_at':int(time.time())+6000}},'cooldowns':{}}
        raw['edge'].update(foe=100);ch.narrative=raw;ch.hp=1;ch.stamina=10;await db.commit()
    v=await game_view(c,h);new=await ok(c,h,v,'strike')
    assert new['edge'] is None
    summary=new['returnSummary'];assert summary['defeated'] and summary['lifeOutcome153']['severity']=='death'
    assert any(r['kind']=='hp' and r['delta']==-1 for r in summary['decisionResult163']['changes'])
    replay=await command(c,h,v['revision'],'strike');assert replay.status_code==200
    assert replay.json()['returnSummary']==summary
    async with dbs() as db:
        ch=await db.get(Character,cid)
        assert ch.narrative['recover_until']>int(time.time()) and ch.hp==1
        from app.domains.world import sparks153
        assert ch.narrative[sparks153.KEY]['sparks']==4
    denied=await command(c,h,new['revision'],'depart:road:0:0');assert denied.status_code==409

def test_raid_armour_without_damage_is_not_an_attack_die(monkeypatch):
    from types import SimpleNamespace
    from app.domains.combat.service import _calc_character_combat_power as power
    ch=SimpleNamespace(skills={},traits={})
    def row(code,category,stats,condition=30):
        return SimpleNamespace(template_code=code,category=category,durability=condition,genetics={'stats':stats})
    body=row('hide_coat',ItemCategory.ARMOR,{'armor':5})
    sack=row('rawhide_satchel',ItemCategory.ARMOR,{})
    blade=row('iron_cleaver',ItemCategory.WEAPON,{'dmg_min':19,'dmg_max':19})
    torch=row('hearth_torch',ItemCategory.TOOL,{'dmg_min':3,'dmg_max':3})
    broken=row('broken',ItemCategory.WEAPON,{'dmg_min':999,'dmg_max':999},0)
    legacy=row('knotted_cudgel',ItemCategory.WEAPON,{})
    assert power(ch,[body,sack])[0]>15  # default remains playable with legacy min parties
    monkeypatch.setattr(settings, "enable_raid_damage249", True)
    assert power(ch,[])[0]==power(ch,[body,sack,broken])[0]==15
    assert power(ch,[blade,body,sack])[0]==34
    assert power(ch,[blade,torch])[0]==37
    assert 19<=power(ch,[legacy])[0]<=23

from .test_hunt087 import local, isolated

@pytest.mark.asyncio
async def test_raid_curse_preflight_is_atomic(local,monkeypatch):
    from uuid import uuid4
    from app.models.game import Hut,HutRoom,HutPhase
    from .test_fate202_magic_transport import isolate_group,enabled
    enabled(monkeypatch);client,dbs=local
    rows=[await make_hero(client,dbs,hp=100) for _ in range(2)]
    await isolate_group(dbs,rows)
    cid,h=rows[0];other,_=rows[1]
    async with dbs() as db:
        ch=await db.get(Character,cid);hut=await db.get(Hut,ch.hut_id);hut.phase=HutPhase.NIGHT
        room=await db.scalar(select(HutRoom).where(HutRoom.hut_id==hut.id,HutRoom.room_code=='butchery_2'));room.is_unlocked=True
        await db.commit()
    for _,headers in rows:
        r=await client.post('/night/raid-ready',headers=headers,json={'ready':True});assert r.status_code==200,r.text
    async with dbs() as db:
        ch=await db.get(Character,cid);raw=deepcopy(ch.narrative)
        raw[fate201.CONDITIONS]={'step':0,'curses':{'ash_thirst':{'until_step':100,'until_at':int(time.time())+6000}},'cooldowns':{}}
        raw['rest']=int(time.time());ch.narrative=raw;ch.stamina=25
        mate=await db.get(Character,other);await db.commit();before=mate.stamina
    body={'boss_code':'zharovnik','participant_char_ids':[str(x[0]) for x in rows],'operation_id':str(uuid4())}
    r=await client.post('/night/raid',headers=h,json=body)
    assert r.status_code==400 and '26' in r.text,r.text
    async with dbs() as db:
        ch=await db.get(Character,cid);mate=await db.get(Character,other)
        assert ch.stamina==25 and mate.stamina==before
