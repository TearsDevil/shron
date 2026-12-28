"""Natural (no forced world or authored RNG) signed API and economy tests."""
from __future__ import annotations
import json, os, random, time, uuid
from collections import Counter
from copy import deepcopy
import pytest
from sqlalchemy import select
from app.core.config import settings
from app.domains.world import adventure164 as adv, content235236 as c, marineris234w as mar, fate199, fate201, felix212, life153, curse202
from app.models.game import Character,Item,ItemCategory
from .test_content232 import PROFILES,skills_for
from .test_mire060 import game_view,command,ok
from .test_package5_integration import test_client,fresh_hut_per_test,_build_signed_init_data

@pytest.fixture(autouse=True)
def flags(monkeypatch):
    for flag in ('enable_adventure164','enable_world_stories227','enable_road_content232','enable_content235236','enable_marineris234w','five_sparks153_enabled','enable_fate201','enable_decision_memory196'):
        monkeypatch.setattr(settings,flag,True)
    monkeypatch.setattr(settings,'fate201_secret','balance239-synthetic-local-secret-never-live')

SAFE=('расспрос','выслуш','осмотр','посмотр','спрос','помоч','помог','выяс','вернут','полож','поговор','прислуш','подожд','попрос','осторож')
RISK=('удар','схват','укра','выкра','вырв','рван','толк','забрат','прорва','пригроз','выбит','обман')

def choose(rows,mode,rng):
    keys=SAFE if mode=='cautious' else RISK if mode=='aggressive' else ()
    options=[x for x in rows if any(word in x['label'].lower() for word in keys)]
    return rng.choice(options if options and rng.random()<.75 else rows)

async def resident(client,sessions,name,profile,metal,returning):
    token=settings.bot_token
    login=await client.post('/auth/telegram',json={'init_data':_build_signed_init_data(uuid.uuid4().int%(2**50)+1,name,token)})
    assert login.status_code==200,login.text
    payload=login.json();ident=uuid.UUID(payload['snapshot']['me']['id']);headers={'Authorization':'Bearer '+payload['access_token']}
    # A resident profile after the normal onboarding/ordinary road milestone.
    # This is declared directed setup, not a claim to complete the prologue.
    # No story admission, choice, RNG, quest inventory or ending is inserted.
    async with sessions() as db:
        char=await db.get(Character,ident);char.onboarding_step=5;char.hp=100;char.stamina=char.max_stamina
        char.narrative={'version':'0.3.0','resident':True,'room':'izba','road_count':4,'position':[185,765], 'revision':0,'rest':int(time.time()), 'narrative':{'chapter_completed':True,'active_stage':8,'completed_stages':list(range(1,9)),'server_flags':['first_night_survived']}}
        if returning:char.narrative={**char.narrative,felix212.KEY:{'seen':['prior'],'trust':1}}
        char.skills=skills_for(profile);char.appearance={'origin':'craftsman' if name=='experienced' else 'herbalist' if name=='cautious' else 'hunter' if name=='returning' else 'wanderer'}
        for code,quantity in [('dry_branch',3),('bast',2),('scrap_metal',metal)]:
            if quantity:db.add(Item(owner_char_id=ident,hut_id=char.hut_id,category=ItemCategory.RESOURCE,template_code=code,quantity=quantity))
        for tag,code,category,slot,stats in [('boots','bast_lapti',ItemCategory.ARMOR,'BOOTS',{}),('weapon','spiked_club',ItemCategory.WEAPON,'MAIN_HAND',{'dmg_max':15}),('knife','iron_cleaver',ItemCategory.WEAPON,'MAIN_HAND',{'dmg_max':19})]:
            if tag not in profile[3] or (tag=='weapon' and 'knife' in profile[3]):continue
            db.add(Item(owner_char_id=ident,hut_id=char.hut_id,category=category,template_code=code,quantity=1,equipped_slot=slot,durability=40,max_durability=40,genetics={'stats':stats}))
        await db.commit()
    return ident,headers

async def wait_at_home(sessions,ident):
    # Age only the rest clock in this isolated test. The actual server's rest
    # command settles normal healing and energy; do not set the result values.
    async with sessions() as db:
        char=await db.get(Character,ident);raw=deepcopy(char.narrative)
        raw['rest']=int(time.time())-3600
        char.narrative=raw;await db.commit()

