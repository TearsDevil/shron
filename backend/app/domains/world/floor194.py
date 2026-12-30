"""Physical sanctum; owner-approved payment policy, separately feature-gated.

One transaction under hut -> character -> room -> canonical exact item locks.
No currency, key mint, category rewrite, migration or new reward.
"""
from __future__ import annotations

import hashlib
import json
from sqlalchemy import or_, select
from app.core.config import settings
from app.domains.world import floor172, floor174, floor176, rune193, decision_memory196 as memory196
from app.domains.world.navigation_030 import (
    DEFAULT_HERBALIST_4_NAVMESH as LOWER,
    DEFAULT_SANCTUM_5_NAVMESH as NAV,
    DEFAULT_SMELTERY_3_NAVMESH as F3,
    DEFAULT_BUTCHERY_2_NAVMESH as F2,
    DEFAULT_CELLAR_1_NAVMESH as F1,
)
from app.models.game import Character,Hut,HutRoom,Item,ItemCategory

ROOM="sanctum_5"
MOVES={"floor194:altar":"wp_altar"}
ALTAR_TEXT=("На каменном столе — два следа старой поверки, знакомый знак Межи. "
            "Поверхность истёрта чужими ладонями, а не кровью. "
            "Дальняя арка остаётся запечатанной. Здесь пока можно лишь осмотреть камень.")

def enabled():
    return bool(settings.enable_floor194 and rune193.enabled() and floor176.enabled())

def charge_enabled():
    # Owner-approved 0.8.43 policy: new debits remain separately opt-in.
    return bool(enabled() and settings.enable_floor194_charge)

def entitlement(raw):
    return bool(rune193.complete(rune193.saved(raw)) and floor176.entitlement(raw)
                and floor176.personal(raw)["completed"])

def credit(raw):
    s=rune193.saved(raw).get("futureKeyCredit")
    return isinstance(s,dict) and s.get("kind")=="personal_verification" and type(s.get("quantity")) is int and s["quantity"]==1 and s.get("used") is False

async def load_room(db,char,*,lock=False):
    stmt=select(HutRoom).where(HutRoom.hut_id==char.hut_id,HutRoom.room_code==ROOM)
    return await db.scalar(stmt.with_for_update().execution_options(populate_existing=True) if lock else stmt)

def accessible(char,room):
    return bool(enabled() and char.onboarding_step>=5 and entitlement(char.narrative or {})
                and room and room.hut_id==char.hut_id and room.room_code==ROOM and room.is_unlocked)

async def permitted_here(db,char):
    return accessible(char,await load_room(db,char)) and await floor176.permitted_here(db,char)

async def key_rows(db,char,*,lock=False):
    stmt=select(Item).where(Item.owner_char_id==char.id,Item.hut_id==char.hut_id,
                           Item.template_code=="rune_key",Item.category.in_((ItemCategory.RESOURCE,ItemCategory.QUEST)),
                           Item.quantity>0,Item.equipped_slot.is_(None)).order_by(Item.id)
    return list((await db.scalars(stmt.with_for_update().execution_options(populate_existing=True) if lock else stmt)).all())

def units(value):
    return max(0,value) if type(value) is int else 0

def choices(char,house,room,keys):
    stock=units((house.shared_storage or {}).get("rune_key",0))
    progress=room.unlock_progress or {}
    paid=max(units(progress.get("rune_key",0)),int(progress.get("floor194_paid") is True))
    # Honor confirmed old payment before offering any new payment. Even if
    # historical communal stock mirrors that payment, deducting again would
    # violate existing rights; its balance remains unchanged.
    if paid:return stock,paid,["legacy"]
    methods=["shared"] if stock else []
    if credit(char.narrative): methods.append("credit")
    methods.extend(str(k.id) for k in keys)
    return stock,paid,methods

def quote(char,house,room,keys):
    stock,paid,methods=choices(char,house,room,keys)
    payload=[str(char.id),str(house.id),str(room.id),(char.narrative or {}).get("revision",0),
             room.is_unlocked,stock,paid,credit(char.narrative),
             [(str(k.id), k.category.value,k.quantity) for k in keys],methods]
    return hashlib.sha256(json.dumps(payload,separators=(",",":")).encode()).hexdigest()[:32]

async def public(db,char):
    out=dict(enabled=enabled(),eligible=False,open=False,chargeEnabled=charge_enabled(),memory196Enabled=memory196.enabled(),
             canOpen=False,reason="Проход пока запечатан.",keys=[],credit=False,shared=False,legacy=False,atGate=False)
    if not enabled(): return out
    out["eligible"]=entitlement(char.narrative)
    if not out["eligible"]:
        out["reason"]="Сначала раскрой происхождение Рунного ключа."
        return out
    if not await floor176.permitted_here(db,char):
        out["reason"]="Сначала открой Знахарский чулан."
        return out
    room=await load_room(db,char)
    if not room:return out
    out.update(open=bool(room.is_unlocked),altarActive=bool((room.stations or {}).get("altar",0)),
               atGate=floor176.at_room(char,floor176.ROOM,"wp_lower_hatch194",LOWER))
    if room.is_unlocked:
        out["reason"]="Проход открыт общиной; повторная плата не нужна."
        if floor172.current_room(char)==ROOM and (char.narrative or {}).get("floor194AltarSeen") is True:
            out["altarText"]=ALTAR_TEXT
            from app.domains.world import hearth276
            if hearth276.admitted(char.narrative):
                out["account276"]=hearth276.panel(char)
                out["altarText"]=out["account276"]["text"]
        return out
    house=await db.get(Hut,char.hut_id)
    if not house:return out
    keys=await key_rows(db,char)
    stock,paid,methods=choices(char,house,room,keys)
    out.update(keys=[dict(id=str(k.id),category=k.category.value) for k in keys if str(k.id) in methods],credit="credit" in methods,
               shared="shared" in methods,legacy="legacy" in methods,
               canOpen=bool(out["atGate"] and methods and ("legacy" in methods or charge_enabled())),quote=quote(char,house,room,keys))
    out["reason"]=("Прежний вклад подтверждён." if paid else
                   "Новое внесение пока недоступно. Ключи и отметка остаются при тебе." if not charge_enabled() else
                   "Выбери один способ открыть проход." if methods else "Нужно свидетельство или Рунный ключ.")
    return out

