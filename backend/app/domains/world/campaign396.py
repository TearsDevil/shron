"""Author campaign adapter, only native adventure164 admissions and choices.
No client-supplied facts, no parallel quest ledger. Unknown predicates fail closed.
"""
from app.core.config import settings
from app.domains.world import fate200,pack261
from app.models.game import Item,ItemCategory,ItemRarity
import uuid
STAGES=(353,354,355,356,357,358,359)
STATE='roadStories164'
PREFIX='FLAG_CAM396_'

def flags(saved):return {x.removeprefix(PREFIX) for x in saved.get('flags',()) if x.startswith(PREFIX)}
def row(raw,stage):return (raw.get(STATE) or {}).get('ADV_357_D' if stage==357 else f'ADV_{stage}_CAMPAIGN',{})
def confirmed(raw,stage):return {x.removeprefix(PREFIX) for x in row(raw,stage).get('lastFlags227',()) if x.startswith(PREFIX)}
def continuation(raw,id):
    if id=="ADV_353_COPY":
        p=row(raw,353);return bool(p.get("stage") and "measure" in flags(p) and p.get("pot396",{}).get("holder")=="hero" and not p.get("copy396"))
    if id=="ADV_357_CARE":
        d=row(raw,357);return d.get("lastEnding")=="END_357_SAPLING" and bool(d.get("sapling396")) and len(d.get("care396",[]))<2
    return False

def eligible(raw,story,edge):
    # Each stage explicitly opts into admission only after implementing native rules.
    if story['id']=='ADV_353_COPY':
        p=row(raw,353);return bool(p.get('stage') and 'measure' in flags(p) and p.get('pot396',{}).get('holder')=='hero' and not p.get('copy396'))
    if story.get('author323t')==359:
        from app.domains.world import banks281
        return bool((raw.get(banks281.KEY) or {}).get('node')=='done' and (raw.get(banks281.KEY) or {}).get('ending') in banks281.book()['ends'] and (raw.get(STATE) or {}).get('ADV_333_CONVOY',{}).get('lastEnding')=='C_READY' and edge.get('solved'))
    if story.get('character358'):
        from app.domains.world import character358
        return character358.eligible(raw,story)
    if story['id']=='ADV_357_BERCH':return bool(raw.get('road_count') or raw.get('journeys'))
    if story['id']=='ADV_357_D':return bool((raw.get(STATE) or {}).get('ADV_357_BERCH',{}).get('lastEnding')=='END_357_BARK' and edge.get('solved'))
    if story['id']=='ADV_357_CARE':
        d=row(raw,357);return d.get('lastEnding')=='END_357_SAPLING' and d.get('sapling396') and len(d.get('care396',[]))<2 and int(raw.get('journeys',0))>max(d.get('care396',[-1]) or [-1])
    if story.get('author323t')==356:
        import math
        from app.domains.world.navigation_030 import LIVING_IZBA_NAVMESH
        pos=raw.get('position') or []
        return len(pos)==2 and math.dist(pos,LIVING_IZBA_NAVMESH.waypoints['wp_stove'])<=100
    if story.get('author323t')==355:return bool(raw.get('road_count') or raw.get('journeys'))
    if story.get('author323t') in (353,354):
        return bool(raw.get('road_count') or raw.get('journeys')) and bool(edge.get('solved'))
    return False

POT='story_campaign396_pot'
COPY='story_campaign396_copy'
SAPLING='story_campaign396_sapling'
AXES={'wood_axe','iron_axe'} # No substitution for the existing mining pickaxe or protected relic.

