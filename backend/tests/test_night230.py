"""Isolated regression of actual 230 wave settlement and native endpoints."""
import asyncio
from collections import Counter
from copy import deepcopy
from types import SimpleNamespace as S
import random
import pytest
from sqlalchemy import select,text
from app.core.config import settings
from app.core.game_data import game_data_manager
from app.domains.hut import night230,siege226,service
from app.domains.combat.service import resolve_siege_wave_for_hut
from app.domains.crafting import mastery,workshop125,equipment160
from app.domains.world import fate201,fate199
from app.models.game import Character,Hut,HutPhase,HutRoom,Item,ItemCategory
from .test_mire060 import make_hero,items_by_code
from .test_package5_integration import test_client,fresh_hut_per_test

@pytest.mark.parametrize('population',[1,2,5,10,40])
def test_contribution_monotonic(population):
    for h in siege226.HOURS:
        for door in (1,87,88,89,100,250):
            prior=-1
            for count in range(population+1):
                row=siege226.wave(siege226.fresh(1),hour=h,members={str(i):{'power':17} for i in range(count)},
                          population=population,door=door,maximum=250,base=55,rooms=3,power_per_room=28,multiplier=1.25)
                assert row['doorAfter']>=prior and row['doorAfter']>=min(door,88)
                assert row['damage']<=12
                prior=row['doorAfter']


def test_role_conditions_and_materials(monkeypatch):
    monkeypatch.setattr(settings,'enable_fate201',True)
    cfg,_=game_data_manager._load_snapshot_from_disk()
    from app.domains.world import fate201
    a=S(id='actor',name='Тест',skills={},traits={},narrative={},onboarding_step=5)
    def allocate(**attrs):
        a.skills={fate201.KEY:{'schema':2,'rules_version':fate201.VERSION,'xp':3000,
          'allocated':{x:attrs.get(x,0) for x in fate201.STATS},'milestones':[]}}
    def item(category,slot,stats,dur=100,code='ordinary'):
        return S(category=category,equipped_slot=slot,quantity=1,durability=dur,max_durability=100,genetics={'stats':stats},template_code=code)
    def power(role,items=(),meds=(),door=100):return siege226.role_score(role,a,items,cfg.monsters_bosses.night_duties,supplies=meds,door=door)
    for role,fields in [('DOOR_TRAPS',('intellect','dexterity')),('WATCH_GUARD',('strength','dexterity','endurance')),
                        ('HEARTH_MEDIC',('intellect','will','charisma'))]:
        allocate(); base=power(role)
        for field in fields:
            allocate(**{field:5}); assert power(role)>base
    allocate();guard0=power('WATCH_GUARD')
    weapon=item(ItemCategory.WEAPON,'MAIN_HAND',{'dmg_min':14},code='spiked_club')
    assert power('WATCH_GUARD',[weapon])>guard0
    weapon.durability=1;weak=power('WATCH_GUARD',[weapon]);weapon.durability=100
    assert weak<power('WATCH_GUARD',[weapon]);weapon.durability=0
    assert power('WATCH_GUARD',[weapon])==guard0
    trap0=power('DOOR_TRAPS');assert power('DOOR_TRAPS',door=250)>trap0
    tool=item(ItemCategory.TOOL,'BELT',{'craft':4},code='smith_hammer');assert power('DOOR_TRAPS',[tool])>trap0
    mastery.train(a,'carpenter',36);assert power('DOOR_TRAPS')>trap0
    medic0=power('HEARTH_MEDIC');medicine=item(ItemCategory.CONSUMABLE,None,{},code='field_wrap')
    assert power('HEARTH_MEDIC',meds=[medicine])>medic0
    mastery.train(a,'herbalist',36);assert power('HEARTH_MEDIC')>medic0
    assert power('SLEEP')==0
    assert len(night230.MATERIALS)==9 and len(night230.BONUSES)==6 and len(night230.EVENTS)==15
    alternatives=list(workshop125.NIGHT230_RECIPES.values())
    assert len(alternatives)==9 and {r['out'] for r in alternatives}==night230.MATERIALS
    for r in alternatives:
        assert not set(r['cost']) & night230.MATERIALS # no circular rare material dependency
        assert sum(r['cost'].values())>=5
        assert all(cfg.get_material(c) for c in r['cost'])
    assert all(night230.role_roll('SLEEP',0,True,random.Random(n))==({},0,0,False) for n in range(100))


