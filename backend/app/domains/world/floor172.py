"""One physical room, personal Last Hearth inquiry and shared unlock.

No new inventory or database schema. Snapshot and quote are read-only; a
confirmed unlock holds hut -> character -> room -> resource locks and records the
exact debit in the existing shared ledger and the room's existing metadata.
"""
from __future__ import annotations

from app.domains.world import grave173

import hashlib
import json
import math
import time
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import or_, select
from app.core.config import settings
from app.domains.world import life153, mire063, ridge067, hunt087
from app.domains.world.navigation_030 import DEFAULT_CELLAR_1_NAVMESH as CELLAR, DEFAULT_BUTCHERY_2_NAVMESH as ROOM_NAV
from app.domains.hut.stores import depositable
from app.models.game import Character, CharacterStatus, Hut, HutRoom, Item, ItemCategory, ItemRarity

KEY = "floor172"
ROOM = "butchery_2"
CODES = ("dry_branch","raw_firewood","hazel_rod","bast","wolf_fang","rusty_nails")
NAMES = {"dry_branch":"Сухой сук","bast":"Пучок лыка","wolf_fang":"Волчий клык","rusty_nails":"Ржавые гвозди","raw_firewood":"Дрова","hazel_rod":"Гибкий орешник"}
STATIONS = ("table172","vat172","drying172")
MOVES = {"floor172:inspect":"wp_ledger","floor172:chest":"wp_chest",
         **{"floor172:station:"+name:"wp_"+name for name in STATIONS}}
DECISIONS = {
    "preserve": ("Сохранить страницу нетронутой","Книгу оставили в целости. Борислав велел не вырывать ни листа: из обрывков уже однажды собрали беду."),
    "share": ("Сделать копию для общины","Несовпадающие записи перенесли на бересту. Борислав кивнул: память нескольких людей надёжнее одной сырой книги."),
    "question": ("Отметить несходящуюся дату","Отметка осталась в книге. Борислав задумался: кто-то знал, что под прежним заслоном ещё есть живое."),
}
BRANCH_LINES = {
    "restore":"— Переправа снова у людей благодаря тебе. Пора вернуть и то, что мы прятали под своим очагом.",
    "burn":"— Старую гать мы не вернём. Но кое-что уцелело у нас под ногами; это может пригодиться людям с сухой дороги.",
    "secret":"— Ты умеешь держать при себе непонятные знаки. Один такой на двери под нашими половицами; пора взглянуть.",
}
BRIEF = (" — Двадцать лет не открывал эту дверь. Первые десять боялся того, что оттуда выйдет. "
         "Остальные десять — того, что там никого не осталось. Спустись в Сырую клеть, осмотри каменный проём.")
MARK = ("Под рыжим железом проступает тройная межевая насечка. Знак Хранителей. "
        "Старые подпорки сгнили. Нужны жерди, лыко и крепёж: клыки или гвозди. "
        "Если община уже расчистила проход, платить второй раз не надо.")
LEDGER = ("В книге учёта одна строка выбивается из остальных. После даты официального запечатывания Схрона "
          "кто-то продолжал выдавать соль, масло для ламп и сушёные припасы на нижний ярус. "
          "Имен нет, только знакомая межевая насечка.")


def enabled():
    return getattr(settings,"enable_floor172",False)


def eligible(raw):
    m=(raw or {}).get(mire063.KEY) or {}
    if not isinstance(m,dict):return False
    return (m.get("status")=="complete" and m.get("rewardStatus")=="granted" and
            m.get("decision") in mire063.DECISIONS and mire063.BOSS in (m.get("defeated") or ()) and
            m.get("atHut",True) is True)


def personal(raw):
    s=(raw or {}).get(KEY) or {}
    if not isinstance(s,dict):s={}
    return {k:s.get(k) is True for k in ("briefed","marked","visited","ledger","reported")} | {
        "decision":s.get("decision") if s.get("decision") in DECISIONS else None,
        "completed":s.get("reported") is True
    }


def entitlement(raw):
    s=personal(raw)
    return eligible(raw) and s["briefed"] and s["marked"]


def require(ok, text):
    if not ok:
        raise HTTPException(409,text)


def current_room(char):
    return (char.narrative or {}).get("room",char.room_location)


def at(char, wp, nav=ROOM_NAV):
    p=(char.narrative or {}).get("position")
    return bool(p and len(p)==2 and nav.is_point_walkable(tuple(p)) and math.dist(p,nav.waypoints[wp])<=4)


def idle(char):
    raw=char.narrative or {}
    return (char.onboarding_step>=5 and char.status==CharacterStatus.IDLE and not raw.get("edge")
            and not any(check(raw) for check in (mire063.away,ridge067.away,hunt087.away,grave173.any_away))
            and not life153.spirit(raw) and raw.get("arrive_at",0)<=time.time())


def accessible(char, room):
    return (enabled() and room is not None and room.hut_id==char.hut_id and room.room_code==ROOM
            and room.is_unlocked and char.onboarding_step>=5 and entitlement(char.narrative or {}))