def external(char,saved,edge,key):
    f=flags(saved); stock=edge.get('campaign396Stock',{}); physical=edge.get('campaign396Physical',{})
    if key=='copyReady':
        p=row(char.narrative or {},353);return bool(edge.get('campaign396Hearth') and stock.get('dry_branch',0)>0 and p.get('pot396',{}).get('uuid')==physical.get('pot') and not p.get('copy396'))
    if key=='space':return physical.get('space',False) and not saved.get('pot396')
    if key=='potHeld':return saved.get('pot396',{}).get('holder')=='hero' and physical.get('pot')==saved['pot396']['uuid']
    if key=='rope':return stock.get('rope261',0)>0
    if key=='anchor':return 'fix' in f or 'door' in f or 'bypass' in f or 'stamp' in f or 'ledger' in f or 'visit' in f
    if key=='axe':return bool(physical.get('axe'))
    if key=='strap':return bool(saved.get('axe396') and physical.get('axe')==saved['axe396'])
    if key=='avdotya':return bool(f & {'returned','nights','confession'}) and 'rift' not in f
    if key=='bothConsent':return 'visit' in f and 'rift' not in f and bool(f & {'returned','confession','witness'})
    if key=='newPot':return bool(saved.get('copy396') and physical.get('copy')==saved['copy396'])
    if key=='independent':return bool(f & {'tag','witness'})
    if key=='request':return bool(f & {'returned','witness','confession'}) and 'rift' not in f
    if key=='tow':return stock.get('bast',0)>0
    if key in {'matched','cargoPay','braceStock','testedBrace','relief','pair','shiftPeople','keeperPerson','shifts','channels','keeper','dryRoad','release'} or key.startswith('effort'):
        from app.domains.world import convoy333,character358
        raw=char.narrative or {};cv=(raw.get(STATE) or {}).get(convoy333.ID,{})
        cf=set(cv.get('lastFlags227',[]));m=confirmed(raw,354);plan=convoy333.plan(raw)
        if key.startswith('effort'):return char.stamina>=int(key[6:])
        if key in ('matched','pair'):return bool(plan.get('transfer') and 'FLAG_VERIFIED_PATH' in cf)
        if key=='cargoPay':return bool(saved.get('cargoPaid396') or stock.get('dry_branch',0)>=2)
        if key=='braceStock':return stock.get('scrap_metal',0)>0 and stock.get('bast',0)>0
        if key=='testedBrace':return 'braceTest' in f
        if key=='relief':return char.stamina>=4
        if key=='shiftPeople':return {'FLAG_GUIDE','FLAG_LEADER'}<=cf and bool(plan.get('guide') and plan.get('leader'))
        if key=='keeperPerson':return bool(cf & {'FLAG_LEADER','FLAG_ARTEL'})
        if key=='shifts':return 'shifts' in f
        if key=='channels':return {'dry','pipe','orders'}<=m and 'postLost' not in m
        if key=='keeper':return 'keeper' in f
        if key=='dryRoad':return bool(plan.get('path') or 'FLAG_SCOUTED' in cf and 'postLost' not in m)
        if key=='release':return {'evacuated','release'}<=f
    if key.startswith('habit_'):
        from app.domains.world import character358
        return character358.active(char.narrative or {},key.removeprefix('habit_')) and char.stamina>=2
    if key=='recognize358':
        from app.domains.world import character358
        ident=(edge.get('adventure164') or {}).get('id','').removeprefix('ADV_358_').lower()
        return bool(character358.evidence(char.narrative or {},ident)) and not character358.learned(char.narrative or {},ident) and (ident!='keeper' or physical.get('space',False))
    if key.startswith('origin_'):
        return (getattr(char,'appearance',None) or {}).get('origin')==key.removeprefix('origin_')
    if key=='landlady':return 'landlady' in f
    if key=='sponsor':return 'sponsor' in f
    if key=='buyer':return 'buyer' in f
    if key=='permission':return 'permission' in f and physical.get('space',False) and not saved.get('sapling396')
    if key=='witness':return bool(f & {'hunter_d','craftsman_c','wanderer_c','wanderer_d','herbalist_d','rogue_guardsman_c','fisherman_c','receipt'})
    if key=='careReady':
        d=row(char.narrative or {},357);return physical.get('sapling')==d.get('sapling396') and bool(d.get('sapling396')) and char.stamina>=2 and int((char.narrative or {}).get('journeys',0))>max(d.get('care396',[-1]) or [-1])
    if key=='lanternGlass':return False # no native lantern/glass recipe; do not sell useless quest currency
    if key=='canPay':return stock.get('scrap_metal',0)>0
    if key=='studentConsent':return 'studentConsent' in f
    if key=='bench':return bool(edge.get('campaign396Bench'))
    if key=='borislav':
        from app.domains.world import content232
        return content232.ready_hero(char,char.narrative or {})
    if key=='ash':return stock.get('ash_dust',0)>0
    if key=='ration':return stock.get('trail_ration',0)>0
    if key=='ownerConsent':return 'ownerConsent' in f
    if key=='intact':return 'dry' in f and 'spoiled' not in f
    if key=='carter':
        from app.domains.world import convoy333
        return convoy333.plan(char.narrative or {}).get('guide',False) or bool((char.narrative or {}).get('cargo350Witness'))
    return False

