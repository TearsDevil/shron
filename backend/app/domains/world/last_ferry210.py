"""Closed experimental Last Ferry. Explicit, paid insurance for optional hunts only.

The native character row, inventory locks and Five Sparks outcome transaction
are the single authority. The debt is per character, not an item property.
No story action, native mandatory boss death or spirit resurrection uses this.
"""
from copy import deepcopy
import math
from sqlalchemy import select
from app.core.config import settings
from app.models.game import Item, ItemCategory, CharacterStatus
from app.domains.world import relic209, custody201

KEY = "lastFerry210"
USE_COST = {"bog_amber": 2, "ash_dust": 4}
DEBT_COST = {"bog_amber": 3, "bog_oak": 5, "ash_dust": 6}
WEAR_PERCENT = 45
NAMES = {"bog_amber": "болотный янтарь", "bog_oak": "болотный дуб", "ash_dust": "зола"}


def enabled():
    return bool(settings.app_env.lower() != "production" and settings.enable_fate210_last_ferry and settings.enable_fate201 and settings.five_sparks153_enabled)


def record(raw):
    data = (raw or {}).get(KEY)
    # Unknown/corrupt states fail closed, do not erase or re-arm them.
    if data is None:
        return {"version": 1, "status": "idle", "uses": 0, "paid": 0}
    if not isinstance(data, dict) or data.get("version") != 1 or data.get("status") not in {"idle", "armed", "owed"}:
        return {"version": 1, "status": "unavailable"}
    uses,paid=data.get("uses"),data.get("paid")
    if type(uses) is not int or type(paid) is not int or paid<0 or uses-paid != int(data["status"]=="owed"):
        return {"version": 1, "status": "unavailable"}
    return deepcopy(data)


def cost_text(cost):
    return ", ".join(f"{NAMES[k]} ×{n}" for k,n in cost.items())


def oar(char, raw, items):
    claim = (raw or {}).get(relic209.DEBT) or {}
    if not isinstance(claim, dict):
        return None
    # Recipient cannot activate a purchased, transferred, copied or respawned oar.
    # The original one-time award claim must own this exact bound instance.
    candidates = [i for i in items if relic209.authentic(i) and str(i.id)==claim.get("itemId")
        and i.owner_char_id==char.id and i.hut_id==char.hut_id and i.equipped_slot=="MAIN_HAND"
        and i.category==ItemCategory.WEAPON and type(i.durability) is int and i.durability>0 and i.max_durability>0]
    if len(candidates)!=1 or any(i.equipped_slot=="OFF_HAND" and i.quantity>0 for i in items):
        return None
    return candidates[0]


def price_plan(char, items, cost):
    """Plan before any mutation; only ordinary unequipped personal resources.
    Caller uses the normal custody-filtered ORM query, never trusted held rows.
    """
    remaining=dict(cost); plan=[]
    for i in sorted(items,key=lambda i:str(i.id)):
        if (i.owner_char_id!=char.id or i.hut_id!=char.hut_id or i.category!=ItemCategory.RESOURCE
            or i.equipped_slot is not None or custody201.protected_item(i) or i.quantity<=0):
            continue
        n=min(i.quantity,remaining.get(i.template_code,0))
        if n:
            remaining[i.template_code]-=n;plan.append((i,n))
    return None if any(remaining.values()) else plan


async def debit(db, plan):
    for item,n in plan:
        item.quantity-=n
        if not item.quantity:
            await db.delete(item)


def usable(char, raw, items):
    from app.domains.world import curse202, sparks153
    item=oar(char,raw,items)
    # Keep the regular death wear too. Require enough before activation; no
    # last-second free rescue on a splinter or max-durability manipulation.
    if not item or curse202.no_weapon(char):
        return None,"Нужно исправное родное весло в обеих руках, без запрета оружия."
    extra=math.ceil(item.max_durability*WEAR_PERCENT/100)
    normal=math.ceil(item.max_durability*sparks153.wear_percent()/100)
    if item.durability<extra+normal:
        return None,"Не хватает прочности на Перевоз."
    if price_plan(char,items,USE_COST) is None:
        return None,"Не хватает личных материалов на Перевоз."
    return (item,extra),None


def at_hearth(char):
    from app.domains.hut.service import resident_location
    from app.domains.world import life153, fate201
    room,home,_=resident_location(char)
    return bool(home and room=="izba" and char.status==CharacterStatus.IDLE and char.onboarding_step>=5
        and not fate201.away(char.narrative) and not life153.spirit(char.narrative))


