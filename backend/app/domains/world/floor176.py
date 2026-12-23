"""Herbalist's physical common room and personal Last Hearth V epilogue.

Uses the native v030 transaction, ordinary workshop formulas and existing
HutRoom metadata. No extra stacks, currency, schema or duplicate life system.
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import or_, select

from app.core.config import settings
from app.domains.world import floor172, floor174, memory175, life153
from app.domains.world.navigation_030 import (
    DEFAULT_CELLAR_1_NAVMESH as CELLAR,
    DEFAULT_BUTCHERY_2_NAVMESH as BUTCHERY,
    DEFAULT_SMELTERY_3_NAVMESH as LOWER,
    DEFAULT_HERBALIST_4_NAVMESH as NAV,
)
from app.models.game import Character, Hut, HutRoom

KEY="floor176"
ROOM="herbalist_4"
STATIONS=("healer","cauldron","shelf","ledger")
MOVES={"floor176:chest":"wp_chest", **{"floor176:station:"+s:"wp_"+s for s in STATIONS}}
COST={"eternal_ember":2,"marsh_slime":5}
RESTORE_COST={"dry_branch":1}
CREDIT_KEY="floor176_ember_credit"
TREAT_COST={"rags":2,"bast":1,"wolf_sinew":1}
TREAT_SECONDS=7200
NAMES={"eternal_ember":"Угли вечного горна","marsh_slime":"Болотная слизь","dry_branch":"Сухой сук",
       "ash_dust":"Зола","rags":"Ветошь","bast":"Лыко","wolf_sinew":"Волчья жила"}
SOURCES={
    "eternal_ember":"Горелый погост: редкая находка берёзового дупла. Недостающую смету можно зачесть у восстановленного горна после разговора и осмотра печати.",
    "marsh_slime":"Гнилая Топь: успешный поиск у старого колодца. Охота на Пиявочника: одна слизь за подтверждённую победу.",
    "dry_branch":"Лесные вылазки, сухие ветви; общий ларь.",
    "ash_dust":"Старые кострища и зола Погоста.",
    "rags":"Старая Опушка, тюк у опрокинутого воза; разбор ткани.",
    "bast":"Древесное лыко в лесных вылазках; охота на Мавку.",
    "wolf_sinew":"Лесные тропы, коробейник, Крутовой волк.",
}
FLAGS=("briefed","inspected","marked","opened","visited","surveyed","fired","produced","archived","clue","reported")
BRANCH_LINES={
    "keep":"— Клинок без имени оставили там, где он лежал. Разумно. Знак всё равно ведёт к лекарю.",
    "share":"— Свидетельство осталось у очага. Хорошо; второй экземпляр памяти никогда не помешает.",
    "question":"— Имя пока не назвали. Честнее так. Старые знахари нередко записывали больше, чем говорили.",
}
BRIEF=(" Борислав показывает на зарубку, обозначавшую путь к лекарю: под плавильней старый чулан. Он обещает помочь "
       "восстановить проход, если углей не хватает: у настоящего горна можно разобрать старый жаровый запас, "
       "а пригодную часть сразу отправить в печать. Ни одного угля на продажу. Сперва осмотри проход.")
INSPECT=("На каменной рамке отпечатаны три межевые насечки и две расходящиеся черты. Откуда-то тянет дымом "
         "и сухой мятой. Рассмотри знахарскую печать.")
MARK=("Черты ведут к жаровой кладке. Два угля и пять порций слизи должны удержать печать при раскрытии. "
      "Борислав показал, как у восстановленного горна зачесть недостающие угли за сухую растопку. "
      "Если община проход уже оплатила, повторять работу не нужно.")
SURVEY=("Травы рассыпались в труху, но стол можно отчистить; полка и котёл целы. Между банками — пустое "
        "место, будто кто-то вынес журнал в последний момент. Запусти котёл, приготовь настоящее лекарство.")
FIRE=("От камней пахнет мятой и влажным деревом. Котёл перестал быть куском железа. "
      "Теперь проверь рабочий рецепт; необходимые припасы будут израсходованы как прежде.")
ARCHIVE=("На полке сохранились два листа: список несения смены и опись перевязок, где время отмечено той же рукой. "
         "Обе записи подтверждают: пациента с отмеченным запястьем внесли в убежище ещё до того, как Борислав "
         "доложил о находке в снегу. Листы не называют человека по имени. Проверь журнал у стола.")
CLUE=("В старом журнале: «Доставлен без сознания. Дыхание слабое. Пульса не нащупал. "
      "На третьи сутки попросил воды». Ниже другой рукой: «Бориславу больше не доверять ведение журнала». "
      "В обеих бумагах один номер перевязки. Рядом с общим знаком лекарь зарисовал тонкий рубец с развилкой; "
      "ты узнаёшь этот старый рубец на своём запястье. Не общий знак, а совокупность этих свидетельств "
      "подтверждает твоё лечение здесь до рассказа о сугробе. "
      "Слабый пульс могли не почувствовать; запись не доказывает смерть, бессмертие или истинность видений. "
      "На полях знак старосты и отметка о переносе копии описи к древнему капищу.")
DECISIONS={
    "trust":("Довериться Бориславу","— Лечили тебя здесь, ещё до той ночи. Я нашёл тебя на дороге обратно. "
             "Думал, что подробностями доведу тебя до новой лихорадки. Знахари меня тоже не жаловали."),
    "question":("Потребовать объяснений","— Врал? Умолчал. Тогда казалось, что это одно и то же. Теперь вижу, что нет. "
                "Ты был у лекарей раньше; я видел запись своими глазами."),
    "hide":("Скрыть обнаруженную запись","Борислав не узнаёт, что тебе удалось сверить запись. "
            "Ты оставляешь оригинал на месте и сохраняешь личный вывод; старик только подтверждает, что нижние описи переносил староста."),
    "investigate":("Продолжить самостоятельное расследование","Ты спрашиваешь лишь о порядке старых смен. "
                   "Борислав отвечает: копии уносили к старосте; последний приказ отмечен знаком капища. "
                   "Проверять остальное придётся по независимым свидетельствам."),
}
REPORT_TAIL=(" Следы старосты ведут к запечатанному Древнему капищу. Это ещё не доказательство его судьбы. "
             "Безопасный проход туда и дальнейшее расследование пока недоступны.")
NATIVE_RECIPES={"field_wrap":"healer","antivenom":"cauldron","tonic":"cauldron","amber_ward_talisman":"shelf"}
PROVISION_RECIPES={
    "washed_rag_wrap":"healer","sinew_wrap":"healer","wolf_field_kit":"healer","guard_press":"healer",
    "charcoal_filter":"cauldron","bone_filter":"cauldron","leech_filter":"cauldron",
    "wreath_poultice":"cauldron","marsh_light_infusion":"cauldron","cold_filter":"cauldron",
}


def recipe_station(code):
    return (NATIVE_RECIPES | PROVISION_RECIPES).get(code)


def enabled():
    return memory175.enabled() and getattr(settings,"enable_floor176",False)


def eligible(raw):
    return memory175.eligible(raw or {}) and memory175.complete(memory175.saved(raw or {}))


def personal(raw):
    s=(raw or {}).get(KEY) or {}
    if not isinstance(s,dict): s={}
    return {k:s.get(k) is True for k in FLAGS} | {
        "decision":s.get("decision") if s.get("decision") in DECISIONS else None,
        "completed":s.get("reported") is True,
    }


def entitlement(raw):
    s=personal(raw)
    return eligible(raw) and s["briefed"] and s["inspected"] and s["marked"] and floor174.entitlement(raw)


def update_personal(char,**change):
    raw=char.narrative or {}
    char.narrative={**raw,KEY:{**(raw.get(KEY) or {}),**change}}


current_room=floor172.current_room


def at(char,wp,nav=NAV):
    return floor172.at(char,wp,nav)


def fired(room):
    return bool(room and (room.stations or {}).get("cauldron176_restored") is True)


def accessible(char,room):
    return bool(enabled() and room is not None and room.room_code==ROOM and room.hut_id==char.hut_id
                and room.is_unlocked and char.onboarding_step>=5 and entitlement(char.narrative or {}))


def at_room(char,room,wp,nav=NAV):
    return (floor172.idle(char) and current_room(char)==room and char.room_location==room and at(char,wp,nav))


def chest_access(char,room=None):
    return (enabled() and entitlement(char.narrative or {}) and (room is None or accessible(char,room))
            and at_room(char,ROOM,"wp_chest"))


def can_use_station(char,room,station):
    s=personal(char.narrative or {})
    return (station in STATIONS and accessible(char,room) and at_room(char,ROOM,"wp_"+station)
            and fired(room) and s["surveyed"] and s["fired"])


def mark_production(char):
    if not personal(char.narrative)["produced"]:
        update_personal(char,produced=True)
        return True
    return False


async def load_room(db,char,*,lock=False):
    stmt=select(HutRoom).where(HutRoom.hut_id==char.hut_id,HutRoom.room_code==ROOM)
    return await db.scalar(stmt.with_for_update().execution_options(populate_existing=True) if lock else stmt)


async def lower_open(db,char):
    return await floor174.permitted_here(db,char)


async def permitted_here(db,char):
    return accessible(char,await load_room(db,char)) and await lower_open(db,char)


def legacy_right(raw,smeltery_open,onboarding=5):
    """Only the old paid F3 + own 175 right grants the legacy short route."""
    return bool(enabled() and onboarding>=5 and smeltery_open and eligible(raw) and floor174.entitlement(raw))


async def room_open(db,hut_id):
    return bool(await db.scalar(select(HutRoom.is_unlocked).where(HutRoom.hut_id==hut_id,HutRoom.room_code==floor174.ROOM)))


def _count(value,maximum):
    return max(0,min(maximum,value)) if type(value) is int else 0


def payment(stock,owned,progress,cost=COST):
    rows=[]
    for code,n in cost.items():
        st=max(0,int(stock.get(code,0))); own=max(0,int(owned.get(code,0)))
        legacy=max(0,_count(progress.get(code,0),n)-st)
        work=min(n-legacy,_count(progress.get(CREDIT_KEY,0),COST["eternal_ember"])) if code=="eternal_ember" and cost==COST else 0
        # Legacy contributions mirrored in shared stock aren't counted twice.
        # Forge credit is nontransferable, explicit and limited only to this gate.
        credit=legacy+work
        shared=min(st,n-credit); own_debit=min(own,n-credit-shared)
        rows.append(dict(code=code,name=NAMES[code],needed=n,stock=st,owned=own,fromShared=shared,
                         fromOwn=own_debit,credit=credit,legacyCredit=legacy,workCredit=work,
                         missing=n-credit-shared-own_debit,source=SOURCES[code]))
    return rows


def quote(rows,raw,house,room):
    return floor172.quote(rows,raw.get("revision",0),house,room)


async def cost_rows(db,char,house,room,cost=COST,*,lock=False,progress=None,own_only=False):
    items=await floor174.inventory(db,char,cost,lock=lock)
    rows=payment({} if own_only else house.shared_storage or {},floor172.totals(items),
                 room.unlock_progress or {} if progress is None else progress,cost)
    return rows,items


def credit_amount(rows,room):
    missing=next((r["missing"] for r in rows if r["code"]=="eternal_ember"),0)
    return min(missing,2-_count((room.unlock_progress or {}).get(CREDIT_KEY,0),2))


def credit_cost(n):
    return {"dry_branch":3*n} if n>0 else {}


def credit_payload(rows,n,door_rows):
    return [*rows, {"creditUnits":n,"door":door_rows}]


def wound(raw,now=None):
    now=life153.now() if now is None else now
    if not life153.enabled() or life153.spirit(raw): return None
    sparks=(raw or {}).get("sparks153") or {}
    until=sparks.get("heavy_wound_until",0)
    last=sparks.get("last") or {}
    ident=last.get("id")
    # Real wounds are classified by the native life transaction. Never
    # fabricate a wound or use a client-supplied time/identity.
    if not isinstance(ident,str) or not ident or last.get("severity")!="heavy_wound" or type(until) not in (int,float):
        return None
    if (raw.get(KEY) or {}).get("treatedWound")==ident or until-now<10800:
        return None
    return dict(id=ident,before=until,after=until-TREAT_SECONDS,seconds=TREAT_SECONDS)


async def public(db,char,*,house=None,room=None):
    raw=char.narrative or {}; s=personal(raw)
    out=dict(enabled=enabled(),eligible=eligible(raw),open=False,canUnlock=False,cost=[],
             restored=False,canRestore=False,restoreCost=[],creditCost=[],canCredit=False,
             treatmentCost=[],canTreat=False,**s)
    if not enabled(): return out
    if not out["eligible"]:
        out["reason"]="Сначала заверши историю «Чужая память»."
        return out
    room=room or await load_room(db,char)
    if not room or not await lower_open(db,char):
        out["reason"]="Сначала открой проход в Старую плавильню."
        return out
    out["open"]=bool(room.is_unlocked);out["restored"]=fired(room)
    if s["briefed"]: out["briefText"]=BRANCH_LINES[memory175.saved(raw)["ending"]]+BRIEF
    if s["inspected"]: out["inspectText"]=INSPECT
    if s["marked"]: out["markText"]=MARK
    if s["surveyed"]: out["surveyText"]=SURVEY
    if s["fired"]: out["fireText"]=FIRE
    if s["archived"]: out["archiveText"]=ARCHIVE
    if s["clue"]:
        out["clueText"]=CLUE
        out["decisions"]=[{"id":k,"label":v[0]} for k,v in DECISIONS.items()]
    if s["decision"]: out["decisionText"]=DECISIONS[s["decision"]][0]
    if s["reported"] and s["decision"]:out["reportText"]=DECISIONS[s["decision"]][1]+REPORT_TAIL
    if not s["briefed"]:out["reason"]="Обсуди лечебный след с Бориславом."
    elif not s["inspected"]:out["reason"]="Осмотри нижний проход в плавильне."
    elif not s["marked"]:out["reason"]="Изучи знахарскую печать у прохода."
    elif not room.is_unlocked:
        house=house or await db.get(Hut,char.hut_id)
        if house:
            rows,_=await cost_rows(db,char,house,room)
            out["cost"]=rows
            out["canUnlock"]=not any(r["missing"] for r in rows) and at_room(char,floor174.ROOM,"wp_lower_hatch176",LOWER)
            out["quote"]=quote(rows,raw,house,room)
            n=credit_amount(rows,room)
            if n:
                credit_rows=(await cost_rows(db,char,house,room,credit_cost(n),progress={}))[0]
                out["creditCost"]=credit_rows
                out["creditUnits"]=n
                out["creditQuote"]=quote(credit_payload(credit_rows,n,rows),raw,house,room)
                out["canCredit"]=not any(r["missing"] for r in credit_rows) and floor174.can_use_station(
                    char,await floor174.load_room(db,char),"forge174")
            out["reason"]="Материалов хватает. Подтверди смету у люка." if not any(r["missing"] for r in rows) else (
                "У восстановленного горна можно зачесть недостающие угли; остальные ресурсы собери в вылазке или на охоте." if n
                else "Не хватает материалов для безопасного прохода.")
    elif not s["visited"]:out["reason"]="Спустись в Знахарский чулан."
    elif not s["surveyed"]:out["reason"]="Осмотри лекарский стол."
    elif not s["fired"]:
        house=house or await db.get(Hut,char.hut_id)
        if house:
            rows=[] if fired(room) else (await cost_rows(db,char,house,room,RESTORE_COST,progress={}))[0]
            out["restoreCost"]=rows
            out["restoreQuote"]=quote(rows,raw,house,room)
            out["canRestore"]=not any(r["missing"] for r in rows) and at_room(char,ROOM,"wp_cauldron")
        out["reason"]="Котёл уже восстановлен общиной. Осмотри огонь без повторной оплаты." if fired(room) else "Подтверди первый розжиг котла."
    elif not s["produced"]:out["reason"]="Приготовь лечебный расходник у стола или котла."
    elif not s["archived"]:out["reason"]="Исследуй записи на лекарской полке."
    elif not s["clue"]:out["reason"]="Сверь опись с личной записью журнала."
    elif not s["decision"]:out["reason"]="Выбери, как поступить с записью."
    elif not s["reported"]:out["reason"]="Вернись к Бориславу."
    else:out["reason"]="Знахарский чулан доступен. Дальнейшее расследование пока закрыто."
    if room.is_unlocked and s["fired"] and fired(room):
        out["treatmentEffect"]="Комплексная перевязка сокращает действующую тяжёлую рану на 2 часа. Один раз за ранение; не возвращает искры."
        lesion=wound(raw)
        if lesion:
            house=house or await db.get(Hut,char.hut_id)
            if house:
                rows,_=await cost_rows(db,char,house,room,TREAT_COST,progress={},own_only=True)
                out["treatmentCost"]=rows
                out["treatmentQuote"]=quote([*rows,lesion],raw,house,room)
                out["canTreat"]=not any(r["missing"] for r in rows) and can_use_station(char,room,"healer")
                out["treatmentBefore"]=lesion["before"];out["treatmentAfter"]=lesion["after"]
        else:out["treatmentReason"]="Нет подходящей тяжёлой раны или перевязка уже выполнена; при остатке менее трёх часов достаточно отдыха."
    return out


async def debit_rows(db,char,house,rows,items,note,*,shared=True):
    stock=dict(house.shared_storage or {}); flags=dict(house.world_flags or {})
    floor172.require(not any(r["missing"] for r in rows),"Не хватает материалов.")
    for row in rows:
        code=row["code"]; commons=row["fromShared"]; own=row["fromOwn"]
        if commons:
            floor172.require(shared and stock.get(code,0)>=commons,"Общий запас изменился.")
            stock[code]-=commons
        for item in items:
            if item.template_code!=code or not own: continue
            n=min(own,item.quantity); item.quantity-=n; own-=n
            if item.quantity==0:await db.delete(item)
        floor172.require(not own,"Содержимое сумки изменилось.")
    if shared:
        line=f"{datetime.now(timezone.utc):%d.%m %H:%M} · {char.name} · {note}"
        delta={r["code"]:-r["fromShared"] for r in rows if r["fromShared"]}
        flags["chronicle"]=[line,*flags.get("chronicle",[])[:11]]
        if delta:flags["ledger053"]=[{"line":line,"delta":delta},*flags.get("ledger053",[])[:19]]
        house.shared_storage=stock
        house.world_flags={**flags,"community_rev":flags.get("community_rev",0)+1,"community_note":note}
    return {r["code"]:r["needed"] for r in rows}


def require_quote(expected,rows,char,house,room):
    floor172.require(expected and expected==quote(rows,char.narrative or {},house,room),
                     "Смета изменилась. Проверь материалы и подтверди снова.")


def correct_hut(char,house,room):
    return bool(house and room and house.id==room.hut_id==char.hut_id and room.room_code==ROOM)


async def unlock(db,char,house,room,expected):
    floor172.require(enabled() and entitlement(char.narrative) and await lower_open(db,char),"Сначала осмотри знахарскую печать.")
    floor172.require(correct_hut(char,house,room) and at_room(char,floor174.ROOM,"wp_lower_hatch176",LOWER),
                     "Подойди к запечатанному проходу.")
    if room.is_unlocked:
        if personal(char.narrative)["opened"]:return False
        update_personal(char,opened=True);return True
    rows,items=await cost_rows(db,char,house,room,lock=True)
    require_quote(expected,rows,char,house,room)
    paid=await debit_rows(db,char,house,rows,items,"Открыт Знахарский чулан")
    room.is_unlocked=True
    room.unlock_progress={**(room.unlock_progress or {}),"floor176_paid":paid}
    house.season_chapter=max(house.season_chapter,4)
    update_personal(char,opened=True)
    return True


async def forge_credit(db,char,house,room,expected):
    floor172.require(enabled() and entitlement(char.narrative) and correct_hut(char,house,room)
                     and await lower_open(db,char) and floor174.can_use_station(char,await floor174.load_room(db,char),"forge174"),
                     "Выполни работу у восстановленного горна Старой плавильни.")
    if room.is_unlocked:return False
    rows,_=await cost_rows(db,char,house,room,lock=True)
    n=credit_amount(rows,room)
    if not n:return False
    credit_rows,items=await cost_rows(db,char,house,room,credit_cost(n),lock=True,progress={})
    require_quote(expected,credit_payload(credit_rows,n,rows),char,house,room)
    await debit_rows(db,char,house,credit_rows,items,"У горна зачтены угли для знахарской печати")
    progress=dict(room.unlock_progress or {})
    progress[CREDIT_KEY]=_count(progress.get(CREDIT_KEY,0),2)+n
    room.unlock_progress=progress
    return True


async def restore_cauldron(db,char,house,room,expected):
    s=personal(char.narrative)
    floor172.require(accessible(char,room) and correct_hut(char,house,room) and s["surveyed"]
                     and at_room(char,ROOM,"wp_cauldron") and await lower_open(db,char),
                     "Подойди к котлу после осмотра лекарского стола.")
    if s["fired"]:return False
    if not fired(room):
        rows,items=await cost_rows(db,char,house,room,RESTORE_COST,lock=True,progress={})
        require_quote(expected,rows,char,house,room)
        await debit_rows(db,char,house,rows,items,"Восстановлен знахарский котёл")
        room.stations={**(room.stations or {}),"cauldron176_restored":True}
    update_personal(char,fired=True)
    return True


async def treat(db,char,house,room,expected):
    floor172.require(correct_hut(char,house,room) and can_use_station(char,room,"healer") and await lower_open(db,char),
                     "Подойди к лекарскому столу в чулане.")
    lesion=wound(char.narrative or {})
    floor172.require(lesion,"Нет тяжёлой раны, доступной для комплексной перевязки.")
    rows,items=await cost_rows(db,char,house,room,TREAT_COST,lock=True,progress={},own_only=True)
    require_quote(expected,[*rows,lesion],char,house,room)
    await debit_rows(db,char,house,rows,items,"Комплексная перевязка",shared=False)
    raw=char.narrative or {}
    # Do not change any other recovery timer, spark, regeneration or death state.
    # This one active wound retains at least an hour of recovery.
    result={**raw["sparks153"],"heavy_wound_until":lesion["after"]}
    char.narrative={**raw,"sparks153":result}
    update_personal(char,treatedWound=lesion["id"])
    return True


def story_action(char,action,room=None):
    raw=char.narrative or {}; s=personal(raw)
    floor172.require(enabled() and eligible(raw) and floor172.idle(char),"Заверши «Чужую память» и вернись к очагу.")
    if action=="floor176:brief":
        floor172.require(current_room(char)==char.room_location=="izba","Борислав ждёт в избе.")
        if s["briefed"]:return False
        update_personal(char,briefed=True)
    elif action=="floor176:mark":
        floor172.require(s["briefed"] and s["inspected"] and at_room(char,floor174.ROOM,"wp_lower_hatch176",LOWER),
                         "Осмотри запечатанный проход.")
        if s["marked"]:return False
        update_personal(char,marked=True,opened=bool(room and room.is_unlocked))
    elif action=="floor176:survey":
        floor172.require(accessible(char,room) and s["visited"] and at_room(char,ROOM,"wp_healer"),
                         "Подойди к лекарскому столу.")
        if s["surveyed"]:return False
        update_personal(char,surveyed=True)
    elif action=="floor176:archive":
        floor172.require(s["produced"] and can_use_station(char,room,"shelf"),"Приготовь лекарство и подойди к полке.")
        if s["archived"]:return False
        update_personal(char,archived=True)
    elif action=="floor176:clue":
        floor172.require(s["archived"] and can_use_station(char,room,"ledger"),"Сначала изучи архив и подойди к журналу.")
        if s["clue"]:return False
        update_personal(char,clue=True)
    elif action.startswith("floor176:decision:"):
        option=action.rsplit(":",1)[1]
        floor172.require(s["clue"] and option in DECISIONS and can_use_station(char,room,"ledger"),
                         "Сначала прочитай журнал.")
        floor172.require(not s["decision"] or s["decision"]==option,"Решение уже принято.")
        if s["decision"]:return False
        update_personal(char,decision=option)
    elif action=="floor176:report":
        floor172.require(current_room(char)==char.room_location=="izba" and s["clue"] and s["decision"],
                         "Вернись к Бориславу с результатом расследования.")
        if s["reported"]:return False
        update_personal(char,reported=True)
        char.biography_log=[*(char.biography_log or []),
            {"ts":"floor176:report","text":"Знахарский чулан. "+DECISIONS[s["decision"]][1]+REPORT_TAIL}]
    else:floor172.require(False,"Нельзя выполнить это действие.")
    return True


def campaign_facts(raw):
    s=personal(raw)
    if not eligible(raw) and not (raw or {}).get(KEY): return None
    labels=(
        ("briefed","Лечебный след",BRIEF),("inspected","Запечатанный проход",INSPECT),("marked","Знахарская печать",MARK),
        ("opened","Открытый проход","Общинная смета подтверждена."),("visited","Первый спуск","Чулан осмотрен."),
        ("surveyed","Лекарское место",SURVEY),("fired","Рабочий котёл",FIRE),
        ("produced","Первое лекарство","Приготовлен настоящий лечебный расходник."),
        ("archived","Опись лечения",ARCHIVE),("clue","Личный журнал",CLUE),
        ("decision","Судьба записи",DECISIONS.get(s["decision"],("",""))[0]),
        ("reported","Разговор с Бориславом",DECISIONS.get(s["decision"],("",""))[1]+REPORT_TAIL),
    )
    steps=[dict(id="5e:"+key,title=title,summary=summary,done=True,chapter=5)
           for key,title,summary in labels if s.get(key)]
    clues=[dict(title=title,text=value,kind="fact") for cond,title,value in
           ((s["marked"],"Знахарская печать",MARK),(s["archived"],"Опись лечения",ARCHIVE),(s["clue"],"Личный журнал",CLUE))
           if cond]
    decisions=[dict(title="Судьба записи",text=DECISIONS[s["decision"]][0])] if s["decision"] else []
    return dict(steps=steps,clues=clues,decisions=decisions,characters=[],
                progress=dict(done=len(steps),total=len(labels)),complete=s["reported"],
                recap=(("Запись подтверждает прежнее лечение героя. " if s["clue"] else "Знахарский след ведёт к старому архиву. ")+(REPORT_TAIL if s["reported"] else "")))


def evacuate(char,lower_available=True,*,butchery_available=True):
    raw=char.narrative or {}
    if raw.get("room")!=ROOM and char.room_location!=ROOM:return False
    if lower_available:to,point=floor174.ROOM,LOWER.waypoints["wp_lower_hatch176"]
    elif butchery_available:to,point=floor172.ROOM,BUTCHERY.waypoints["wp_lower_hatch174"]
    else:to,point="cellar_1",CELLAR.waypoints["wp_rune_door"]
    char.narrative={**raw,"room":to,"position":point,"revision":raw.get("revision",0)+1,"arrive_at":0}
    char.room_location=to
    char.pos_x,char.pos_y=point[0]/540,point[1]/960
    return True


async def evacuate_to(db,char):
    low=await lower_open(db,char)
    return evacuate(char,low,butchery_available=await floor174.lower_open(db,char) if not low else True)


async def evacuate_all(db):
    if enabled():return 0
    rows=(await db.scalars(select(Character).where(or_(Character.room_location==ROOM,
          Character.narrative["room"].astext==ROOM)).order_by(Character.id).with_for_update())).all()
    for char in rows:await evacuate_to(db,char)
    if rows:await db.commit()
    return len(rows)
