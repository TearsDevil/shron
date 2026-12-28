"""230 post contributions, optional finds and personal night encounter receipts.

The existing siege transaction owns the hut/actor/item locks. Nothing here
changes a campaign id, opens a new territory or spends HP/sparks offline.
"""
from __future__ import annotations

from hashlib import sha256
from random import Random
from datetime import datetime, timezone
from copy import deepcopy
from fastapi import HTTPException
from app.models.game import Item, ItemCategory, ItemRarity
from sqlalchemy import select

KEY = 'night230'
ROLE_MATS = {
    'DOOR_TRAPS': ('watch_black_pin','watch_spring','watch_burnt_cord'),
    'WATCH_GUARD': ('watch_hort_tendon','watch_moon_hide','watch_black_fang'),
    'HEARTH_MEDIC': ('watch_bitter_root','watch_field_resin','watch_silver_moss'),
}
MATERIALS = frozenset(code for codes in ROLE_MATS.values() for code in codes)
JOBS = {'DOOR_TRAPS': 'carpenter','WATCH_GUARD': 'hunter','HEARTH_MEDIC': 'herbalist'}
# Fixed items use the genuine canonical equipment ID and existing imagery.
BONUSES = {
    '160_night_pin_shield': ('DOOR_TRAPS', 4),
    '160_night_cord_belt': ('DOOR_TRAPS', 2),
    '160_night_hort_club': ('WATCH_GUARD', 4),
    '160_night_moon_coat': ('WATCH_GUARD', 3),
    '160_night_resin_ward': ('HEARTH_MEDIC', 4),
    '160_night_moss_boots': ('HEARTH_MEDIC', 2),
}
# Scene and outcome exist only on server; the player sees admitted choices,
# never a reward table or future consequence. No irreversible choices offline.
# (id, title, setup, two [label, outcome, resource, quantity] alternatives)
EVENTS = (
 ('voice','Голос за дверью','Снаружи стучат в такт колыбельной. Голос знакомый, но засов тихо дрожит.',
 ('Спросить имя матери','Голос назвал совсем чужое имя. До рассвета дверь не открывали. Под порогом осталась железная шпилька.','watch_black_pin',1),
 ('Отойти от двери и слушать','К утру голос затих. К порогу больше никто не подходил.','bast',0)),
 ('traveller','Раненый путник','У забора сидит путник, обхватив грязной тряпицей руку. Просит воды.',
 ('Перевязать рану своими припасами','Путник позволил промыть рану, поделился горьким корнем и рассказал о заброшенном травнике.','watch_bitter_root',1),
 ('Оставить воду у калитки','Путник выпил и ушёл на рассвете. На траве остался сухой сук с зарубкой.','dry_branch',1)),
 ('tracks','Следы под лавкой','Мокрые следы идут от запертой стены и заканчиваются под лавкой.',
 ('Осмотреть лавку','Под доской обнаружились ржавые гвозди. Следы обрывались у щели.','rusty_nails',2),
 ('Позвать свидетеля','Сосед пришёл с лучиной. Вдвое под доской легче заметить пружинный крюк.','watch_spring',1)),
 ('trap','Пленный в силке','Ловушка натянула верёвку. Между кустами кто-то ругается вполне по-человечески.',
 ('Освободить пленника','Обмотку развязали. Незнакомец бросил обгоревший шнур в благодарность и скрылся.','watch_burnt_cord',1),
 ('Перерезать верёвку издали','Силок ослаб, пленник сам выбрался и метнул колышек. Удалось отскочить не полностью.','bast',0)),
 ('missing','Пустое место дозорного','У стены оставлены следы сапог, пустой ковш и рваная шкура. Никто не видел, куда ушёл дежурный.',
 ('Проверить следы у забора','Следы вывели к пустому навесу. Дежурного там не оказалось.','dry_branch',0),
 ('Расспросить у огня','Дежурный отозвался из избы: под навесом он встретил зверя и оставил там серебристый лоскут. Отдал его тебе.','watch_moon_hide',1)),
 ('merchant','Молчаливый торговец','За углом сидит старик с узелком. Вместо цены он спрашивает, чего ты боишься.',
 ('Спросить, чем он торгует','Старик потребовал плату за ответ, потом расхохотался и ушёл.','rags',0),
 ('Не отвечать и закрыть ставню','Старик не стал спорить: «Умеешь молчать». У порога оставил пахучую смолу.','watch_field_resin',1)),
 ('name','Чужое знание','Незнакомец зовёт героя по имени, хотя представиться никто не успел.',
 ('Спросить, откуда он знает','Незнакомец показал клочок старой записи и чёрный клык; имя, похоже, прочитал на чужом следе.','watch_black_fang',1),
 ('Промолчать','Чужак пожал плечами и ушёл. На земле остался железный гвоздь.','rusty_nails',1)),
 ('creature','Просьба из кустов','Под корнями шевелится существо, прижимая к груди свою лапу. Хрипит: «Помоги».',
 ('Подвинуть воду к корням','Существо вытянулось, оставило серебристый мох и скрылась тень. Воду оно унесло.','watch_silver_moss',1),
 ('Позвать людей у печи','К кустам вышли с огнём. Тень уже ушла. На земле не осталось ничего.','bone_splinters',0)),
 ('passage','Щель в земле','Ночью из-под корней у изгороди тянет холодным воздухом. Слышно скрежет металла.',
 ('Осмотреть вход при свете','В щели застряла тяжёлая чёрная шпилька. Ход завален; его не открывали.','watch_black_pin',1),
 ('Засыпать щель ветками','Из щели перестало тянуть холодом. При расчистке нашли обломки щепы.','wood_chips',2)),
 ('betrayal','Договор в темноте','За стеной два голоса спорят о том, кому отдать ключ. Один голос напоминает недавно встреченного чужака.',
 ('Дослушать разговор','Голоса разошлись, не договорившись. Под стеной никого не оказалось.','rags',0),
 ('Оповестить дозор','Голоса замолкли. Вместе с дозорным отыскали пружину, которой пытались открыть замок. Никого не обвинили без доказательств.','watch_spring',1)),
 ('theft','Руки у ларя','Кто-то под шум ночной волны щупает замок ларя; в руках мешок.',
 ('Окликнуть и позвать соседей','Незнакомец бросил мешок и выскочил наружу. Запасы целы; на мешке сохранилась крепкая жила.','watch_hort_tendon',1),
 ('Заслонить ларь, не преследуя','Человек толкнул тебя о ларь и отступил. Запасы целы, на руке свежая ссадина.','wood_chips',0)),
 ('rescue','Спасённый у стены','На рассвете кто-то зовёт снаружи: нога застряла под поваленным сучком.',
 ('Поднять сук рычагом','Спасённый освободил ногу, оставил корешок из своей сумы и ушёл по сухой тропе.','watch_bitter_root',1),
 ('Подать длинную ветку','Незнакомец выбрался сам. В благодарность сложил у калитки дрова.','dry_branch',2)),
 # SHR-NIGHT-234: authored continuations, admitted only after committed source endings.
 ('wood_guest234', 'По крайней мере, родня', 'На засове верхом сидит деревянная баба с руками в муке. На ладони недостаёт мизинца. Ты узнаёшь дочку старика с берёзы.\n— Отец дома, а я, выходит, теперь ничья? Подвинь железяку. Сквозит.',
 ('Устроить ей место в пазу', 'За ночь к засову трижды тянулась длинная рука. Деревянная хозяйка каждый раз била по ней скалкой. Наутро на полу нашлась чужая шпилька.', 'watch_black_pin', 1),
 ('Сделать из пакли постель', 'К утру под паклей лежит крохотный каравай. Внутри запечены два гвоздя. Хорошо, что сперва разломили.', 'rusty_nails', 2)),
 ('wet_sentry234', 'Двое на одного', 'У частокола стоят оба Кузьмы. У одного на лице синяк, у другого на том же месте отпечаток обручального кольца.\n— Можно у вас до утра? Мы оба сказали, что были в дозоре. Она пошла проверять.',
 ('Поставить их у разных углов', 'Один чихнул, другой откликнулся. Между ними в испуге метнулся ночной зверь. На колу осталась полоса лунной шкуры.', 'watch_moon_hide', 1),
 ('Дать каждому по метле', 'К рассвету двор чист. Кузьмова жена смотрит на два одинаковых следа, молча выдаёт третью метлу тебе и ведёт всех домой. От обеих старых метёл осталось лыко.', 'bast', 2)),
 ('dry_milk234', 'Молоко для тени', 'В лазарет пришла жена Кузьмы. У неё под мышкой крынка.\n— У мужа спина прошла, а тень всё кособокая. Я ей молочка нагрела. Покажи, где у тени рот.',
 ('Повернуть лампу к стене', 'Тень вытянулась до полки и выпила тень от молока. Хозяйка забрала полную крынку, а тебе оставила мешочек горького корня.', 'watch_bitter_root', 1),
 ('Поставить крынку у ног', 'Тень заходит в молоко по щиколотку, распрямляет спину и уходит босиком. Со дна хозяйка достаёт серебристый мох.', 'watch_silver_moss', 1)),
)
BY_ID = {x[0]: x for x in EVENTS}