class Always:
    def random(self):return 0.0
    def choice(self,seq):return seq[0]


@pytest.mark.asyncio
async def test_real_rewards_roles_and_personal_choice_replay(test_client,fresh_hut_per_test,monkeypatch):
    client,sessions=test_client
    for flag in ('enable_fate201','enable_siege226','enable_night230'):
        monkeypatch.setattr(settings,flag,True)
    monkeypatch.setattr(settings,'app_env','development')
    monkeypatch.setattr(night230,'rng_for',lambda *a,**k:Always()) # directed award/event, not a frequency estimate
    clock=[HutPhase.DAY,121,'12:00']
    monkeypatch.setattr(service,'compute_msk_cycle',lambda:tuple(clock))
    cid,headers=await make_hero(client,sessions,arm=True)
    peer,peer_headers=await make_hero(client,sessions,arm=False)
    async with sessions() as db:
        c=await db.get(Character,cid);h=await db.get(Hut,c.hut_id);hid=h.id
        h.phase=HutPhase.DAY;h.day_number=121;h.world_flags={};h.door_hp=150
        await db.commit()
    async def posture(role,revision):
        r=await client.post('/night/duty',headers=headers,json={'duty':role,'day':121,'revision':revision});assert r.status_code==200,r.text;return r.json()['snapshot']
    await posture('DOOR_TRAPS',0)
    clock[0]=HutPhase.NIGHT
    async with sessions() as db:
        h=await db.get(Hut,hid,with_for_update=True);service.synchronize_hut_phase(h);await db.commit()
    async def resolve(hour,day=121):
        async with sessions() as db:return await resolve_siege_wave_for_hut(db,hid,hour,expected_day=day)
    assert (await resolve(3,120))['skipped']
    before=await items_by_code(sessions,cid)
    concurrent=await asyncio.gather(resolve(3),resolve(3))
    assert sum(not r.get('skipped') for r in concurrent)==1
    after=await items_by_code(sessions,cid)
    assert after['watch_black_pin']==before['watch_black_pin']+1
    snapshot=(await client.get('/hut/snapshot',headers=headers)).json()
    report=snapshot['hut']['night226'];wave=report['waves'][0]['personal'][str(cid)]
    assert wave['role']=='DOOR_TRAPS' and wave['rewards']=={'watch_black_pin':1} and wave['xp']>0
    pending=report['pendingEvents'][0];assert pending['title']=='Голос за дверью' and set(pending['choices'][0])=={'id','label'}
    peer_report=(await client.get('/hut/snapshot',headers=peer_headers)).json()['hut']['night226']
    assert peer_report['pendingEvents']==[] and str(cid) not in peer_report['waves'][0]['personal']
    body={'eventId':pending['id'],'choiceId':'0'}
    assert (await client.post('/night/event',headers=peer_headers,json=body)).status_code==409
    # Disable new admission, but accepted personal event still drains.
    monkeypatch.setattr(settings,'enable_night230',False)
    done=await asyncio.gather(*[client.post('/night/event',headers=headers,json=body) for _ in range(2)])
    assert all(r.status_code==200 for r in done),[(r.status_code,r.text) for r in done]
    assert done[0].json()['result']==done[1].json()['result']
    assert (await items_by_code(sessions,cid))['watch_black_pin']==after['watch_black_pin']+1
    assert (await client.post('/night/event',headers=headers,json={**body,'choiceId':'1'})).status_code==409
    monkeypatch.setattr(settings,'enable_night230',True)
    snapshot=(await client.get('/hut/snapshot',headers=headers)).json()
    await posture('HEARTH_MEDIC',snapshot['hut']['world_flags']['community_rev'])
    assert not (await resolve(13)).get('skipped')
    snapshot=(await client.get('/hut/snapshot',headers=headers)).json()
    assert snapshot['hut']['night226']['pendingEvents']==[] and snapshot['hut']['night226']['eventReceipts'][0]['id']==pending['id']
    await posture('SLEEP',snapshot['hut']['world_flags']['community_rev'])
    goods=await items_by_code(sessions,cid)
    assert (await resolve(21))['active']==0 and await items_by_code(sessions,cid)==goods
    clock[:]=[HutPhase.DAY,122,'12:00']
    async with sessions() as db:
        h=await db.get(Hut,hid,with_for_update=True);service.synchronize_hut_phase(h);await db.commit()
        count=await db.scalar(text("SELECT count(*) FROM public.shron_fate201_grant WHERE character_id=:c AND grant_key LIKE '230:watch:%'"),dict(c=cid));assert count==2
    morning=(await client.get('/hut/snapshot',headers=headers)).json()['hut']['night226']['morning']
    mine=next(r for r in morning['participants'] if r['id']==str(cid))
    assert mine['roleWaves']=={'DOOR_TRAPS':1,'HEARTH_MEDIC':1} and mine['xp']>0
    assert mine['rewards']=={'watch_black_pin':1,'watch_bitter_root':1}
    assert (await resolve(21)).get('skipped')

