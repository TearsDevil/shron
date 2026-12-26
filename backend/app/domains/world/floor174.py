"""The existing third underground room and its personal Last Hearth epilogue.

Physical access, payment, furnace restoration and personal story facts are
separate. All shared changes use the established hut→character→room→item lock
order in the native v030 command. No new schema or parallel crafting engine.
"""
from __future__ import annotations

from datetime import datetime, timezone
from sqlalchemy import or_, select

from app.core.config import settings
from app.domains.hut.stores import depositable
from app.domains.world import floor172, grave173
from app.domains.world.navigation_030 import (
    DEFAULT_CELLAR_1_NAVMESH, DEFAULT_BUTCHERY_2_NAVMESH as LOWER,
    DEFAULT_SMELTERY_3_NAVMESH as NAV,
)
from app.models.game import Character, Hut, HutRoom, Item, ItemCategory, ItemRarity

KEY = "floor174"
ROOM = "smeltery_3"
STATIONS = ("forge174", "anvil174", "grind174")
MOVES = {"floor174:chest": "wp_chest",
         **{"floor174:station:"+name: "wp_"+name for name in STATIONS}}
COST = {"marsh_ore": 15, "rusty_nails": 10, "bog_amber": 1}
RESTORE_COST = {"dry_branch": 1}
NAMES = {"marsh_ore":"Болотная руда","rusty_nails":"Ржавые гвозди",
         "bog_amber":"Болотный янтарь","dry_branch":"Сухой сук"}
FLAGS = ("briefed","inspected","marked","opened","visited","surveyed","fired",
         "produced","clue","reported")
BRANCH_LINES = {
    "open":"— Благодаря тебе имя Ермила снова на свету. Хорошо. Только светом не очень-то удобно расчистить завал.",
    "sealed":"— Оставил запись под печатью? Верно. Здесь внизу печатей достаточно, но не все стоит ломать.",
    "release":"— Отделил имя мастера от чужого долга. Не всякому это по силам. Посмотрим, что осталось от его ремесла.",
}
BRIEF = (" — Под Мясницким погребом старый ход. Проверь его ещё раз; если знак тот же, "
         "расчистим проход и посмотрим, что уцелело от кузницы Хранителей.")
INSPECT = "На пыльном полу у запечатанного прохода видны полосы старого металла, а не свежие следы. Осмотри клеймо."
MARK = ("Три зарубки образуют то же клеймо, что на Погосте. Каменную раму надо укрепить: "
        "руда, гвозди и болотный янтарь уже внесены в старую смету. При оплаченном проходе платить снова не нужно.")
SURVEY = ("Меха уцелели, камни горна холодны. В укромной нише ещё есть растопка, но для розжига нужен сухой сук. "
          "Расчистка и первое восстановление общие, осмотр и память о находках — твои.")
FIRE = ("Уголь зашипел. На стене ожила копоть, и наковальня выступила из сумрака. "
        "Попробуй выплавить металл по существующей кузнечной формуле.")
CLUE = ("На наковальне лежит незавершённый клинок — ещё не оружие. На его основании три насечки "
        "и знакомый знак, похожий на отметину на твоём запястье. Неизвестно, для кого ковали этот клинок. "
        "Его лучше оставить здесь и показать знак Бориславу.")
DECISIONS = {
    "keep":("Оставить клинок на наковальне","— Этот клинок ковали для Хранителя. Какого? Не знаю. "
            "Верно: незавершённое оружие от поспешных ответов сильнее не станет."),
    "share":("Перерисовать знак на бересту","— Узнаю клеймо. В нижних описях были такие же знаки. "
             "Сбереги рисунок: память у нас крепкая, но бумага иногда крепче."),
    "question":("Спросить о знаке на запястье","— Если бы я знал, кто ты такой, не стал бы вытаскивать тебя из сугроба. "
                "Хотя нет. Вытащил бы. Но сначала обыскал."),
}
REPORT_TAIL = (" Борислав допускает, что знахари могли знать владельца знака. Под Знахарским чуланом "
               "ещё одна запечатанная тайна, но безопасный проход к нему пока неизвестен.")


def enabled():
    return floor172.enabled() and getattr(settings,"enable_floor174",False)


def eligible(raw):
    # Completed chapter is authoritative even if disabled by a rollback flag;
    # no new grave173 content/read-access is necessary to revisit earned rights.
    s=grave173.saved(raw or {})
    return grave173.complete(s) and s.get("ending") in BRANCH_LINES and grave173.eligible(raw or {})