@pytest.mark.asyncio
async def test_natural_signed_journeys(test_client,fresh_hut_per_test,monkeypatch):
    monkeypatch.setattr(settings,'bot_token','123456:SHRON239_SYNTHETIC_TOKEN')
    monkeypatch.setattr(settings,'app_env','production')
    client,sessions=test_client
    profiles=[('novice',PROFILES[0],0,'random'),('cautious',PROFILES[2],1,'cautious'),('aggressive',PROFILES[3],1,'aggressive'),('experienced',PROFILES[-1],3,'random'),('returning',PROFILES[5],3,'cautious')]
    all_reports=[]
    for index,(name,profile,metal,mode) in enumerate(profiles):
        ident,h=await resident(client,sessions,name,profile,metal,name=='returning')
        rng=random.Random(239000+index);counts=Counter();ends=Counter();receipts=0;failure=[];first={};saved_stage=None
        for trip in range(1,31):
            await wait_at_home(sessions,ident)
            state=await game_view(client,h)
            if state.get('edge'):state=await ok(client,h,state,'home')
            # Explicit native command reconciles elapsed recovery; any refusal
            # remains visible and is not bypassed by modifying HP or items.
            rest=await command(client,h,state['revision'],'rest')
            if rest.status_code!=200:failure.append(('rest',rest.status_code));break
            state=rest.json();counts['rested']+=1
            use_edge=trip%3==1
            depart='depart:overgrown_edge' if use_edge else 'depart:road:0:0'
            entered=await command(client,h,state['revision'],depart)
            if entered.status_code!=200:
                failure.append((depart,entered.status_code,entered.text[:200]));continue
            state=entered.json();counts['trips']+=1
            for step in range(80):
                e=state.get('edge')
                if not e:break
                if e.get('enemy'):
                    # A cautious retreat is a real game action, not a forced
                    # encounter roll or administratively granted victory.
                    counts['retreat_combat']+=1;state=await ok(client,h,state,'home');break
                if e.get('event'):
                    authored=e.get('adventure164')
                    rows=[x for x in e['event']['choices'] if not x.get('unavailable') and x.get('stamina_cost',0)<=e.get('energy',0) and all(e.get('stock',{}).get(k,0)>=v for k,v in x.get('supplies',{}).items())]
                    if not rows:state=await ok(client,h,state,'home');break
                    selected=choose(rows,mode,rng);previous=state
                    state=await ok(client,h,state,selected['id']);counts['choices']+=1
                    if authored and (authored['storyId'] in c.IDS or mar.is_story(authored['storyId'])):
                        counts['target_choices']+=1
                        receipt=(state.get('edge') or {}).get('decisionResult163') or state.get('decisionResult163')
                        if receipt:
                            assert receipt['text'];receipts+=1
                            if end:=receipt.get('endingId'):
                                ends[authored['storyId']+':'+end]+=1
                                duplicate=await command(client,h,previous['revision'],selected['id'])
                                assert duplicate.status_code==200
                                again=(duplicate.json().get('edge') or {}).get('decisionResult163')
                                if again:assert again==receipt
                        # Test real pause/resume once per profile, after one
                        # accepted new-story decision and before ending.
                        if not saved_stage and (state.get('edge') or {}).get('adventure164'):
                            active=state['edge']['adventure164'];saved_stage=(active['storyId'],active['stage']);state=await ok(client,h,state,'home');counts['paused']+=1;break
                    continue
                offer=e.get('adventureOffer164')
                if offer:
                    sid=offer['id'].removeprefix(adv.OPEN)
                    if sid in c.IDS or mar.is_story(sid):first.setdefault(sid,trip)
                    state=await ok(client,h,state,offer['id']);counts['offers']+=1
                    if saved_stage and (sid==saved_stage[0]):
                        assert state['edge']['adventure164']['stage']==saved_stage[1]
                        counts['resumes']+=1;saved_stage=('done','done')
                    continue
                if use_edge:
                    if e.get('exhausted') or len(e.get('visited',[]))>=2:state=await ok(client,h,state,'home');break
                    state=await ok(client,h,state,'explore')
                elif e.get('complete') or not e.get('paths') or e.get('energy',0)<e.get('step',2):
                    state=await ok(client,h,state,'home');break
                else:state=await ok(client,h,state,e['paths'][0]['id'])
            if state.get('edge'):state=await ok(client,h,state,'home')
        async with sessions() as db:
            char=await db.get(Character,ident);raw=char.narrative;ledger=raw.get(adv.STATE,{})
            gifts=mar.read(raw)['gifts'];assert len(set(gifts))==len(gifts)
            inventory=(await db.scalars(select(Item).where(Item.owner_char_id==ident))).all()
            totals=Counter()
            for i in inventory:totals[i.template_code]+=i.quantity
            assert all(totals['story_marineris_'+gift]<=1 for gift in mar.GIFTS)
            all_reports.append(dict(profile=name,counters=dict(counts),first_offer=first,endings=dict(ends),receipts=receipts,gifts=gifts,inventory=dict(totals),xp=fate201.profile(char)['xp'],hp=char.hp,stamina=char.stamina,failures=failure))
    print('NATIVE239',json.dumps(all_reports,ensure_ascii=False))
    if dest:=os.environ.get('SHRON239_NATIVE_OUT'):
        from pathlib import Path
        Path(dest).write_text(json.dumps(all_reports,ensure_ascii=False,indent=2)+'\n')
    assert any(c.IDS.intersection(r['first_offer']) for r in all_reports),all_reports
    assert any(mar.key('meet') in r['first_offer'] for r in all_reports),all_reports
    assert all(r['counters'].get('target_choices',0)>0 for r in all_reports),all_reports
    assert all(r['receipts']>0 for r in all_reports),all_reports