def public(char, items):
    raw=char.narrative or {};state=record(raw)
    if not enabled() and KEY not in raw: return None
    if KEY not in raw and relic209.DEBT not in raw:return None
    home=at_hearth(char)
    ok,reason=usable(char,raw,items or []) if enabled() else (None,"Эксперимент выключен.")
    return {"status":state["status"],"enabled":enabled(),"uses":state.get("uses",0),"paid":state.get("paid",0),
        "canArm":bool(home and enabled() and state["status"]=="idle" and ok),
        "canCancel":bool(home and state["status"]=="armed"),
        "canPay":bool(home and state["status"]=="owed" and price_plan(char,items or [],DEBT_COST) is not None),
        "useCost":cost_text(USE_COST),"debtCost":cost_text(DEBT_COST),"wearPercent":WEAR_PERCENT,
        "reason":reason}


async def command(db,char,items,action,*,now):
    """Called under character and item locks, endpoint owns replay and commit."""
    raw=dict(char.narrative or {});state=record(raw)
    if not at_hearth(char):raise ValueError("Услуга доступна только живому герою у очага.")
    if action=="arm":
        if not enabled() or state["status"]!="idle":raise ValueError("Подготовка сейчас недоступна.")
        ok,reason=usable(char,raw,items)
        if not ok:raise ValueError(reason)
        state.update(status="armed",armedAt=now)
        message="Последний перевоз подготовлен для добровольной охоты."
    elif action=="cancel":
        if state["status"]!="armed":raise ValueError("Перевоз не подготовлен.")
        state.update(status="idle");state.pop("armedAt",None)
        message="Подготовка Перевоза отменена."
    elif action=="pay":
        if state["status"]!="owed":raise ValueError("Нет долга, который можно оплатить.")
        plan=price_plan(char,items,DEBT_COST)
        if plan is None:raise ValueError("Не хватает личных материалов для расчёта.")
        await debit(db,plan)
        state.update(status="idle",paid=state.get("paid",0)+1,paidAt=now)
        message="Долг перед перевозчиком уплачен: "+cost_text(DEBT_COST)+"."
    else:raise ValueError("Неизвестная услуга.")
    raw[KEY]=state;char.narrative=raw
    char.biography_log=[*(char.biography_log or ()),{"ts":str(now),"text":message}]


async def attempt(db,char,raw,*,key,now):
    """Only called after a real would-be fatal optional hunt result.
    Authoritative fresh inventory, even if caller passed a combat subset.
    Return paid receipt or None; ordinary result continues with no mutations.
    """
    if not enabled():return None
    state=record(raw)
    if state["status"]!="armed":return None
    items=list((await db.scalars(select(Item).where(Item.owner_char_id==char.id,Item.hut_id==char.hut_id,
        Item.quantity>0).order_by(Item.id).with_for_update())).all())
    ok,_=usable(char,raw,items)
    if not ok:return None
    item,wear=ok
    plan=price_plan(char,items,USE_COST)
    if plan is None:return None
    await debit(db,plan)
    item.durability-=wear
    char.stamina=0
    state.update(status="owed",uses=state.get("uses",0)+1,usedAt=now,lastOutcome=key)
    state.pop("armedAt",None)
    raw[KEY]=state
    # The ordinary canonical curse may be treated normally. Its cleansing or
    # expiry never pays this separate narrative debt.
    from app.domains.world import fate201, fate200
    conditions=fate201.condition_state(char,now)
    fate200.inflict(conditions,"oath_bind")
    fate201.save_condition_state(char,conditions)
    raw[fate201.CONDITIONS]=deepcopy(char.narrative[fate201.CONDITIONS])
    char.biography_log=[*(char.biography_log or ()),{"ts":str(now),"text":"Последний перевоз остановил гибель на охоте. Искра сохранена, долг перед берегом остался."}]
    return {"name":"Последний перевоз","cost":dict(USE_COST),"debt":dict(DEBT_COST),"wear":wear,
        "itemId":str(item.id),"message":"Последний перевоз сохранил искру. На тебе тяжёлая рана и долг перед перевозчиком."}


def on_unrescued_death(raw):
    """A true death cancels a prepared but unused service, never an unpaid debt."""
    if KEY in (raw or {}) and (state:=record(raw))["status"]=="armed":
        state.update(status="idle");state.pop("armedAt",None);raw[KEY]=state
