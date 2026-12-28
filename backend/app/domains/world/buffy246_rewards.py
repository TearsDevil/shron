"""Finite earned effects of the two Marineris meetings and Seven Nights.

Uses the existing personal Buffy reward ledger and native character/item/hut
transactions. No second cat, inventory, clock or scheduler. Read projections
never mutate or grant; accepted server decisions own the mutation.
"""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from time import time
from app.domains.world import buffy245_rewards as rewards

SAFE_NET='story_buffy_safe_net'
SWALLOW='story_buffy_swallow'
WHISTLE='story_buffy_whistle'
MITTEN='story_buffy_double_mitten'
KEY=rewards.KEY
TRAPS=frozenset({'PROP_042_EVT_OE_09','EVT_045_R1A_BW_07'})
CROSSINGS=frozenset({('EVT_045_R1A_BW_10','c3'),('EVT_045_R1A_RM_10','c1'),('EVT_045_R1A_RM_10','c2'),('EVT_045_R1A_RM_10','c3')})


def _note(char,notes):
    if notes:char.biography_log=[*(getattr(char,'biography_log',None) or []),{'ts':str(int(time())),'text':'Баффи. '+' '.join(notes)}]


def award_marineris(char,raw,edge,ending):
    """Called only by the committed second authored story ending."""
    ending=int(str(ending).removeprefix('E'))
    if ending not in {10,11,12} or not rewards._claim(raw,'root:marineris246'):return []
    rewards._claim(raw,'marineris246:E'+str(ending));notes=[]
    if ending==10:
        # A player who consumed their only base net is also eligible for the
        # fallback: never offer an impossible upgrade to a finite recipe.
        bag=edge.get('bag',{});stock=edge.get('stock',{})
        base_owned=stock.get('story_buffy_net',0)>0 or bag.get('story_buffy_net',{}).get('qty',0)>0
        if base_owned or rewards.recipe_available(raw,'net'):
            rewards.set_pending(raw,'safe_net_recipe');notes.append('Дуня показала, как усовершенствовать рыбацкую сеть одним лыком.')
        else:
            notes.append(rewards._gift(edge,SAFE_NET));notes.append('Дуня протянула готовую сеть: «Без старой хватит и этой».')
            rewards.set_pending(raw,'safe_net')
    elif ending==11:
        notes.append(rewards._gift(edge,SWALLOW));edge['bag'][SWALLOW]['category']='ARMOR'
        rewards.set_pending(raw,'swallow');notes.append('Ласточку можно носить на шее: у брода она поможет беречь силы.')
    else:
        rewards.set_pending(raw,'dunya_lodging');notes.append('Дуня приглашает на постой: раз в игровую неделю на берегу можно перевести дух.')
    _note(char,notes);return notes


def award_nights(char,raw,edge,ending):
    """Fish and XP are already settled by the authored terminal decision."""
    if ending not in {'home','duet','hearth','mitten'} or not rewards._claim(raw,'root:nights246'):return []
    rewards._claim(raw,'nights246:'+ending);notes=[]
    if ending=='duet':
        notes.append(rewards._gift(edge,WHISTLE));rewards.set_pending(raw,'whistle')
        notes.append('Свисток один раз предупредит дозор об опасности.')
    elif ending=='hearth':
        rewards.set_pending(raw,'shadow');notes.append('По субботам Митька возвращается к очагу.')
    elif ending=='mitten':
        rewards.set_pending(raw,'double_mitten_recipe');notes.append('Ульяна оставила выкройку: две ветоши и одно лыко.')
    # Seven Nights caller records the complete committed prose/notes once.
    return notes


def local_day(now=None):
    if now is None:now=datetime.now(timezone.utc)
    if isinstance(now,(int,float)):now=datetime.fromtimestamp(now,timezone.utc)
    if now.tzinfo is None:raise ValueError('UTC-aware time required')
    return now.astimezone(ZoneInfo('Europe/Moscow')).date()


def shadow_offer(raw,now=None):
    if not rewards.pending(raw,'shadow'):return False
    today=local_day(now)
    return today.weekday()==5 and rewards.read(raw).get('shadowLast')!=today.isoformat()


def shadow_visit(char,raw,now=None):
    """Private accepted visit. No payout for absence, no automatic trigger."""
    from fastapi import HTTPException
    if not shadow_offer(raw,now):raise HTTPException(409,'Сегодня тень Митьки уже заходила или ещё не пришла')
    state=rewards.read(raw);state['shadowLast']=local_day(now).isoformat();text='Я уже до щеколды дорос. Можно теперь самому открывать?'
    if not state.get('shadowFirst'):
        state['shadowFirst']=True;gain=min(3,max(0,char.max_stamina-char.stamina));char.stamina+=gain
        text+=f' Митька смеётся и хлопает тебя по рукаву. Силы +{gain}. '
    raw[KEY]=state;_note(char,[text]);return text


