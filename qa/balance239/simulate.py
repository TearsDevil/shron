"""Paired, unforced resolver/effect simulations; never authenticates in Production.

Run from backend with GAME_DATA_DIR=../game_data and a synthetic FATE201_SECRET.
The policy only sees choices admitted by native requirements, never destinations,
reward tables or hidden rolls. Native effects apply to real Character/Item ORM
objects. DB deletion is simulated in memory (quantity=0). XP is projected from
native road_quality and repeat caps, not claimed in the database. Frequency
is measured at the actual pin/offer entry on completed *eligible* road slots;
non-target stories are passed over, not synthetically 'completed'. Separate
native HTTP tests exercise the full persistence and XP ledger.
"""
from __future__ import annotations
import argparse, asyncio, json, os, random, statistics, uuid
from collections import Counter
from pathlib import Path
from app.core.config import settings
from app.domains.world import adventure164 as adv, content235236 as legacy, content232, marineris234w as mar, fate199, fate201, felix212, weather130, xp203, attributes203
from app.models.game import Character, Item, ItemCategory
from app.domains.crafting import mastery

PROFILES={
    'novice':(1,[3]*6,'wanderer',(),(),0,'random'),
    'cautious':(4,[3,4,4,5,5,3],'herbalist',('herbalist',),('boots',),1,'cautious'),
    'aggressive':(5,[7,5,5,3,3,3],'rogue_guardsman',(),('weapon','armor'),1,'aggressive'),
    'experienced':(10,[5,7,6,7,5,6],'craftsman',('carpenter','smith'),('boots','weapon','armor','tool'),5,'random'),
    'returning':(9,[3,4,5,7,7,6],'hunter',('hunter',),('boots','weapon'),3,'cautious'),
}
GEAR={
    'boots':('bast_lapti','ARMOR','BOOTS',{}),
    'weapon':('spiked_club','WEAPON','MAIN_HAND',{'dmg_max':15}),
    'armor':('hide_coat','ARMOR','BODY',{'armor':5}),
    'tool':('stone_axe','TOOL','BELT',{}),
}
TARGETS=set(legacy.IDS)

class InMemoryDB:
    async def delete(self,item): assert item.quantity==0

DB=InMemoryDB()


def profile(name,seed):
    lvl,stats,origin,jobs,gear,metal,_=PROFILES[name]
    ident=uuid.uuid5(uuid.NAMESPACE_URL,f'shron239:{name}:{seed}')
    p={'schema':2,'rules_version':fate201.VERSION,'xp':fate199.THRESHOLDS[lvl-1], 'allocated':dict(zip(fate199.STATS,[s-3 for s in stats])), 'milestones':[]}
    raw={'resident':True,'journeys':0,'road_count':4,'road_turn':0,'onboarding_completed':True}
    if name=='returning':raw[felix212.KEY]={'seen':['prior'],'trust':1}
    char=Character(id=ident,name=name,onboarding_step=5,appearance={'origin':origin},skills={fate201.KEY:p,**{f'profession_{j}':{'exp':mastery.thresholds[1]} for j in jobs}},narrative=raw,hp=100,max_hp=100,stamina=70,max_stamina=100,biography_log=[],traits={})
    items=[]
    for code,quantity in (('scrap_metal',metal),('dry_branch',3),('bast',2)):
        if quantity:items.append(Item(id=uuid.uuid5(ident,code),template_code=code,category=ItemCategory.RESOURCE,quantity=quantity,durability=0,max_durability=0,genetics={}))
    for key in gear:
        code,category,slot,stats=GEAR[key]
        items.append(Item(id=uuid.uuid5(ident,code),template_code=code,category=ItemCategory[category],quantity=1,equipped_slot=slot,durability=20,max_durability=20,genetics={'stats':stats}))
    return char,items

# Only words available to the player. The random selection within plausible
# options is deliberately imperfect, preserving uncertain/negative outcomes.
SAFE=('расспрос','выслуш','осмотр','посмотр','спрос','помоч','помог','выяс','вернут','полож','поговор','прислуш','подожд','попрос','осторож')
RISK=('удар','схват','укра','выкра','вырв','рван','толк','забрат','прорва','пригроз','выбит','обман','поджеч','сжеч','рогатин')

def pick(choices,mode,rng):
    preferred=SAFE if mode=='cautious' else RISK if mode=='aggressive' else ()
    pool=[x for x in choices if any(v in x['label'].lower() for v in preferred)]
    return rng.choice(pool if pool and rng.random()<.75 else choices)


def stock(items): return Counter({i.template_code:i.quantity for i in items if i.category==ItemCategory.RESOURCE})

def edge_for(char,items,region,seed):
    edge={adv.MARK:True,content232.MARK:True,'bag':{},'wounds':0,'sick':False,'bleed':False,'curse':0,'solved':1,'resolved232':1,'adventureAir164':weather130.conditions(1760000000+seed*720).public(),'notice':'','journey094':{'spent':{},'hpLost':0,'staminaSpent':0}}
    adv.refresh(items,edge)
    return edge