@pytest.mark.asyncio
async def test_alternative_workbench_recipe_and_equipment(test_client,fresh_hut_per_test,monkeypatch):
    client,sessions=test_client
    monkeypatch.setattr(settings,'enable_equipment160',True)
    monkeypatch.setattr(settings,'app_env','development')
    cid,headers=await make_hero(client,sessions)
    alternatives=workshop125.NIGHT230_RECIPES
    async with sessions() as db:
        char=await db.get(Character,cid)
        char.skills={**(char.skills or {}),**{'profession_'+j:{'level':4,'exp':36} for j in mastery.rules['names']}}
        room=await db.scalar(select(HutRoom).where(HutRoom.hut_id==char.hut_id,HutRoom.room_code=='cellar_1'));room.is_unlocked=True;room.stations={'workbench':2}
        need=Counter()
        for row in alternatives.values():need.update(row['cost'])
        for row in equipment160.rows(game_data_manager.current).values():
            if row.id in night230.BONUSES:need.update(row.craft.cost)
        # For equipment recipe proof produce all necessary rare materials in
        # separate synthetic setup quantities; alternative recipe consumption
        # checked independently by comparing the actual before/after counts.
        for code,n in need.items():db.add(Item(owner_char_id=cid,hut_id=char.hut_id,template_code=code,quantity=n,category=ItemCategory.RESOURCE))
        await db.commit()
    for ident,row in alternatives.items():
        response=await client.get('/crafting/book',headers=headers);assert response.status_code==200,response.text
        book=response.json();entry=next(r for r in book['workshop125']['recipes'] if r['id']==ident)
        assert entry['ready'] and entry['materialOutput']
        before=await items_by_code(sessions,cid)
        response=await client.post('/crafting/provisions',headers=headers,json={'recipe_id':ident,'version':book['inventory_version']})
        assert response.status_code==200,response.text
        after=await items_by_code(sessions,cid)
        assert after[row['out']]==before[row['out']]+1
        assert all(after[k]==before[k]-n for k,n in row['cost'].items())
    for ident in night230.BONUSES:
        book=(await client.get('/crafting/book',headers=headers)).json()
        response=await client.post('/crafting/gear160',headers=headers,json={'recipe_id':ident,'version':book['inventory_version']})
        assert response.status_code==200,response.text
        item=response.json()['result']['items'][0]
        assert item['equipment160']['id']==ident and item['display_rarity']=='RARE' and item['id']