# This table is never sent to the client. Only an admitted pending encounter
# is projected, and a later change in duty cannot revoke a saved encounter.
EVENT_FACTS234 = {
    'wood_guest234': ('DOOR_TRAPS', 'CUCKOO', 'cu_home'),
    'wet_sentry234': ('WATCH_GUARD', 'HAY', 'hay_twins'),
    'dry_milk234': ('HEARTH_MEDIC', 'HAY', 'hay_home'),
}


def available_event_ids(char, role, data):
    from app.domains.world import content232
    seen = set(data.get("seen", ()))
    raw = char.narrative or {}
    result = []
    for ident, *_ in EVENTS:
        if ident in seen:
            continue
        if gate := EVENT_FACTS234.get(ident):
            required_role, source, fact = gate
            if role != required_role or fact not in content232._facts(raw, source):
                continue
        result.append(ident)
    return result


def ledger(char):
    saved = (char.narrative or {}).get(KEY)
    return deepcopy(saved) if isinstance(saved, dict) else {'pending':None,'receipts':{},'seen':[],'lastEventDay':0}


def save(char, data):
    raw = dict(char.narrative or {})
    # Preserve already admitted legacy resident recognition when a first
    # personal encounter adds the first new narrative field.
    if char.onboarding_step>=5 and not (set(raw)-{'_combat061','fate201Presence','fate201Conditions'}):
        raw['resident']=True
    char.narrative = {**raw, KEY:data, 'revision':raw.get('revision',0)+1}