def threshold_for_metrics(char,edge,test):
    if hasattr(legacy,'check_threshold'):
        return legacy.check_threshold(char,edge,test)
    # Prior exact scoring, only for baseline telemetry, not resolver execution.
    def score(k):
        if k in legacy.STATS:return 3+attributes203.excess(char,legacy.STATS[k])
        if k=="скрытая удача":return 3+fate199.sealed_luck(fate201.secret(),char.id)
        if k=="погода":return 1 if edge['adventureAir164']['weather'] in {'rain','storm'} else 3
        if k=="профессия":return max(3,*[mastery.level(mastery.experience(char,x)) for x in ('carpenter','tanner','herbalist')])
        return 3
    gear=set(edge.get('adventureGear164',()))
    scores=[score(x)-3+int(x=='сила' and 'EQUIP_WEAPON' in gear or x=='ловкость' and 'CONTENT232_BOOTS' in gear) for x in test.split('/')]
    return min(90,max(10,56+sum(scores)/len(scores)*6+min(10,fate199.level_for(fate201.profile(char)['xp'])-1)))

async def play(char,items,story,edge,rng,mode,stamp,*,limit=150):
    raw=char.narrative
    ledger=raw.setdefault(adv.STATE,{})
    saved=ledger.setdefault(story['id'],{'firstSeenAt':stamp,'endings':[]})
    # The simulation models the actual reopen reset of temporary stage claims.
    if saved.get('lastEnding') and not saved.get('stage'):
        saved.update(flags=[],decisions=[],effectClaims232=[],stage=story['start_scene'])
    else:saved.setdefault('stage',story['start_scene']);saved.setdefault('flags',[]);saved.setdefault('decisions',[])
    edge[adv.SCENE]={'id':story['id'],'stage':saved['stage']};edge['sideUsed164']=True
    hp0,st0=char.hp,char.stamina;old=stock(items);dur0=sum(i.durability for i in items)
    seen=Counter();checks=Counter();decisions=0;ending=None;stall=None
    for _ in range(limit):
        opened=adv.current(raw,edge,story['region'])
        if not opened:stall='missing_current';break
        _,_,scene=opened
        adv.refresh(items,edge)
        choices=[x for x in scene['choices'] if not adv.requirement(char,edge,saved,x)]
        if not choices:stall='no_choice';break
        key=(scene['id'],tuple(saved['flags']),edge['stock235236'])
        seen[key]+=1
        # On repeated content prefer a different visible choice, just as a
        # player notices an unproductive loop. Still not a lookahead.
        if seen[key]>1:
            done={d['choiceId'] for d in saved['decisions'] if d['stageId']==scene['id']}
            choices=[x for x in choices if x['id'] not in done] or choices
        choice=pick(choices,mode,rng);decisions+=1
        if story['id'] in TARGETS and 'source235236' in choice:
            original=choice['source235236']
            choice=legacy.resolve(char,edge,saved,choice)
            if original.get('test'):
                checks['checks']+=1
                roll=fate199.stable_number(fate201.secret(),"235236-check",char.id,saved['firstSeenAt'],original['id'])%100
                fail=roll>=threshold_for_metrics(char,edge,original['test'])
                checks['raw_roll_fail']+=int(fail)
                # C02_C also has the actual acquaintance/death gate; several
                # authored checks have identical destination on both outcomes.
                if original['id']=='C02_C':
                    relation=felix212.read(raw)
                    checks['friend_gate_fail']+=int(not fail and (not (relation['seen'] or relation['trust'] or relation['debts']) or relation['dead']))
                checks['equal_destinations']+=int(original['fail']==original['to'])
                checks['route_matches_fail_destination']+=int((choice['next_scene'] or choice['ending_id'])==original['fail'])
        await adv._effects(DB,char,raw,edge,items,saved,story,choice['id'],choice['effects'])
        saved['flags']=choice.get('replaceFlags235236',sorted(set(saved['flags'])|set(choice['set_flags'])))
        saved['decisions'].append({'stageId':scene['id'],'choiceId':choice['id']})
        if choice['ending_id']:
            ending=next(x for x in story['endings'] if x['id']==choice['ending_id'])
            if char.hp>0:await adv._effects(DB,char,raw,edge,items,saved,story,ending['id'],ending.get('effects',[]))
            if char.hp>0:await adv._reward(DB,char,raw,edge,items,saved,story,ending.get('reward'))
            break
        if char.hp<=0:stall='defeat';break
        saved['stage']=choice['next_scene'];edge[adv.SCENE]['stage']=saved['stage']
    if not ending and not stall:stall='limit'
    xp=0
    if ending and char.hp>0:
        quality=xp203.road_quality(ending)
        if quality and not saved.get('rewarded'):
            xp=xp203.SOURCES['adventure'][0]//(1 if quality=='full' else 2) # excludes shared 5 XP repeat-day bucket
        saved['rewarded']=True;saved.setdefault('endings',[]).append(ending['id']);saved['lastEnding']=ending['id'];saved.pop('stage',None)
    elif ending:
        stall='defeat'
    end_id=ending['id'] if ending else ''
    spent=old-stock(items);bag=Counter({k:v['qty'] for k,v in edge['bag'].items()})
    # The projection models settlement at home; native HTTP tests verify that
    # transaction separately. It does not grant XP/advance the player here.
    for code,qty in bag.items():
        item=next((x for x in items if x.template_code==code and x.category==ItemCategory.RESOURCE),None)
        if item:item.quantity+=qty
        else:items.append(Item(id=uuid.uuid5(char.id,code),template_code=code,category=ItemCategory.RESOURCE,quantity=qty,durability=0,max_durability=0,genetics={}))
    return dict(ending=end_id,stall=stall,decisions=decisions,hp_loss=hp0-char.hp,stamina_delta=char.stamina-st0,durability_loss=dur0-sum(i.durability for i in items),xp=xp,spent=dict(spent),gained=dict(bag),checks=dict(checks))


