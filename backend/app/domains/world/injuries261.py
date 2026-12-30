"""Closed, opt-in extension of native road health state.

No offline damage/timers, no extra HP/life system, no second poison or curse.
Only a committed movement can worsen trauma; recovery never needs a rare item.
"""
from app.core.config import settings
from app.models.game import ItemCategory

KEY = "injuries261"
MARK = "injuries261Road"
ENROLLED = "injuries261Seen"
CARE = "injuries261CareAt"
# Seven persistent injury kinds. Native bleeding, poisoning and chill are
# represented by their existing fields (edge.bleed/poison, char.has_chill).
NAMES = {
    "bleeding": ("Кровотечение", "Рана открывается в пути."),
    "dislocation": ("Вывих", "Движение даётся тяжелее."),
    "fracture": ("Перелом", "Нужна фиксация повреждённой конечности."),
    "poison": ("Отравление", "Отрава ещё действует."),
    "infection": ("Заражение раны", "Необработанная рана болит и отнимает силы."),
    "burn": ("Ожог", "Движение тревожит обожжённую кожу."),
    "hypothermia": ("Переохлаждение", "Нужно согреться."),
    "exhaustion": ("Истощение", "Усталость мешает продолжать дорогу."),
    "fear": ("Страх", "После пережитого трудно собраться с силами."),
    "cursed_wound": ("Проклятая рана", "Порез не заживает обычным способом."),
}
NATIVE = {"bleeding", "poison", "hypothermia"}
PERSISTENT = set(NAMES) - NATIVE
EXTRA_SUPPLIES = {
    "splint261": "Деревянная шина",
    "salve261": "Лечебная мазь",
    "rope261": "Страховочная верёвка",
    "ritual_salt261": "Мешочек обрядовой смеси",
    "smoke261": "Дымовая смесь",
    "clean_water261": "Сосуд с очищенной водой",
}
# Ordinary existing materials; no consumption of quest gifts (in particular
# story_marineris_saltgift). No new rare input or dependency on the cellar.
RECIPES = {
    "splint261": {"hazel_rod":1,"rags":1,"bast":1},
    "salve261": {"bast":1,"ash_dust":1,"wild_game":1},
    "rope261": {"bast":2,"wolf_sinew":1},
    "ritual_salt261": {"ash_dust":2,"bog_amber":1},
    "smoke261": {"dry_branch":1,"ash_dust":1,"rags":1},
    "clean_water261": {"dry_branch":1,"wood_chips":1,"rags":1},
}
# All six new articles are individual consumable UUIDs; rope and smoke are
# contextual preparation, not curatives. Craft drafts only when enabled.
CURES = {
    "field_wrap": ("bleeding",),
    "tonic": ("fear",), # existing heal and fever remain native
    "antivenom": ("poison",),
    "trail_ration": ("exhaustion",),
    "dried_catch": ("exhaustion",),
    "splint261": ("fracture","dislocation"),
    "salve261": ("infection","burn"),
    "ritual_salt261": ("cursed_wound",),
    "clean_water261": ("infection","burn"),
}
HOME_CARE_SECONDS = 600


def pin(raw,edge,char=None):
    from app.domains.world import first_evening224
    if settings.enable_difficulty260 and not first_evening224.initial_route(raw):
        edge[MARK]=True
        raw[ENROLLED]=True
    # A closed admission does not erase old injuries.
    if active(raw,edge):
        edge["bleed"]=bool(edge.get("bleed") or raw.get("bleed"))
        if raw.get("poison"):
            edge["sick"]=True
            # Existing finish() decrements the stored duration; copying it
            # into edge.poison would continually renew old exposure.


def active(raw,edge=None):
    return bool(raw.get(ENROLLED) or raw.get(KEY) or (edge or {}).get(MARK))


def inflict(raw,edge,code,severity=1,*,char=None):
    if code not in NAMES or not (edge or {}).get(MARK) or not settings.enable_difficulty260:
        return ""
    level=max(1,min(2,int(severity)))
    if code=="bleeding":
        raw["bleed"]=True
        edge["bleed"]=True
    elif code=="poison":
        # Existing poison duration and sick flag, not another poison ledger.
        edge.update(poison=max(2,edge.get("poison",0)), sick=True)
        raw["poison"]=max(2,raw.get("poison",0))
    elif code=="hypothermia":
        if char is None:
            return ""
        char.has_chill=True
    else:
        saved=raw.setdefault(KEY,{})
        previous=saved.get(code,{})
        # one capped severity per type; repeated exposure cannot stack without bound
        saved[code]={"severity":max(level,previous.get("severity",0)), "exposure":previous.get("exposure",0)}
    raw[ENROLLED]=True
    return "Получено: "+NAMES[code][0].lower()+"."