def personal(raw):
    s=(raw or {}).get(KEY) or {}
    if not isinstance(s,dict):
        s={}
    return {k:s.get(k) is True for k in FLAGS} | {
        "decision":s.get("decision") if s.get("decision") in DECISIONS else None,
        "completed":s.get("reported") is True,
    }


def entitlement(raw):
    s=personal(raw)
    return eligible(raw) and s["briefed"] and s["inspected"] and s["marked"] and floor172.entitlement(raw)


def update_personal(char,**change):
    raw=char.narrative or {}
    char.narrative={**raw,KEY:{**(raw.get(KEY) or {}),**change}}


def current_room(char):
    return floor172.current_room(char)


def fired(room):
    return bool(room and (room.stations or {}).get("forge174_restored") is True)


def accessible(char,room):
    return bool(enabled() and room is not None and room.room_code==ROOM and room.hut_id==char.hut_id
                and room.is_unlocked and char.onboarding_step>=5 and entitlement(char.narrative or {}))


def at(char,wp,nav=NAV):
    return floor172.at(char,wp,nav)


def chest_access(char,room=None):
    # Room checks are server-side when mutation calls pass the actual room.
    return (enabled() and entitlement(char.narrative or {}) and
            (room is None or accessible(char,room)) and floor172.idle(char)
            and current_room(char)==ROOM and char.room_location==ROOM and at(char,"wp_chest"))


def can_use_station(char,room,station):
    s=personal(char.narrative or {})
    return (station in STATIONS and accessible(char,room) and floor172.idle(char)
            and current_room(char)==ROOM and char.room_location==ROOM and at(char,"wp_"+station)
            and fired(room) and s["surveyed"] and s["fired"])


def mark_production(char):
    if not personal(char.narrative)["produced"]:
        update_personal(char,produced=True)
        return True
    return False


def safe_material(item):
    return item.rarity in (ItemRarity.COMMON,ItemRarity.TRASH) and depositable(item)


async def inventory(db,char,codes,*,lock=False):
    stmt=select(Item).where(Item.owner_char_id==char.id,Item.hut_id==char.hut_id,Item.template_code.in_(tuple(codes)),
                           Item.category==ItemCategory.RESOURCE,Item.quantity>0).order_by(Item.id)
    if lock:
        stmt=stmt.with_for_update().execution_options(populate_existing=True)
    return [i for i in (await db.scalars(stmt)).all() if safe_material(i)]


def payment(stock,owned,progress,cost=COST):
    rows=[]
    for code,n in cost.items():
        st=max(0,int(stock.get(code,0))); own=max(0,int(owned.get(code,0)))
        # Legacy earmarked progress was historically also credited to stock;
        # never count it twice. New payments have their own audit metadata.
        paid=progress.get(code,0)
        paid=max(0,min(n,paid)) if isinstance(paid,int) and not isinstance(paid,bool) else 0
        credit=max(0,paid-st)
        shared=min(st,n-credit); own_debit=min(own,n-credit-shared)
        rows.append(dict(code=code,name=NAMES[code],needed=n,stock=st,owned=own,fromShared=shared,
                         fromOwn=own_debit,credit=credit,missing=n-credit-shared-own_debit))
    return rows


async def load_room(db,char,*,lock=False):
    stmt=select(HutRoom).where(HutRoom.hut_id==char.hut_id,HutRoom.room_code==ROOM)
    return await db.scalar(stmt.with_for_update().execution_options(populate_existing=True) if lock else stmt)


async def lower_open(db,char):
    return floor172.accessible(char,await floor172.load_room(db,char))


def quote(rows,raw,house,room):
    return floor172.quote(rows,raw.get("revision",0),house,room)