def aggregate(rows):
    count=len(rows)
    d=dict(runs=count,endings=dict(Counter(x['ending'] for x in rows)),stalls=dict(Counter(x['stall'] for x in rows if x['stall'])))
    for k in ('decisions','hp_loss','stamina_delta','durability_loss','xp'):
        ns=[r[k] for r in rows];d[k]={'mean':round(statistics.mean(ns),3),'min':min(ns),'max':max(ns)}
    for k in ('spent','gained','checks'):
        totals=Counter()
        for row in rows:totals.update(row[k])
        d[k]=dict(totals)
    return d

async def main(args):
    for flag in ('enable_road_content232','enable_content235236','enable_marineris234w','enable_adventure164','five_sparks153_enabled','enable_fate201','enable_world_stories227'):
        setattr(settings,flag,True)
    stats={};frequency={}
    for name in PROFILES:
        mode=PROFILES[name][-1];result={}
        for sid in sorted(TARGETS):
            story=adv.catalogue({})[sid];rows=[]
            for seed in range(args.seeds):
                char,items=profile(name,seed);char.narrative['journeys']=1
                rows.append(await play(char,items,story,edge_for(char,items,story['region'],seed),random.Random(seed),mode,1760100000+seed*19))
            result[sid]=aggregate(rows)
        # Natural shared scheduler. A precompleted ordinary mandatory cohort
        # is NOT fabricated; use a resident ledger without active progression
        # and pass over non-target encounters. Cycling actual region slots
        # provides a reproducible lower-pressure comparison, not a whole game.
        mar_rows=[];offered=Counter();complete=Counter();gifts=Counter();first=[];missed=[]
        for seed in range(args.frequency_seeds):
            char,items=profile(name,seed);raw=char.narrative;rng=random.Random(seed+31415)
            first_meet=None
            for turn in range(1,args.trips+1):
                raw['journeys']=turn;raw['road_turn']=turn
                char.hp=max(char.hp,65);char.stamina=60 # comparable start after ordinary rest and road step, not free live recovery
                region=(mar.EDGE if turn%5==1 or turn%5==2 else mar.MIRE if turn%5==0 else mar.WOODS)
                edge=edge_for(char,items,region,seed*71+turn)
                content232.pin(char,raw,edge,region)
                story=adv.offer(char,raw,edge,region)
                if not story:offered['none']+=1;continue
                sid=story['id'];offered[sid]+=1
                if sid not in TARGETS and not mar.is_story(sid):continue
                row=await play(char,items,story,edge,rng,mode,1760100000+seed*271+turn*19)
                if row['ending']:complete[sid]+=1
                if mar.is_story(sid):
                    mar_rows.append(row)
                    if sid==mar.key('meet') and row['ending'] and first_meet is None:first_meet=turn
            if first_meet is not None:first.append(first_meet)
            else:missed.append(seed)
            gifts.update(mar.read(raw)['gifts'])
        frequency[name]=dict(eligible_slots=args.frequency_seeds*args.trips,offered=dict(offered),completed=dict(complete),first_meet={'n':len(first),'median':statistics.median(first) if first else None,'max':max(first,default=None),'not_met':len(missed)},unique_gifts=dict(gifts),marineris_effects=aggregate(mar_rows) if mar_rows else {})
        stats[name]=result
    payload=dict(method=__doc__,seed_count=args.seeds,frequency_actors=args.frequency_seeds,frequency_trips=args.trips,profiles=PROFILES,paths=stats,frequency=frequency)
    Path(args.output).write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n')
    for name, rows in stats.items():
        print(name,[(k,v['stalls'],v['hp_loss']['mean'],v['xp']['mean'],v['gained']) for k,v in rows.items()],frequency[name]['first_meet'])

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--seeds',type=int,default=400);parser.add_argument('--frequency-seeds',type=int,default=100);parser.add_argument('--trips',type=int,default=60);parser.add_argument('--output',required=True)
    asyncio.run(main(parser.parse_args()))