async def unlock(db,char,house,room,method,expected,debit_confirm=None):
    floor172.require(enabled() and entitlement(char.narrative) and await floor176.permitted_here(db,char),"Сначала закончи расследование ключа.")
    floor172.require(house and room and house.id==room.hut_id==char.hut_id and room.room_code==ROOM
                     and floor176.at_room(char,floor176.ROOM,"wp_lower_hatch194",LOWER),"Подойди к печати в чулане.")
    if room.is_unlocked:return False
    keys=await key_rows(db,char,lock=True)
    stock,paid,methods=choices(char,house,room,keys)
    floor172.require(expected==quote(char,house,room,keys),"Припасы изменились. Проверь смету заново.")
    floor172.require(method in methods,"Выбранное свидетельство или ключ недоступны.")
    # A confirmed old payment never requires a new charge switch or item.
    # New credit/shared/personal payments are possible only under the flag;
    # physical debit has an explicit exact-method confirmation in addition
    # to the already locked, revision-bound quote. No default key selection.
    floor172.require(method=="legacy" or charge_enabled(),"Новое внесение пока недоступно.")
    if method not in {"legacy","credit"}:
        floor172.require(debit_confirm==method,"Подтверди внесение выбранного Рунного ключа.")
    source=(char.narrative or {}).get("revision",0)
    decision_id, label, outcome, effects = method, "", "", []
    if method=="shared":
        label="Внести ключ из общего ларя"
        outcome="Общий ключ вложен в печать. Камень сдвинулся, проход открыт."
        effects=[dict(label="Общий ларь · Рунный ключ",text="−1")]
        house.shared_storage={**(house.shared_storage or {}),"rune_key":stock-1}
    elif method=="credit":
        label="Приложить свидетельство"
        outcome="Отметка у печати сверена по оттиску из Разлома. Проход открыт; свидетельство зачтено."
        effects=[dict(label="Свидетельство из Разлома",text="Зачтено")]
        raw=char.narrative or {}; prior=rune193.saved(raw)
        char.narrative={**raw,rune193.KEY:{**prior,"futureKeyCredit":{**prior["futureKeyCredit"],"used":True}}}
    elif method!="legacy":
        key=next(k for k in keys if str(k.id)==method)
        decision_id="personal_"+key.category.value.lower()
        label="Внести свой Рунный ключ ("+("сюжетный" if key.category==ItemCategory.QUEST else "обычный")+")"
        outcome="Твой ключ вложен в печать. Камень сдвинулся, проход открыт."
        effects=[dict(label="Рунный ключ",text="−1")]
        if key.quantity==1:await db.delete(key)
        else:key.quantity-=1
    else:
        label="Предъявить запись о прежнем вкладе"
        outcome="Запись о старой оплате признана. Камень сдвинулся, проход открыт."
    await memory196.record(db,char,scope="floor194",location_id=floor176.ROOM,location_label="Знахарский чулан",
        story_id="floor194",story_label="Запечатанное капище",stage_id="gate",stage_label="Древняя печать",
        decision_id=decision_id,decision_label=label,result=outcome,source=f"{source}:open",extra_effects=effects)
    room.unlock_progress={**(room.unlock_progress or {}),"floor194_paid":True}
    room.is_unlocked=True
    # Preserve preexisting altar state, and initialize the native station on
    # a newly paid opening, exactly as the old generic unlock did.
    room.stations={"altar":1,**(room.stations or {})}
    house.season_chapter=max(house.season_chapter,5)
    return True

async def evacuate_to(db,char):
    raw=char.narrative or {}
    if raw.get("room")!=ROOM and char.room_location!=ROOM:return False
    if await floor176.permitted_here(db,char):to,point=floor176.ROOM,LOWER.waypoints["wp_lower_hatch194"]
    elif await floor174.permitted_here(db,char):to,point=floor174.ROOM,F3.waypoints["wp_lower_hatch176"]
    elif floor172.accessible(char,await floor172.load_room(db,char)):to,point=floor172.ROOM,F2.waypoints["wp_lower_hatch174"]
    else:to,point="cellar_1",F1.waypoints["wp_rune_door"]
    char.narrative={**raw,"room":to,"position":point,"revision":raw.get("revision",0)+1,"arrive_at":0}
    char.room_location=to
    char.pos_x,char.pos_y=point[0]/540,point[1]/960
    return True

async def evacuate_all(db):
    rows=(await db.scalars(select(Character).where(or_(Character.room_location==ROOM,
          Character.narrative["room"].astext==ROOM)).order_by(Character.id).with_for_update())).all()
    n=0
    for char in rows:
        if not await permitted_here(db,char):n+=int(await evacuate_to(db,char))
    if n:await db.commit()
    return n