@pytest.mark.asyncio
async def test_all_personal_scenes_explicit_disjoint_and_state_based(test_client,fresh_hut_per_test,monkeypatch):
    """Both branches of all 12 directed scenarios. Admission state is seeded, not a story-path proof."""
    client,sessions=test_client
    monkeypatch.setattr(settings,'app_env','development')
    monkeypatch.setattr(settings,'enable_siege226',True)
    monkeypatch.setattr(settings,'enable_fate201',True)
    for choice in ('0','1'):
        cid,headers=await make_hero(client,sessions)
        for idx,scene in enumerate(x for x in night230.EVENTS if x[0] not in night230.EVENT_FACTS234):
            eventid=f'200:{idx}:{scene[0]}'
            async with sessions() as db:
                char=await db.get(Character,cid)
                data=night230.ledger(char);data['pending']={'id':eventid,'scene':scene[0]}
                night230.save(char,data)
                # Baseline for first position, real allocated stats and mastery for second.
                if choice=='1':
                    char.skills={**char.skills,fate201.KEY:{'schema':2,'rules_version':fate201.VERSION,'xp':3000,
                       'allocated':{k:4 for k in fate201.STATS},'milestones':[]}}
                if scene[0]=='traveller' and choice=='0':
                    db.add(Item(owner_char_id=cid,hut_id=char.hut_id,template_code='field_wrap',category=ItemCategory.CONSUMABLE,quantity=1))
                # Wounded character temporarily cannot act, but pending survives
                # failed request and ordinary recovery; no auto-expiry.
                if idx==0:char.hp=10
                await db.commit()
            if idx==0:
                body={'eventId':eventid,'choiceId':choice}
                no=await client.post('/night/event',headers=headers,json=body)
                assert no.status_code==409
                async with sessions() as db:
                    char=await db.get(Character,cid);assert night230.ledger(char)['pending']['id']==eventid
                    char.hp=70;await db.commit() # directed recovered-state fixture
            prior=await items_by_code(sessions,cid)
            body={'eventId':eventid,'choiceId':choice}
            r=await client.post('/night/event',headers=headers,json=body);assert r.status_code==200,r.text
            receipt=r.json()['result'];after=await items_by_code(sessions,cid)
            deltas={k:after[k]-prior[k] for k in after.keys()|prior.keys() if after[k]!=prior[k]}
            assert receipt['changes']==deltas and receipt['text'] and receipt['xp']>=0
            assert -5<=receipt['hpDelta']<=0
            assert (await client.post('/night/event',headers=headers,json=body)).json()['result']==receipt
            assert (await items_by_code(sessions,cid))==after
        async with sessions() as db:
            char=await db.get(Character,cid)
            data=night230.ledger(char);assert len(data['receipts'])==12 and len(data['seen'])==12 and data['pending'] is None

@pytest.mark.asyncio
async def test_rare_pin_reinforcement_once_actual_shared_ledger(test_client,fresh_hut_per_test,monkeypatch):
    client,sessions=test_client
    monkeypatch.setattr(settings,'app_env','development')
    monkeypatch.setattr(settings,'enable_siege226',True)
    monkeypatch.setattr(service,'compute_msk_cycle',lambda:(HutPhase.DAY,250,'18:00'))
    cid,headers=await make_hero(client,sessions)
    async with sessions() as db:
        char=await db.get(Character,cid);hut=await db.get(Hut,char.hut_id);hid=hut.id
        hut.phase=HutPhase.DAY;hut.day_number=250;hut.world_flags={};hut.door_hp=150
        hut.shared_storage={'watch_black_pin':2,'dry_branch':3};await db.commit()
    request={'code':'reinforce_watch_pin','revision':0}
    r=await asyncio.gather(*[client.post('/hut/community',headers=headers,json=request) for _ in range(2)])
    assert sorted(x.status_code for x in r)==[200,409]
    async with sessions() as db:
        hut=await db.get(Hut,hid)
        assert hut.door_hp==180 and hut.shared_storage=={'watch_black_pin':1,'dry_branch':3}
        member=hut.world_flags[siege226.KEY]['members'][str(cid)]
        assert member['repair']==30 and member['spent']=={'watch_black_pin':1}