def can_use_station(char,room,station):
    return (station in STATIONS and accessible(char,room) and idle(char) and
            current_room(char)==ROOM and char.room_location==ROOM and at(char,"wp_"+station))


def safe_material(item):
    return item.rarity in (ItemRarity.COMMON,ItemRarity.TRASH) and depositable(item)


async def inventory(db,char,*,lock=False):
    stmt=select(Item).where(Item.owner_char_id==char.id,Item.hut_id==char.hut_id,Item.template_code.in_(CODES),
                           Item.category==ItemCategory.RESOURCE,Item.quantity>0).order_by(Item.id)
    if lock:
        stmt=stmt.with_for_update().execution_options(populate_existing=True)
    return [i for i in (await db.scalars(stmt)).all() if safe_material(i)]


def payment(stock,owned,progress):
    # Existing shared stock first. A missing fang is replaced by two nails;
    # previously contributed single legacy nail is only credited if not in stock.
    need={"dry_branch":20,"bast":10,"wolf_fang":min(5,max(0,stock.get("wolf_fang",0))+max(0,owned.get("wolf_fang",0)))}
    if settings.enable_wood226:
        # Keep exactly 20 units of real construction wood. The quote lists
        # actual alternate lumber only when ordinary branches are insufficient.
        # Never charge an already paid room or an unconfirmed substitute.
        available=lambda code:max(0,stock.get(code,0))+max(0,owned.get(code,0))
        left=20-min(20,available("dry_branch"))
        for code in ("raw_firewood","hazel_rod"):
            need[code]=min(left,available(code))
            left-=need[code]
        need["dry_branch"]=20-need["raw_firewood"]-need["hazel_rod"]
    need["rusty_nails"]=2*(5-need["wolf_fang"])
    credit=min(need["rusty_nails"],max(0,min(1,progress.get("rusty_nails",0))-stock.get("rusty_nails",0)))
    rows=[]
    for code in CODES:
        n=need.get(code,0)
        if not n:
            continue
        st=max(0,stock.get(code,0)); own=max(0,owned.get(code,0))
        old=credit if code=="rusty_nails" else 0
        shared=min(st,n-old); personal=min(own,n-old-shared)
        rows.append(dict(code=code,name=NAMES[code],needed=n,stock=st,owned=own,fromShared=shared,
                         fromOwn=personal,credit=old,missing=n-old-shared-personal))
    return rows


