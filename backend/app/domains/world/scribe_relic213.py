"""Private 213: a finite personal quill from the actual Scribe victory.

The existing tale transaction owns locks, revision validation, memory, commit
and rollback.  The relic only prepares a paid native turn; no alternate combat
or death resolver.  Experimental action is disabled unless explicitly enabled
in a non-production candidate.
"""
from copy import deepcopy
import uuid

from app.core.config import settings
from app.models.game import Item, ItemCategory, ItemRarity
from app.domains.world import fate200, fate201, life153, last_ferry210

CODE = "213_scribe_quill"
NAME = "Перо вычеркнутых имён"
ABILITY = "Чужая строка"
ACTION = "scribe_quill"
STORY = "ADV_212_MAP"
ENDING = "END_SCRIBE_BATTLE_WIN"
CLAIM = "scribeRelic213"
BINDING = "scribeRelic213Binding"
FOE = "scribe213"
PRICE = {"ash_dust": 2, "iron_strip": 1}
HP_COST = 10
STAMINA_COST = 16
WEAR = 25
MAX_WEAR = 100
CURSE = "dead_grip"
USED = "scribeQuillUsed213"
RECEIPT = "scribeQuillReceipt213"


def enabled():
    return bool(settings.app_env.lower() != "production"
        and getattr(settings, "enable_fate213_relic", False)
        and getattr(settings, "enable_fate213", False)
        and getattr(settings, "enable_fate212", False)
        and settings.enable_fate201
        and settings.five_sparks153_enabled)


def bound_id(char):
    return uuid.uuid5(uuid.NAMESPACE_URL, "shron:"+str(char.id)+":"+CODE)


def authentic(item):
    g = getattr(item, "genetics", None) or {}
    return (getattr(item,"template_code",None)==CODE
        and getattr(item,"category",None)==ItemCategory.QUEST
        and getattr(item,"quantity",0)==1
        and getattr(item,"equipped_slot",None) is None
        and getattr(item,"rarity",None)==ItemRarity.MYTHIC
        and getattr(item,"max_durability",0)==MAX_WEAR
        and g.get(BINDING)==str(getattr(item,"id",None))
        and g.get("custom_name")==NAME
        and g.get("protected") is True
        and g.get("unique") is True)


def new_item(char):
    ident=bound_id(char)
    return Item(id=ident,owner_char_id=char.id,hut_id=char.hut_id,
        template_code=CODE,category=ItemCategory.QUEST,quantity=1,
        equipped_slot=None,durability=MAX_WEAR,max_durability=MAX_WEAR,
        rarity=ItemRarity.MYTHIC,quality_score=100,
        genetics={"custom_name":NAME, BINDING:str(ident), "unique":True,
            "protected":True, "storyReward":True,
            "history":"Перо, которым Писарь вычёркивал обещания. Четыре строки, после них перо немеет.",
            "experimentalAbility213":ABILITY})


def confirmed_victory(run):
    """Only native server-authored victory + actually selected finale, not a
    catalogue flag on a peaceful branch or a hypothetical model outcome.
    """
    if run.get("story")!=STORY or run.get("ending")!=ENDING or "scribe_victory213" not in run.get("flags",()):
        return False
    win=run.get("scribeWin213"); snap=run.get("scribe213Result")
    if not isinstance(win,dict) or not isinstance(snap,dict):
        return False
    start=win.get("startRevision"); won=win.get("wonRevision"); local=snap.get("revision")
    return (win.get("battle")==FOE and snap.get("foe")==FOE and snap.get("status")=="victory"
        and type(snap.get("enemyHp")) is int and snap["enemyHp"]==0
        and type(start) is int and start>=0 and snap.get("startRevision")==start
        and type(won) is int and won>start and type(local) is int and 0<local<=won-start)