def allowed(char,saved,req,edge):
    f=flags(saved)
    if req.startswith('@'):return external(char,saved,edge,req[1:])
    if req.startswith('!'):return req[1:] not in f
    return req in f

def refresh(items,edge):
    rows=[i for i in pack261.items_available(edge,items) if i.quantity>0 and not fate200.protected(i)]
    edge['campaign396Stock']={k:sum(i.quantity for i in rows if i.template_code==k and i.category in (ItemCategory.RESOURCE,ItemCategory.CONSUMABLE)) for k in ('rope261','bast','ash_dust','trail_ration','scrap_metal','dry_branch')}

    from app.domains.world.mire063 import CARRY_LIMIT
    all_rows=[i for i in items if i.quantity>0]
    edge['campaign396Physical']={'space':sum(not i.equipped_slot for i in all_rows)<CARRY_LIMIT,
        'sapling':next((str(i.id) for i in all_rows if i.template_code==SAPLING),None),'pot':next((str(i.id) for i in all_rows if i.template_code==POT),None),'copy':next((str(i.id) for i in all_rows if i.template_code==COPY),None),
        'axe':next((str(i.id) for i in rows if i.template_code in AXES and i.category in (ItemCategory.TOOL,ItemCategory.WEAPON) and i.durability>0 and not i.equipped_slot),None)}

def scene(raw,story,saved,sc,edge):
    if story.get('author323t')==356 and sc['id']=='I1':
        from app.domains.world import sparks153,life153
        actual=sparks153.public(raw,now=life153.now()); prior=(raw.get(sparks153.KEY) or {})
        detail=' Искр сейчас: '+str(actual['sparks'])+' из '+str(actual['maxSparks'])+'.'
        if any(len(x)>1 and x[1]=='death' for x in prior.get('outcomes',[])):detail+=' Один из швов уже остывал после настоящей гибели.'
        if actual['sparks']>prior.get('sparks',actual['sparks']):detail+=' На стекле на миг появилось дыхание изнутри: искра восстановилась.'
        sc={**sc,'text':sc['text']+detail}
    if story.get('author323t')==355 and sc['id']=='H3':
        sc={**sc,'text':sc['text']+' Сюда нужно прийти в Сырую клеть; разговор можно отложить.'}
    if story.get('author323t')==353:
        f=flags(saved)
        if sc['id']=='P1' and 'mitten' in f:
            sc={**sc,'text':'На ветке теперь висит детская варежка. '+sc['text'], 'choices':[c for c in sc['choices'] if c['id']!='P1.04']}
        if sc['id']=='P5' and 'rift' in f:
            sc={**sc,'text':sc['text']+' Авдотья не пришла. Место можно показать Бориславу; он не выдаст неизвестное за доказанный факт.'}
    return sc

def resolve(raw,story,saved,choice):return choice

def start(raw,story,saved):
    saved['campaign396']=1
    from app.domains.world import wisdom266
    wisdom266.mark(raw,'campaign396')