def quote(rows,rev,house,room):
    # Quote binds actual debit and current shared revision, not a client-priced command.
    payload=[rev,(house.world_flags or {}).get("community_rev",0),str(room.id),rows]
    return hashlib.sha256(json.dumps(payload,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()[:32]


def totals(items):
    result={}
    for i in items:
        result[i.template_code]=result.get(i.template_code,0)+i.quantity
    return result


async def load_room(db,char,*,lock=False):
    stmt=select(HutRoom).where(HutRoom.hut_id==char.hut_id,HutRoom.room_code==ROOM)
    return await db.scalar(stmt.with_for_update().execution_options(populate_existing=True) if lock else stmt)


async def public(db,char,*,house=None,room=None):
    raw=char.narrative or {}
    s=personal(raw)
    result=dict(enabled=enabled(),eligible=eligible(raw),open=False,canUnlock=False,cost=[],**s)
    if not enabled():
        return result
    if not eligible(raw):
        # The common door can be open even if this player has not earned a
        # personal entrance. Avoid querying any room during personal prologue.
        if char.onboarding_step>=5:
            room=room or await load_room(db,char)
            result["open"]=bool(room and room.is_unlocked)
        result["reason"]="Борислав пока не дал поручения об этом проходе. Продолжи основную историю."
        return result
    room=room or await load_room(db,char)
    if room is None:
        result["reason"]="Проход пока недоступен."
        return result
    result["open"]=bool(room.is_unlocked)
    if s["briefed"]:
        result["briefText"]=BRANCH_LINES[raw[mire063.KEY]["decision"]]+BRIEF
    if s["marked"]:
        result["markText"]=MARK+(" Вместо недостающих сучьев подойдут дрова или ореховые прутья; в смете будет указан точный расход." if settings.enable_wood226 else "")
    if s["ledger"]:
        result["ledgerText"]=LEDGER
        result["decisions"]=[{"id":k,"label":v[0]} for k,v in DECISIONS.items()]
    if s["decision"]:
        result["decisionText"]=DECISIONS[s["decision"]][0]
    if s["reported"] and s["decision"]:
        result["reportText"]=DECISIONS[s["decision"]][1]
    if not s["briefed"]:
        result["reason"]="Поговори с Бориславом об уцелевших помещениях."
    elif not s["marked"]:
        result["reason"]="Осмотри старую дверь в Сырой клети."
    elif not room.is_unlocked:
        house=house or await db.get(Hut,char.hut_id)
        if not house:
            return result
        rows=payment(house.shared_storage or {},totals(await inventory(db,char)),room.unlock_progress or {})
        result["cost"]=rows
        result["canUnlock"]=not any(r["missing"] for r in rows) and current_room(char)=="cellar_1" and at(char,"wp_rune_door",CELLAR)
        result["quote"]=quote(rows,raw.get("revision",0),house,room)
        if not any(r["missing"] for r in rows):
            result["reason"]="Материалов хватает. Подойди к двери и подтверди смету."
        else:
            result["reason"]="Не хватает материалов для безопасного прохода."
    return result


def update_personal(char,**change):
    raw=char.narrative or {}
    char.narrative={**raw,KEY:{**(raw.get(KEY) or {}),**change}}


async def unlock(db,char,house,room,expected):
    require(enabled() and entitlement(char.narrative),"Сначала осмотри знак на двери.")
    require(room and room.hut_id==char.hut_id and house and house.id==char.hut_id,"Состав избы изменился.")
    require(idle(char) and current_room(char)=="cellar_1" and at(char,"wp_rune_door",CELLAR),"Подойди к старой двери.")
    if room.is_unlocked:
        return False
    # Caller locks hut, character, and room in stable order; only now lock item stacks.
    items=await inventory(db,char,lock=True)
    stock=dict(house.shared_storage or {})
    flags=dict(house.world_flags or {})
    rows=payment(stock,totals(items),room.unlock_progress or {})
    require(expected and expected==quote(rows,(char.narrative or {}).get("revision",0),house,room),
            "Смета изменилась. Проверь материалы и подтверди снова.")
    require(not any(row["missing"] for row in rows),"Для прохода не хватает материалов.")
    for row in rows:
        code=row["code"]; shared=row["fromShared"]; remaining=row["fromOwn"]
        if shared:
            stock[code]-=shared
        for i in items:
            if i.template_code!=code or not remaining:
                continue
            n=min(remaining,i.quantity)
            i.quantity-=n;remaining-=n
            if not i.quantity:
                await db.delete(i)
        require(not remaining,"Содержимое сумки изменилось.")
    room.is_unlocked=True
    room.unlock_progress={**(room.unlock_progress or {}),"floor172_paid":{r["code"]:r["needed"] for r in rows}}
    house.season_chapter=max(house.season_chapter,2)
    house.shared_storage=stock
    note="Открыт Мясницкий погреб"
    line=f"{datetime.now(timezone.utc):%d.%m %H:%M} · {char.name} · {note}"
    delta={r["code"]:-r["fromShared"] for r in rows if r["fromShared"]}
    flags["chronicle"]=[line,*flags.get("chronicle",[])[:11]]
    if delta:
        flags["ledger053"]=[{"line":line,"delta":delta},*flags.get("ledger053",[])[:19]]
    house.world_flags={**flags,"community_rev":flags.get("community_rev",0)+1,"community_note":note}
    return True


def story_action(char,action):
    """No inventory, reward or shared story flags; all returns are idempotent."""
    raw=char.narrative or {}
    require(enabled() and eligible(raw) and idle(char),"Сначала заверши предыдущую главу и вернись к очагу.")
    s=personal(raw)
    if action=="floor172:brief":
        require(current_room(char)=="izba","Борислав ждёт в избе.")
        if s["briefed"]:return False
        update_personal(char,briefed=True)
    elif action=="floor172:read":
        require(entitlement(raw) and s["visited"] and current_room(char)==ROOM and at(char,"wp_ledger"),
                "Подойди к книге учёта.")
        if s["ledger"]:return False
        update_personal(char,ledger=True)
    elif action.startswith("floor172:decision:"):
        option=action.rsplit(":",1)[1]
        require(option in DECISIONS and s["ledger"] and current_room(char)==ROOM and at(char,"wp_ledger"),"Сначала прочитай книгу.")
        require(not s["decision"] or s["decision"]==option,"Решение уже принято.")
        if s["decision"]:return False
        update_personal(char,decision=option)
    elif action=="floor172:report":
        require(current_room(char)=="izba" and s["decision"],"Вернись к Бориславу с прочитанной записью.")
        if s["reported"]:return False
        update_personal(char,reported=True)
        char.biography_log=[*(char.biography_log or []),
            {"ts":"floor172:report","text":"Под половицами. "+DECISIONS[s["decision"]][1]}]
    else:
        raise HTTPException(409,"Нельзя выполнить это действие.")
    return True


def evacuate(char):
    raw=char.narrative or {}
    if raw.get("room")!=ROOM and char.room_location!=ROOM:
        return False
    point=CELLAR.waypoints["wp_rune_door"]
    char.narrative={**raw,"room":"cellar_1","position":point,"revision":raw.get("revision",0)+1,"arrive_at":0}
    char.room_location="cellar_1"
    char.pos_x,char.pos_y=point[0]/540,point[1]/960
    return True


async def evacuate_all(db):
    if enabled():
        return 0
    # Only actual inhabitants of the new room; no global save reset.
    rows=(await db.scalars(select(Character).where(or_(Character.room_location==ROOM,Character.narrative["room"].astext==ROOM)).order_by(Character.id).with_for_update())).all()
    for char in rows:
        evacuate(char)
    if rows:
        await db.commit()
    return len(rows)