def present_codes(raw,edge=None,char=None):
    if not active(raw,edge):
        return {}
    e=edge or {}
    result={k:row.get("severity",1) for k,row in (raw.get(KEY) or {}).items() if k in PERSISTENT and isinstance(row,dict)}
    if e.get("bleed",raw.get("bleed",False)):result["bleeding"]=1
    if e.get("sick") or raw.get("poison"):result["poison"]=1
    if char is not None and char.has_chill:result["hypothermia"]=1
    return result


def public(raw,edge=None,char=None):
    return [dict(code=code,name=NAMES[code][0],detail=NAMES[code][1],severe=level==2)
            for code,level in present_codes(raw,edge,char).items()]


def can_treat(raw,edge,code,char=None):
    return any(k in present_codes(raw,edge,char) for k in CURES.get(code,()))


def reduce(raw,edge,code,char=None,*,full=False):
    if code=="bleeding":
        raw.pop("bleed",None)
        if edge is not None:
            edge.update(bleed=False)
            edge.pop("bleedExposure261",None)
    elif code=="poison":
        raw.pop("poison",None)
        if edge is not None:edge.update(poison=0,sick=False)
    elif code=="hypothermia":
        if char is not None:char.has_chill=False
    else:
        saved=raw.get(KEY,{})
        row=saved.get(code,{})
        if row.get("severity",1)==2 and not full:
            saved[code]={"severity":1,"exposure":0}
        else:
            saved.pop(code,None)
        if not saved:raw.pop(KEY,None)
    return NAMES[code][0]+(": состояние облегчено." if code in present_codes(raw,edge,char) else ": больше не беспокоит.")


def treat(raw,edge,code,char=None):
    # One new item treats one applicable condition; native heal etc remains
    # in the existing resolver, so there is no double HP or stamina gain.
    for trauma in CURES.get(code,()):
        if trauma in present_codes(raw,edge,char):
            return reduce(raw,edge,trauma,char,full=code in {"splint261","salve261","ritual_salt261"})
    return ""


def sleep(raw,char):
    if not active(raw):return
    # Only completed, collected sleep eases fatigue/terror, not major injuries.
    for code in ("fear","exhaustion"):
        if code in present_codes(raw,char=char):reduce(raw,None,code,char)


def settle(raw,edge):
    if active(raw,edge):
        if "bleed" in edge:
            if edge["bleed"]:raw["bleed"]=True
            else:raw.pop("bleed",None)
        # native finish() already settles poison duration


def movement(char,raw,edge):
    """Only after an accepted path command; never on GET or rest/return.

    Added drain <=3 stamina and <=3 HP per step, HP floor 1 (legacy combat/
    bleed retains its existing independent defeat check). Infection can
    develop only after three committed movements with untreated bleeding.
    """
    if not active(raw,edge):
        return ""
    codes=present_codes(raw,edge,char)
    notes=[]
    if edge.get("bleed") and edge.get(MARK) and settings.enable_difficulty260:
        edge["bleedExposure261"]=min(3,edge.get("bleedExposure261",0)+1)
        if edge["bleedExposure261"]==3 and "infection" not in codes:
            if note:=inflict(raw,edge,"infection"):notes.append("Повязки не было; в рану попала грязь. "+note)
    else:edge.pop("bleedExposure261",None)
    if settings.enable_difficulty260 and edge.get(MARK):
        for code in ("dislocation","burn","infection"):
            if code in (raw.get(KEY) or {}):
                row=raw[KEY][code]
                row["exposure"]=min(3,row.get("exposure",0)+1)
                if row["exposure"]>=3 and row["severity"]==1:
                    row["severity"]=2
                    notes.append(NAMES[code][0]+": состояние ухудшилось.")
    stamina=min(3,sum(codes.get(k,0) for k in ("dislocation","fracture","exhaustion","fear","hypothermia")))
    hp=min(3,sum(codes.get(k,0) for k in ("infection","burn","cursed_wound")))
    loss_h=min(hp,max(0,char.hp-1))
    loss_s=min(stamina,max(0,char.stamina))
    char.hp-=loss_h;char.stamina-=loss_s
    if loss_h or loss_s:notes.append(f"Последствия травм: здоровье −{loss_h}, силы −{loss_s}.")
    return " ".join(notes)