async def public(db,char,*,house=None,room=None):
    raw=char.narrative or {}; s=personal(raw)
    out=dict(enabled=enabled(),eligible=eligible(raw),open=False,canUnlock=False,cost=[],
             restored=False,canRestore=False,restoreCost=[],**s)
    if not enabled():
        return out
    # No spoilers to a hero who hasn't earned the personal story.
    if not out["eligible"]:
        out["reason"]="Продолжи основную историю на Погосте."
        return out
    room=room or await load_room(db,char)
    if not room or not await lower_open(db,char):
        out["reason"]="Сначала открой проход в Мясницкий погреб."
        return out
    out["open"]=bool(room.is_unlocked)
    out["restored"]=fired(room)
    if s["briefed"]:
        out["briefText"]=BRANCH_LINES[grave173.saved(raw)["ending"]]+BRIEF
    if s["inspected"]:
        out["inspectText"]=INSPECT
    if s["marked"]:
        out["markText"]=MARK
    if s["surveyed"]:
        out["surveyText"]=SURVEY
    if s["fired"]:
        out["fireText"]=FIRE
    if s["clue"]:
        out["clueText"]=CLUE
        out["decisions"]=[{"id":k,"label":v[0]} for k,v in DECISIONS.items()]
    if s["decision"]:
        out["decisionText"]=DECISIONS[s["decision"]][0]
    if s["reported"] and s["decision"]:
        out["reportText"]=DECISIONS[s["decision"]][1]+REPORT_TAIL
    if not s["briefed"]:
        out["reason"]="Поговори с Бориславом о кузнице."
    elif not s["inspected"]:
        out["reason"]="Осмотри запечатанный проход в погребе."
    elif not s["marked"]:
        out["reason"]="Рассмотри клеймо на нижнем люке."
    elif not room.is_unlocked:
        house=house or await db.get(Hut,char.hut_id)
        if house:
            rows=payment(house.shared_storage or {},floor172.totals(await inventory(db,char,COST)),room.unlock_progress or {})
            out["cost"]=rows
            out["canUnlock"]=not any(r["missing"] for r in rows) and current_room(char)==floor172.ROOM and at(char,"wp_lower_hatch174",LOWER)
            out["quote"]=quote(rows,raw,house,room)
            out["reason"]="Материалов хватает. Подтверди смету у люка." if not any(r["missing"] for r in rows) else "Не хватает материалов для безопасного прохода."
    elif not s["visited"]:
        out["reason"]="Спустись в Старую плавильню."
    elif not s["surveyed"]:
        out["reason"]="Осмотри заброшенный горн."
    elif not s["fired"]:
        out["reason"]="Подтверди первый розжиг горна."
        if fired(room):
            out["canRestore"]=current_room(char)==ROOM and at(char,"wp_forge174")
            house=house or await db.get(Hut,char.hut_id)
            if house: out["restoreQuote"]=quote([],raw,house,room)
            out["reason"]="Горн уже восстановлен общиной. Осмотри огонь без повторной оплаты."
        else:
            house=house or await db.get(Hut,char.hut_id)
            if house:
                rows=payment(house.shared_storage or {},floor172.totals(await inventory(db,char,RESTORE_COST)),{},RESTORE_COST)
                out["restoreCost"]=rows
                out["canRestore"]=not any(r["missing"] for r in rows) and current_room(char)==ROOM and at(char,"wp_forge174")
                out["restoreQuote"]=quote(rows,raw,house,room)
    elif not s["produced"]:
        out["reason"]="Выполни первую производственную операцию у горна."
    elif not s["clue"]:
        out["reason"]="Исследуй незавершённый клинок на наковальне."
    elif not s["decision"]:
        out["reason"]="Выбери, как поступить с находкой."
    elif not s["reported"]:
        out["reason"]="Доложи Бориславу о знаке."
    return out


async def debit(db,char,house,room,expected,cost,progress,note):
    items=await inventory(db,char,cost,lock=True)
    stock=dict(house.shared_storage or {}); flags=dict(house.world_flags or {})
    rows=payment(stock,floor172.totals(items),progress,cost)
    floor172.require(expected and expected==quote(rows,char.narrative or {},house,room),
                     "Смета изменилась. Проверь материалы и подтверди снова.")
    floor172.require(not any(row["missing"] for row in rows),"Не хватает материалов.")
    for row in rows:
        code=row["code"]; shared=row["fromShared"]; own=row["fromOwn"]
        if shared:
            stock[code]-=shared
        for item in items:
            if item.template_code!=code or not own: continue
            n=min(own,item.quantity); item.quantity-=n; own-=n
            if item.quantity==0: await db.delete(item)
        floor172.require(not own,"Содержимое сумки изменилось.")
    line=f"{datetime.now(timezone.utc):%d.%m %H:%M} · {char.name} · {note}"
    delta={row["code"]:-row["fromShared"] for row in rows if row["fromShared"]}
    flags["chronicle"]=[line,*flags.get("chronicle",[])[:11]]
    if delta:
        flags["ledger053"]=[{"line":line,"delta":delta},*flags.get("ledger053",[])[:19]]
    house.shared_storage=stock
    house.world_flags={**flags,"community_rev":flags.get("community_rev",0)+1,"community_note":note}
    return {r["code"]:r["needed"] for r in rows}