def make_actor(allocated=None,origin='wanderer',skills=None):
    return Character(id=uuid.uuid4(),name='local',narrative={},onboarding_step=5,appearance={'origin':origin},hp=100,max_hp=100,stamina=40,max_stamina=100,skills={fate201.KEY:{'schema':2,'rules_version':fate201.VERSION,'xp':fate199.THRESHOLDS[4],'allocated':{s:(allocated or {}).get(s,0) for s in fate199.STATS},'milestones':[]},**(skills or {})})


def test_skill_gear_and_gift_comparison():
    plain=make_actor();trained=make_actor({'intellect':2},origin='craftsman')
    assert c.check_threshold(trained,{},'разум/профессия')>c.check_threshold(plain,{},'разум/профессия')
    assert c.check_threshold(plain,{'adventureGear164':['EQUIP_ARMOR']},'выносливость')>c.check_threshold(plain,{},'выносливость')
    unhurt=c.check_threshold(plain,{},'разум')
    plain.narrative={fate201.CONDITIONS:{'step':0,'curses':{'crooked_sight':{'until_step':2,'until_at':int(time.time())+3600}}}}
    assert c.check_threshold(plain,{},'разум')<unhurt
    plain.narrative={}
    assert c.check_threshold(plain,{'adventureAir164':{'weather':'storm'}},'погода')<c.check_threshold(plain,{},'погода')
    state=mar.read({});normal=mar.challenge_probability(plain,{},state,'Разум','bell',set())
    assert mar.challenge_probability(trained,{},state,'Разум','bell',set())>normal
    assert mar.challenge_probability(plain,{},state,'Разум','bell',{'story_marineris_thread'})>normal
    assert mar.challenge_probability(plain,{},state,'Разум','bell',{'story_marineris_fur'})==normal
    assert mar.challenge_probability(plain,{},dict(state,bruise=2),'Разум','bell',set())<normal
    assert mar.challenge_probability(plain,{'adventureGear164':['EQUIP_LIGHT_SOURCE']},state,'Разум','bell',set())>normal


def test_repeat_warmth_bound_and_gift_nonduplication():
    char=make_actor();raw={'journeys':4};char.narrative=raw;edge={'bag':{},'adventureGear164':[]}
    mar.effect(char,raw,edge,{},dict(tags=['warm','thread'],test=None,root='visit',node='visit'),[])
    assert char.stamina==46
    before=char.stamina
    mar.effect(char,raw,edge,{'lastEnding':'prior'},dict(tags=['warm','thread'],test=None,root='visit',node='visit'),[])
    assert char.stamina-before==3
    assert edge['bag']['story_marineris_thread']['qty']==1