def material_in(edge,items,code):
    return (rewards.material_owned(items,code) if items is not None else edge.get('stock',{}).get(code,0)>0) or edge.get('bag',{}).get(code,{}).get('qty',0)>0


def options(raw,edge,event,items=None,*,day=None):
    if not (raw or {}).get(KEY):return []
    p=rewards.read(raw).get('pending',{});owned=lambda code:material_in(edge,items,code);rows=[]
    if event in TRAPS and p.get('safe_net') and owned(SAFE_NET):rows.append(('safe_net','Раскрыть сеть и выпустить зверька'))
    if event in rewards.FERRY and p.get('safe_net_recipe') and rewards.read(raw).get('used',{}).get('net_fished') and not owned('story_buffy_net') and not owned(SAFE_NET) and rewards.recipe_available(raw,'safe_net'):
        rows.append(('safe_net_replacement','Рассказать Дуне, что старая сеть уже сослужила службу'))
    if event in rewards.FERRY and p.get('dunya_lodging'):
        from app.domains.world import xp203
        today=xp203.game_day() if day is None else day
        if today>=rewards.read(raw).get('dunyaNext',0):rows.append(('dunya_lodging','Окликнуть Дуню у берега'))
    return [(rewards.PREFIX+key,label) for key,label in rows]


def scene_addendum(raw,edge,event):
    # The tiny supplemental discovery is visible together with its option,
    # not a trapped animal retroactively invented in an empty trap.
    if any(key==rewards.PREFIX+'safe_net' for key,_ in options(raw,edge,event)):
        return ' Чуть дальше, между корней у старой петли, бьётся зверёк. На глаза набились нитки.'
    return ''


async def choose(db,char,raw,edge,event,items,action):
    from app.domains.world import survival,decision_receipt163,xp203
    survival.check(action in {k for k,_ in options(raw,edge,event,items)},'Этот след уже исчез или ещё неизвестен')
    if action.endswith(':safe_net'):
        survival.check(await rewards.spend_one(db,edge,items,SAFE_NET),'Сеть осталась дома')
        rewards.consume(raw,'safe_net')
        text='Ты накрыл зверька мягкой сетью и спокойно распустил старую петлю. Он выскочил из плетения и скрылся за корнями. Ничего рубить не пришлось.'
    elif action.endswith(':safe_net_replacement'):
        rewards.mark_crafted(raw,'safe_net');rewards._gift(edge,SAFE_NET)
        text='Дуня кивнула: «Старая сеть уже не годится? Возьми нашу». Она сложила мягкую сеть в твою сумку.'
    else:
        state=rewards.read(raw);state['dunyaNext']=xp203.game_day()+7;raw[KEY]=state
        gain=min(5,max(0,char.max_stamina-char.stamina));char.stamina+=gain
        known_family='b2r:E34' in rewards.read(raw).get('claims',[])
        text='Дуня вынесла из избы лавочку и тёплый чай. «А, это вы с кошкой. Своя шапка имеется?» ' if known_family and rewards._claim(raw,'dunyaFirst246') else 'Дуня пододвинула тёплую подстилку и велела посидеть у огня. '
        text+=f'Силы +{gain}.'
    edge[decision_receipt163.PROSE]=text;edge['notice']=text;_note(char,[text]);return text


def ferry_discount(raw,edge,event,choice,effort,items):
    """One actual paid crossing per journey, never a free-ferry companion bonus."""
    if (event,choice) not in CROSSINGS or effort<=0 or edge.get('buffy246SwallowUsed') or not rewards.pending(raw,'swallow'):return 0
    if not any(i.template_code==SWALLOW and i.equipped_slot=='NECK' and i.quantity==1 and i.durability>0 and getattr(i.category,'value',i.category)=='ARMOR' for i in items):return 0
    edge['buffy246SwallowUsed']=True
    return min(2,effort)


def cold_guard(raw,loss):
    """Old warmer has priority. Both charges never spent in one incident."""
    if n:=rewards.cold_guard(raw,loss):return n,'Грелка Борислава'
    if loss>0 and rewards.consume(raw,'double_mitten'):return min(3,loss),'Двойная рукавица'
    return 0,None


def warning(raw,damage):
    """Native siege226 has no surprise scalar. Offset existing door damage
    once; existing rooster and new whistle never trigger in one wave."""
    if rewards.consume(raw,'rooster'):return min(3,max(0,damage)),'Петух поднял тревогу вовремя.'
    if rewards.consume(raw,'whistle'):return min(3,max(0,damage)),'Медный свисток поднял тревогу вовремя.'
    return 0,None