def home_options(raw,char,items,now):
    if not active(raw) or raw.get("edge"):
        return []
    codes=present_codes(raw,char=char)
    result=[]
    for row in items:
        if row.category==ItemCategory.CONSUMABLE and not row.equipped_slot and row.quantity==1 and can_treat(raw,None,row.template_code,char):
            result.append(dict(id="injury261:use:"+str(row.id),label=EXTRA_SUPPLIES.get(row.template_code,(row.genetics or {}).get("custom_name",row.template_code))))
    if now>=raw.get(CARE,0):
        for code in codes:
            result.append(dict(id="injury261:care:"+code,label="Покой и уход: "+NAMES[code][0].lower()))
    return result


def apply_home_supply(char,raw,item):
    """Shared home inventory use; same native heal/energy values, one debit."""
    from app.domains.crafting.mastery import stats
    from app.domains.world import curse202
    old=(char.hp,char.stamina,raw.get("poison"),raw.get("fever"))
    code=item.template_code
    note=treat(raw,None,code,char)
    if code in ("field_wrap","tonic"):
        char.hp=min(char.max_hp,char.hp+round(stats(item)["heal"]))
        if code=="tonic":raw.pop("fever",None)
    elif code=="antivenom" and raw.get("poison"):
        raw.pop("poison")
    elif code in ("trail_ration","dried_catch"):
        char.stamina=min(char.max_stamina,char.stamina+curse202.recover(char,round(stats(item)["energy"])))
    return bool(note or old!=(char.hp,char.stamina,raw.get("poison"),raw.get("fever"))),note


async def home_treatment(db,char,raw,action,now,items):
    """Same locked character/inventory transaction; slow, free alternative."""
    from app.domains.world import survival as core
    options=home_options(raw,char,items,now)
    core.check(any(o["id"]==action for o in options),"Лечение сейчас недоступно")
    mode,target=action.split(":",2)[1:]
    if mode=="care":
        raw[CARE]=now+HOME_CARE_SECONDS
        note=reduce(raw,None,target,char)
    else:
        row=next(r for r in items if str(r.id)==target)
        applied,note=apply_home_supply(char,raw,row)
        core.check(applied,"Сейчас это не поможет")
        await db.delete(row)
    char.biography_log=[*(char.biography_log or []),{"ts":str(int(now)),"text":note}]
    raw["injuryNotice261"]=note
    return note

# Reviewed native 045 outcomes by exact catalogue path. Only actual outcomes
# containing the physical cause; no text heuristics at runtime. No extra shock
# for an outcome that already carries native poison/bleeding.
ROAD_OUTCOMES = {
    ("EVT_045_R1A_BW_07","c2",1): ("infection",1),
    ("EVT_045_R1A_RM_05","c2",1): ("hypothermia",1),
    ("EVT_045_DM_08","c2",1): ("dislocation",1),
    ("EVT_045_SIS_07","c2",1): ("dislocation",2),
    ("EVT_045_RR_02","c1",1): ("burn",1),
    ("EVT_045_RR_03","c3",1): ("burn",1),
    ("EVT_045_RR_03","c2",1): ("fracture",2),
    ("EVT_045_RR_08","c2",1): ("burn",2),
    ("EVT_045_RR_06","c2",0): ("burn",1),
    ("EVT_045_DM_07","c2",1): ("hypothermia",1),
    ("EVT_045_SIS_05","c2",1): ("cursed_wound",1),
    ("EVT_045_SIS_02","c1",1): ("cursed_wound",2),
    ("EVT_045_SIS_02","c2",1): ("fracture",2),
}


def road_outcome(char,raw,edge,event,choice,outcome):
    if char.hp<=0 or not edge.get(MARK):
        return ""
    # Identity from the authored choice; dict comparison permits an adapter's
    # identical copy. No fallback to probabilities or text similarity.
    index=next((i for i,row in enumerate(choice.get("outcomes",())) if row==outcome),None)
    rule=ROAD_OUTCOMES.get((event.get("id"),choice.get("id"),index))
    return inflict(raw,edge,*rule,char=char) if rule else ""