async def unlock(db,char,house,room,expected):
    floor172.require(enabled() and entitlement(char.narrative) and await lower_open(db,char),"Сначала осмотри клеймо прохода.")
    floor172.require(house and room and house.id==char.hut_id and room.hut_id==char.hut_id,"Состав избы изменился.")
    floor172.require(floor172.idle(char) and current_room(char)==floor172.ROOM and at(char,"wp_lower_hatch174",LOWER),"Подойди к запечатанному проходу.")
    if room.is_unlocked:
        if personal(char.narrative)["opened"]: return False
        update_personal(char,opened=True); return True
    paid=await debit(db,char,house,room,expected,COST,room.unlock_progress or {},"Открыта Старая плавильня")
    room.is_unlocked=True
    room.unlock_progress={**(room.unlock_progress or {}),"floor174_paid":paid}
    # The actual new room (not a personal story flag) advances the existing
    # physical short-route tier, never reducing a legacy higher tier.
    house.season_chapter=max(house.season_chapter,3)
    update_personal(char,opened=True)
    return True


async def restore_forge(db,char,house,room,expected):
    s=personal(char.narrative)
    floor172.require(accessible(char,room) and house and house.id==char.hut_id and floor172.idle(char)
                     and s["surveyed"] and current_room(char)==ROOM and at(char,"wp_forge174"),
                     "Сначала осмотри горн в плавильне.")
    if s["fired"]: return False
    if not fired(room):
        await debit(db,char,house,room,expected,RESTORE_COST,{},"Восстановлен горн Старой плавильни")
        room.stations={**(room.stations or {}),"forge174_restored":True}
    update_personal(char,fired=True)
    return True


def story_action(char,action,room=None):
    raw=char.narrative or {}; s=personal(raw)
    floor172.require(enabled() and eligible(raw) and floor172.idle(char),"Сначала заверши расследование Погоста и вернись к очагу.")
    if action=="floor174:brief":
        floor172.require(current_room(char)=="izba","Борислав ждёт в избе.")
        if s["briefed"]:return False
        update_personal(char,briefed=True)
    elif action=="floor174:mark":
        floor172.require(s["briefed"] and s["inspected"] and current_room(char)==floor172.ROOM
                         and at(char,"wp_lower_hatch174",LOWER),"Сначала осмотри запечатанный проход.")
        if s["marked"]:return False
        update_personal(char,marked=True,opened=bool(room and room.is_unlocked))
    elif action=="floor174:survey":
        floor172.require(accessible(char,room) and s["visited"] and current_room(char)==ROOM
                         and at(char,"wp_forge174"),"Подойди к горну.")
        if s["surveyed"]:return False
        update_personal(char,surveyed=True)
    elif action=="floor174:clue":
        floor172.require(accessible(char,room) and s["produced"] and current_room(char)==ROOM
                         and at(char,"wp_anvil174"),"Сначала выполни кузнечную операцию и подойди к наковальне.")
        if s["clue"]:return False
        update_personal(char,clue=True)
    elif action.startswith("floor174:decision:"):
        option=action.rsplit(":",1)[1]
        floor172.require(accessible(char,room) and option in DECISIONS and s["clue"] and current_room(char)==ROOM
                         and at(char,"wp_anvil174"),"Сначала осмотри находку на наковальне.")
        floor172.require(not s["decision"] or s["decision"]==option,"Решение уже принято.")
        if s["decision"]:return False
        update_personal(char,decision=option)
    elif action=="floor174:report":
        floor172.require(current_room(char)=="izba" and s["clue"] and s["decision"],"Вернись к Бориславу с находкой.")
        if s["reported"]:return False
        update_personal(char,reported=True)
        char.biography_log=[*(char.biography_log or []),
                            {"ts":"floor174:report","text":"Дым старого горна. "+DECISIONS[s["decision"]][1]+REPORT_TAIL}]
    else:
        floor172.require(False,"Нельзя выполнить это действие.")
    return True


def evacuate(char,lower_available=True):
    raw=char.narrative or {}
    if raw.get("room")!=ROOM and char.room_location!=ROOM:
        return False
    to=floor172.ROOM if lower_available else "cellar_1"
    point=LOWER.waypoints["wp_lower_hatch174"] if lower_available else DEFAULT_CELLAR_1_NAVMESH.waypoints["wp_rune_door"]
    char.narrative={**raw,"room":to,"position":point,"revision":raw.get("revision",0)+1,"arrive_at":0}
    char.room_location=to
    char.pos_x,char.pos_y=point[0]/540,point[1]/960
    return True


async def permitted_here(db,char):
    return accessible(char,await load_room(db,char)) and await lower_open(db,char)


async def evacuate_all(db):
    if enabled():return 0
    rows=(await db.scalars(select(Character).where(or_(Character.room_location==ROOM,
          Character.narrative["room"].astext==ROOM)).order_by(Character.id).with_for_update())).all()
    for char in rows:
        evacuate(char,await lower_open(db,char))
    if rows: await db.commit()
    return len(rows)