def rng_for(hut_id, member_id, day, hour, domain='wave'):
    # Stable across retries/restarts, not a client-provided random seed. Secret
    # prevents clients predicting a future rare find from leaked public IDs.
    from app.core.config import settings
    import hmac
    body=f'230:{domain}:{hut_id}:{member_id}:{day}:{hour}'.encode()
    return Random(int.from_bytes(hmac.new(settings.secret_key.encode(),body,sha256).digest(),'big'))


def role_roll(role, power, held, rng):
    """Pure server outcome policy for simulation and actual wave settlement.

    Meaningful effort earns practice; condition/skill changes the rarity odds.
    No material reward per assignment or deposit alone. Each semantic wave is
    once-only in the existing hut ledger. No daily task is required to progress.
    """
    if role not in ROLE_MATS or power <= 0:
        return {},0,0,False
    xp = min(8, 2 + power//15 + (2 if held else 0))
    threshold=min(.48, .08 + power*.005 + (.08 if held else 0))
    if rng.random() >= threshold:
        return {},xp,1,False
    code=rng.choice(ROLE_MATS[role])
    jackpot = power >= 33 and held and rng.random()<.05
    return {code: 2 if jackpot else 1},xp,2 if held else 1,jackpot


async def add_material(db, char, code, n):
    from app.core.game_data import game_data_manager
    from app.domains.combat.service import grant_item_to_character
    mat=game_data_manager.current.get_material(code)
    if mat is None: raise ValueError('Invalid night material')
    await grant_item_to_character(db,char.id,char.hut_id,code,'RESOURCE',n,mat.name)


async def settle_role(db, hut, char, day, hour, role, power, held):
    from app.domains.world import fate201, xp203
    from app.domains.crafting import mastery
    rng=rng_for(hut.id,char.id,day,hour)
    rewards,xp,practice,jackpot=role_roll(role,power,held,rng)
    for code,n in rewards.items(): await add_material(db,char,code,n)
    if practice:
        prior=mastery.experience(char,JOBS[role])
        mastery.train(char,JOBS[role],practice)
        practice=mastery.experience(char,JOBS[role])-prior
    paid=await xp203.claim(db,char,f'230:watch:{day}:{hour}',xp203.amount(xp)) if xp and fate201.enabled() else 0
    equipment=None
    if jackpot and role == 'WATCH_GUARD' and power >= 42 and rng.random()<.2:
        # Optional genuine known item, not a protected/relic claim. Rare find
        # is once per *wave*, same transaction as the receipt; no magic gift.
        from app.core.game_data import game_data_manager
        from app.domains.crafting import equipment160
        cfg=game_data_manager.current
        entry=equipment160.rows(cfg)['160_night_hort_club']
        base=cfg.recipes_riddles.recipes[entry.base]
        db.add(Item(owner_char_id=char.id,hut_id=hut.id,template_code=entry.base,
            category=ItemCategory(base.category),quantity=1,quality_score=60,
            rarity=ItemRarity.FINE,durability=entry.durability,max_durability=entry.durability,
            genetics=equipment160._genetics(entry,base)))
        equipment=entry.name
    data=ledger(char)
    found=None
    if power>0 and not data.get('pending') and data.get('lastEventDay',0)!=day and rng.random()<.14:
        unseen=available_event_ids(char,role,data)
        if unseen:
            ident=rng.choice(unseen)
            event_id=f'{day}:{hour}:{ident}'
            data['pending']={'id':event_id,'scene':ident}
            data['lastEventDay']=day
            save(char,data)
            found=BY_ID[ident][1]
    return {'role':role,'power':power,'rewards':rewards,'xp':paid,'practice':practice,
            'jackpot':jackpot,'equipment':equipment,'event':found}


def public(char):
    data=ledger(char)
    pending=data.get('pending')
    rows=[]
    if pending and pending.get('scene') in BY_ID:
        event=BY_ID[pending['scene']]
        rows=[{'id':pending['id'],'title':event[1],'text':event[2],
               'choices':[{'id':str(i),'label':x[0]} for i,x in enumerate(event[3:])]}]
    return {'pendingEvents':rows,'eventReceipts':list(data.get('receipts',{}).values())[-12:]}


async def decide(db,char,event_id,choice_id):
    from app.domains.hut import siege226
    from app.domains.world import fate201,xp203
    data=ledger(char)
    if receipt:=data.get('receipts',{}).get(event_id):
        if receipt['choiceId'] != choice_id: raise HTTPException(409,'Решение уже принято')
        return receipt
    pending=data.get('pending')
    if not pending or pending['id']!=event_id or choice_id not in ('0','1'):
        raise HTTPException(409,'Эта встреча уже завершилась или ещё неизвестна')
    from app.domains.world import state223
    if not await siege226.available_for_role(db,char):raise HTTPException(409,'Вернись к очагу, чтобы решить это лично')
    scene=BY_ID[pending['scene']]
    _,outcome,code,n=scene[3+int(choice_id)]
    from app.domains.world import attributes203
    from app.domains.crafting import mastery
    branch=(scene[0],choice_id)
    # Settle only elapsed ordinary recovery, before an accepted personal
    # decision, so a fresh wound cannot redeem recovery banked before it.
    import time
    now=int(time.time())
    await state223.settle_home(db,char,now=now,force=True)
    hp_before=char.hp
    changes={}
    # Known situation, unknown checks: both positions can be meaningful and
    # character preparation determines a subset of outcomes.
    if branch==('traveller','0'):
        bandage=await db.scalar(select(Item).where(Item.owner_char_id==char.id,
            Item.category==ItemCategory.CONSUMABLE,Item.template_code=='field_wrap',
            Item.quantity>0,Item.equipped_slot.is_(None)).order_by(Item.id).limit(1).with_for_update())
        if bandage:
            bandage.quantity-=1
            if not bandage.quantity:await db.delete(bandage)
            changes['field_wrap']=-1
        elif mastery.level(mastery.experience(char,'herbalist'))<3:
            outcome='Припасов для перевязки не оказалось. Путник принял воду, но от помощи рукой отказался.';n=0
        else:
            outcome='Знахарский опыт помог сделать сухую перевязь из подручной травы. Путник поделился горьким корнем.'
    elif branch==('trap','0') and attributes203.excess(char,'dexterity')<3:
        outcome='Верёвка затянулась сильнее. Пришлось распустить весь силок; пленник выбрался сам.';code='bast';n=1
    elif branch==('trap','1') and attributes203.excess(char,'dexterity')>=3:
        outcome='Удалось перехватить упавший колышек. Освобождённый пленник бросил обугленную тетиву и ушёл.';code='watch_burnt_cord';n=1
    elif branch==('name','0') and attributes203.excess(char,'intellect')<3:
        outcome='Незнакомец не ответил. На листке оказалось твоё имя, написанное чужой рукой. Он забрал листок.';n=0
    elif branch==('name','1') and attributes203.excess(char,'will')>=3:
        outcome='Чужак не дождался ответа. У порога бросил чёрный клык: «Значит, знакомы не были».';code='watch_black_fang';n=1
    elif branch==('missing','0') and attributes203.excess(char,'dexterity')>=3:
        outcome='Под навесом удалось рассмотреть следы зверя и найти сброшенную серебристую шкуру. Дежурный вернулся в избу.';code='watch_moon_hide';n=2
    elif branch==('creature','0') and attributes203.excess(char,'charisma')<3:
        outcome='Тень шарахнулась от воды и скрылась. На мокрой земле осталась клочковатая трава.';code='bast';n=1
    elif branch==('passage','0') and mastery.level(mastery.experience(char,'smith'))<2:
        outcome='Из щели достались только ржавые гвозди. Разбираться с завалом без рычага не удалось.';code='rusty_nails';n=2
    elif branch==('betrayal','0') and attributes203.excess(char,'will')>=3:
        outcome='Удалось дослушать, как голоса спорили о пружине замка. После их ухода нашлась сама пружина.';code='watch_spring';n=2
    elif branch==('rescue','0') and attributes203.excess(char,'strength')<3:
        outcome='Сук не поддался. Ты подал ветку, незнакомец выбрался сам и оставил дрова.';code='dry_branch';n=1
    if n:
        await add_material(db,char,code,n)
        changes[code]=changes.get(code,0)+n
    if branch==('theft','1') or branch==('trap','1') and n==0:
        # Explicit online chosen encounter only. Minor nonlethal injury.
        char.hp=max(1,char.hp-5)
        state223.reset_character_anchor(char,now,interrupt_sleep=True)
    xp=await xp203.claim(db,char,'230:event:'+scene[0],xp203.amount(5)) if fate201.enabled() else 0
    receipt={'id':event_id,'choiceId':choice_id,'title':scene[1],'text':outcome,'changes':changes,'hpDelta':char.hp-hp_before,'xp':xp}
    data['pending']=None
    data.setdefault('seen',[]).append(scene[0])
    data.setdefault('receipts',{})[event_id]=receipt
    save(char,data)
    char.biography_log=[*(char.biography_log or []),{'ts':datetime.now(timezone.utc).isoformat(),'text':outcome}][-30:]
    return receipt