async def settle(db,char,run,items):
    """Issue only once under the character/run/item locks, in the same commit
    as the selected ending. The claim survives loss, transfer and return.
    """
    if not confirmed_victory(run):
        return None
    raw=dict(char.narrative or {})
    if CLAIM in raw:
        return None  # including malformed/legacy claim: fail closed
    ident=bound_id(char)
    if any(getattr(i,"id",None)==ident for i in items):
        return None
    item=new_item(char)
    db.add(item);items.append(item)
    raw[CLAIM]={"version":1,"itemId":str(ident),"story":STORY,"ending":ENDING,
        "winRevision":run["scribeWin213"]["wonRevision"]}
    char.narrative=raw
    return item


def carried(char,run,items):
    """No effect from a purchased/copied item or a held/lost/stale row."""
    claim=(char.narrative or {}).get(CLAIM)
    if not isinstance(claim,dict) or claim.get("version")!=1 or claim.get("story")!=STORY or claim.get("ending")!=ENDING:
        return None
    ident=bound_id(char)
    if claim.get("itemId")!=str(ident):
        return None
    rows=[i for i in fate200.available_items(char,run,items)
        if i.id==ident and i.owner_char_id==char.id and i.hut_id==char.hut_id and authentic(i)
        and type(i.durability) is int and WEAR<=i.durability<=MAX_WEAR and i.durability%WEAR==0]
    return rows[0] if len(rows)==1 else None


def ready(char,run,items,battle):
    """Resolve the current native tell, before any mutation or material debit."""
    if not enabled() or not isinstance(run,dict) or run.get("story")!=STORY         or run.get("stage")!="M213_BATTLE" or not isinstance(battle,dict)         or battle.get("foe")!=FOE or battle.get("status")!="active" or battle.get(USED)         or life153.spirit(char.narrative):
        return None
    from app.domains.combat import ridge_067 as fight
    item=carried(char,run,items)
    if item is None:return None
    conditions=fate201.condition_state(char)
    # This disadvantage must actually apply; do not let an existing curse
    # absorb its cost, nor prolong a prior accepted condition.
    if CURSE in fate200.active_curses(conditions):return None
    incoming=fight._INTENTS[fight._intent(battle)][2]
    if not incoming:return None
    if min(char.hp,battle["hp"])<=HP_COST:return None
    pre=deepcopy(battle)
    pre["stamina"]=min(char.stamina,battle["stamina"])-STAMINA_COST
    if not fight._enabled(pre,"guard"):return None
    available=fate200.available_items(char,run,items)
    plan=last_ferry210.price_plan(char,available,PRICE)
    if plan is None:return None
    return item,plan,conditions


def choice_row(char,run,items,battle):
    if ready(char,run,items,battle) is None:return None
    from app.domains.combat import ridge_067 as fight
    cost=STAMINA_COST+fight._cost(battle,"guard")
    return {"id":ACTION,"label":f"{ABILITY} (зола ×2, железная полоса ×1, здоровье −{HP_COST}, перо −{WEAR}%)",
        "enabled":True,"cost":cost}


async def prepare(db,char,raw,run,items,battle):
    """No independent commit and no native turn execution.
    The caller executes exactly one existing ridge/native guard with a sealed
    server-only offensive→rest override and passive incantations disabled.
    """
    prepared=ready(char,run,items,battle)
    if prepared is None:raise ValueError("Чужая строка сейчас недоступна")
    item,plan,conditions=prepared
    pre=deepcopy(battle)
    char.hp=min(char.hp,battle["hp"])-HP_COST
    char.stamina=min(char.stamina,battle["stamina"])-STAMINA_COST
    pre.update(hp=char.hp,stamina=char.stamina,**{USED:True})
    item.durability-=WEAR
    await last_ferry210.debit(db,plan)
    if not fate200.inflict(conditions,CURSE):
        raise ValueError("Нельзя принять Мёртвую кисть повторно")
    fate201.save_condition_state(char,conditions)
    raw[fate201.CONDITIONS]=deepcopy(char.narrative[fate201.CONDITIONS])
    receipt={"name":ABILITY,"relic":NAME,"cost":dict(PRICE),"hpCost":HP_COST,
        "staminaCost":STAMINA_COST,"wear":WEAR,"remaining":item.durability,
        "curse":CURSE,"message":"Вражеский удар вычеркнут. Бумага почернела; кисть перестала слушаться."}
    return pre,receipt