async def effect(db,char,raw,edge,items,saved,story,choice,fx):
    from app.domains.world import survival as core,encounters334
    core.check(story.get('campaign396') and fx.get('action')==choice,'Неверное действие предания')
    if fx.get('kind')=='pay':
        return await encounters334.pay(db,char,raw,edge,items,saved,fx)
    kind=fx.get('kind')
    if kind=='pot_take':
        core.check(external(char,saved,edge,'space'),'Для горшка нужно место')
        uid=uuid.uuid5(char.id,'campaign396:pot')
        core.check(not any(i.id==uid for i in items),'Горшок уже записан')
        item=Item(id=uid,owner_char_id=char.id,hut_id=char.hut_id,template_code=POT,category=ItemCategory.QUEST,quantity=1,durability=1,max_durability=1,rarity=ItemRarity.COMMON,genetics={'custom_name':'Свадебный горшок Авдотьи','protected':True,'unique':True,'campaign396':{'source':'P1.01'}})
        db.add(item); items.append(item); await db.flush();saved['pot396']={'uuid':str(uid),'holder':'hero'}
    elif kind=='pot_return':
        core.check(external(char,saved,edge,'potHeld'),'Горшка больше нет при тебе')
        item=next(i for i in items if str(i.id)==saved['pot396']['uuid']);item.quantity=0;await db.delete(item);saved['pot396']['holder']='avdotya'
    elif kind=='rope_use':
        core.check(external(char,saved,edge,'rope') and external(char,saved,edge,'anchor'),'Нужна верёвка и опора')
        rope=next(i for i in pack261.items_available(edge,items) if i.template_code=='rope261' and i.quantity>0 and not fate200.protected(i));saved['rope396']=str(rope.id)
    elif kind=='axe_offer':
        core.check(external(char,saved,edge,'axe'),'Нет подходящего инструмента');saved['axe396']=edge['campaign396Physical']['axe']
    elif kind in ('axe_loss','axe_recover'):
        item=next((i for i in items if str(i.id)==saved.get('axe396') and i.template_code in AXES and not i.equipped_slot and not fate200.protected(i)),None)
        core.check(item is not None,'Инструмента больше нет при тебе')
        if kind=='axe_loss':item.quantity=0;await db.delete(item);saved['axeLost396']=str(item.id)
        else:item.durability=max(0,item.durability-1)
    elif kind=='copy_fire':
        from sqlalchemy import select
        from app.models.game import Hut
        from app.domains.hut import hearth
        import time
        p=row(raw,353)
        hut=await db.scalar(select(Hut).where(Hut.id==char.hut_id).with_for_update())
        core.check(hut is not None and hearth.public(hut.world_flags or {},int(time.time()))['state'] in ('burning','dying'),'Печь остыла')
        core.check(p.get('stage') and 'measure' in flags(p) and not p.get('copy396'),'Мерка больше не нужна')
        item=next((i for i in items if i.template_code==POT and str(i.id)==p.get('pot396',{}).get('uuid') and i.quantity==1),None)
        core.check(item is not None and p['pot396']['holder']=='hero','Оригинала нет при тебе')
        await encounters334.pay(db,char,raw,edge,items,saved,{'code':'dry_branch','quantity':1})
        item.quantity=0;await db.delete(item);p['pot396']['holder']='avdotya'
        uid=uuid.uuid5(char.id,'campaign396:copy');new=Item(id=uid,owner_char_id=char.id,hut_id=char.hut_id,template_code=COPY,category=ItemCategory.QUEST,quantity=1,durability=1,max_durability=1,rarity=ItemRarity.COMMON,genetics={'custom_name':'Слуховой горшок (копия)','protected':True,'unique':True,'campaign396':{'source':'P_KILN.01'}})
        db.add(new);items.append(new);await db.flush();p['copy396']=str(uid);p['flags']=sorted(set(p.get('flags',()))|{PREFIX+'returned',PREFIX+'copy',PREFIX+'lesson'})
    elif kind=='cargo_pay':
        if not saved.get('cargoPaid396'):
            await encounters334.pay(db,char,raw,edge,items,saved,{'code':'dry_branch','quantity':2});saved['cargoPaid396']=True
    elif kind=='final_world':
        # Personal epilogue only. Do not mutate actual communal property or resurrect NPCs.
        ending=fx['ending'];core.check(ending in ('two','one','exodus','flood','dawn') and not saved.get('world396'),'Смена уже завершена')
        f=flags(saved);saved['world396']={'ending':ending,'evacuated':('evacuated' in f or ending=='exodus'),'keys':2 if ending=='two' else 1 if ending=='one' else 0,'house':'unchanged','search':ending=='dawn'}
        notes={'two':'Пришла просьба о весеннем дежурстве. Решение ещё за тобой.','one':'У человека с ключом ждёт первая просьба о проходе.','exodus':'На высоте начинают чинить ручной инструмент.','flood':'Люди с низкого торга ищут новые места.','dawn':'На сухой дороге спрашивают о пропавших. Судьбы пока неизвестны.'}
        d=raw.setdefault('roadStories164Deferred',{});k=story['id']+':aftermath';seen=d.setdefault('seen',[])
        if k not in seen:seen.append(k);d.setdefault('echoes',{})[k]={'due':raw.get('journeys',0)+1,'text':notes[ending]}
    elif kind=='recognize358':
        from app.domains.world import character358
        key=fx['key'];core.check(story.get('character358')==key and external(char,saved,edge,'recognize358'),'Нет подтверждённых поступков')
        if key=='keeper':
            uid=uuid.uuid5(char.id,'campaign396:keeper_receipt');new=Item(id=uid,owner_char_id=char.id,hut_id=char.hut_id,template_code='story_campaign396_receipt',category=ItemCategory.QUEST,quantity=1,durability=1,max_durability=1,rarity=ItemRarity.COMMON,genetics={'custom_name':'Подлинная расписка','protected':True,'unique':True,'campaign396':{'source':'K358.01'}})
            db.add(new);items.append(new);await db.flush();saved['keeperReceipt396']=str(uid)
        character358.recognize(raw,key,story['id']+':'+choice)
    elif kind=='sapling_take':
        core.check(external(char,saved,edge,'permission'),'Нужно разрешение и место')
        uid=uuid.uuid5(char.id,'campaign396:sapling');new=Item(id=uid,owner_char_id=char.id,hut_id=char.hut_id,template_code=SAPLING,category=ItemCategory.QUEST,quantity=1,durability=1,max_durability=1,rarity=ItemRarity.COMMON,genetics={'custom_name':'Отросток груши','protected':True,'unique':True,'campaign396':{'source':'D4.03'}})
        db.add(new);items.append(new);await db.flush();saved['sapling396']=str(uid);saved['care396']=[]
    elif kind=='sapling_care':
        d=row(raw,357);visit=int(raw.get('journeys',0));core.check(d.get('sapling396') and any(i.template_code==SAPLING and str(i.id)==d['sapling396'] and i.quantity==1 for i in items),'Отростка нет при тебе')
        core.check(visit>max(d.get('care396',[-1]) or [-1]) and len(d.get('care396',[]))<2 and char.stamina>=2,'Подожди до следующего возвращения')
        d.setdefault('care396',[]).append(visit)
    elif kind=='copy_install':
        core.check(external(char,saved,edge,'newPot') and external(char,saved,edge,'bothConsent'),'Нет согласованной копии')
        item=next(i for i in items if str(i.id)==saved['copy396']); item.quantity=0;await db.delete(item)
        saved['post396']='restored'
        d=raw.setdefault('roadStories164Deferred',{});k=story['id']+':warning396';seen=d.setdefault('seen',[])
        if k not in seen:seen.append(k);d.setdefault('echoes',{})[k]={'due':raw.get('journeys',0)+1,'text':'Авдотья и плотник предупреждают об осыпи. Под порогом скребут мыши. «Вчера не знала, как они скребут. Сегодня знаю». '}
    elif kind=='public':saved['hearing396']=True
    elif kind=='leave':pass
    else:raise ValueError('Unknown campaign396 effect')
    return None
