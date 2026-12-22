"""Settlement needs on the existing hut aggregate; no new storage or currency.

Hut row lock serializes lifecycle, contributions and claims. Callers changing
inventory also hold the character lock before item rows. The only persisted
identifiers are public character/event IDs and opaque, non-secret request UUIDs.
"""
from __future__ import annotations

import time
import uuid
from copy import deepcopy
from dataclasses import dataclass

from sqlalchemy import select
from app.core.config import settings
from app.core.game_data import game_data_manager
from app.models.game import Character, CharacterStatus, Hut, HutPhase, ItemCategory
from app.domains.world import life153, chronicle158
from app.domains.hut.stores import depositable
from app.ws.manager import ws_manager

KEY = "_needs170"
NAP_KEY = "needs170_nap"
DURATION = 48 * 3600
CALM = 48 * 3600
BENEFIT = 48 * 3600
LIMIT = 10
REWARD_MIN = 2


@dataclass(frozen=True)
class Definition:
    code: str
    title: str
    description: str
    cause: str
    npc: str
    npc_line: str
    needs: dict[str, int]
    success: str
    partial: str
    failure: str
    benefit: str


DEFINITIONS = {
    row.code: row for row in (
        Definition("barn_fire", "Амбар в дыму",
                   "Ещё вчера здесь сушили припасы. Теперь ветер носит угли по двору. Нужны жерди и перевязь для временной крыши.",
                   "Искра с очага попала на сухую кровлю.", "Борислав",
                   "Даже мыши вынесли запасы раньше нас. Подай жерди.",
                   {"dry_branch":3,"bast":2},
                   "Амбар укрыт, припасы перенесли под сухую крышу.",
                   "Прикрыли часть припасов; остальное убрали в сухой угол.",
                   "Сгоревшее не вернуть. Промокшие мешки отделили; Борислав велел беречь уцелевшее.", "stamina"),
        Definition("wolves", "Волчьи следы у частокола",
                   "Под утро дозорные нашли сорванные жерди. Нужны новые подпорки и крепёж для внешней ограды.",
                   "Стая подошла слишком близко к двору.", "Борислав",
                   "В следующий раз пусть хотя бы принесут своих гвоздей.",
                   {"dry_branch":2,"rusty_nails":1},
                   "Щели закрыты, дозор может выспаться.",
                   "Самый опасный пролом укрепили, оставили дозорного.",
                   "Внешний частокол ещё слаб. Дозор ворчит и подольше держит глаза открытыми.", "stamina"),
        Definition("disease", "Кашель у очага",
                   "Сырость пробралась в спальню. Для кипячения воды и свежих жгутов не хватает дров и чистого лыка.",
                   "После сырой ночи жители начали кашлять.", "Вельта",
                   "Кипяток проще приготовить, чем новые лёгкие.",
                   {"dry_branch":2,"bast":1},
                   "Воду прокипятили, подстилки высушили.",
                   "Хватило на самое срочное; больные отдыхают.",
                   "Вельта продолжает сушить подстилки. У лекарской лежанки ещё пахнет дымом.", "hp"),
        Definition("bridge", "Мост ушёл в ручей",
                   "У ближнего ручья размыло настил. Община готовит подпорки, чтобы носить припасы не по колено в воде.",
                   "Паводок подмыл старые опоры.", "Саввана",
                   "Ручей оказался настойчивее плотника.",
                   {"dry_branch":3,"bast":2},
                   "Настил для хозяйственного двора восстановлен.",
                   "Временные жерди держат, но идти надо осторожно.",
                   "За ведром приходится обходить промоину. Старый настил убрали в сторону.", "stamina"),
        Definition("food", "Пустая полка",
                   "Дневные запасы тают. Для ловли мелкой дичи и приготовления похлёбки нужны материалы для силков и топливо.",
                   "Несколько дней сборщики возвращались с пустыми корзинами.", "Саввана",
                   "Из котла, оказывается, можно вынуть и ничего. Проверено.",
                   {"dry_branch":2,"bast":1},
                   "Силки починили, на общей печи снова готовят похлёбку.",
                   "Дров и верёвок хватило на часть хозяйства.",
                   "Припасов мало, Саввана откладывает общий пир до лучших времён.", "hp"),
        Definition("cold", "Щели перед холодами",
                   "Под дверями тянет ледяным ветром. Жители собирают жерди и лыко для щитов от сквозняка.",
                   "Смена погоды принесла похолодание.", "Борислав",
                   "Мороз не спрашивает, кто у нас старший.",
                   {"dry_branch":3,"bast":2},
                   "Сквозняки перекрыты, в избе заметно теплее.",
                   "Заделали самые холодные углы.",
                   "Борислав ворчит про сквозняки и ищет тёплый угол.", "hp"),
        Definition("travelers", "Путники у порога",
                   "На крыльце сидят промокшие путники. Нужны дрова и лыко для сухих лежанок и перевязки.",
                   "Путников принесло после опасной дороги.", "Вельта",
                   "Пока они дышат, считай, дело ещё не закончилось.",
                   {"bast":2,"dry_branch":2},
                   "Гостей согрели и перевязали. Они оставили добрые пожелания общине.",
                   "Выручили тех, кому было хуже всего.",
                   "Вельта устроила путников у очага, но дополнительных сил на помощь не осталось.", "hp"),
        Definition("workshop", "Мастерская без опоры",
                   "Под тяжёлой работой разболталась вспомогательная стойка. Нужны дерево и крепёж.",
                   "Старые соединения не выдержали сырости и работы.", "Саввана",
                   "Молоток ещё цел. Стол оказался менее упрямым.",
                   {"dry_branch":2,"rusty_nails":1},
                   "Подсобные стойки укреплены, мастерская снова в порядке.",
                   "Сделали временную опору, работа продолжается.",
                   "Вторую стойку отложили до лучших времён. Молоток снова служит подпоркой.", "stamina"),
    )
}

NPC_OUTCOMES = {
 "barn_fire": ("Под крышей снова сухо. Хоть мышей больше не считаем владельцами.", "Половина крыши лучше неба над головой.", "Сегодня хлебом не пахнет. Только старым дымом."),
 "wolves": ("Теперь пусть попробуют. Доски нынче крепче моих нервов.", "Один пролом закрыли. Другой пусть караулит дозор.", "Снаружи скрипит. Нет, это не гости."),
 "disease": ("Вода горячая, люди отогрелись. И не спорят, кому первому.", "Самых слабых выручили, остальным ещё надо беречься.", "Сырость упрямая. Сегодня снова сушим тряпки."),
 "bridge": ("Вёдра опять приходят сухими. Удивительное ремесло.", "Ходим по жердям, а не по воде. Уже неплохо.", "В ручье теперь собственный мост. Наш пока на берегу."),
 "food": ("Котёл снова не пустует. Голодным этим не хвастаться.", "Сегодня похлёбка жидкая. Но всё-таки похлёбка.", "Пир будет позже. Пока варим терпение."),
 "cold": ("Отсюда больше не дует. Остался только мой тяжёлый вздох.", "В одном углу хоть стало теплее.", "Мороз поселился у стены. Денег за постой не платит."),
 "travelers": ("Путники уже могут говорить. Значит, силы возвращаются.", "Всем не хватило, но успели выручить самых слабых.", "Согреваем как можем. Никого не выставлю за порог."),
 "workshop": ("Снова можно работать двумя руками. Одной стойку держать не надо.", "Пока стоит. Молотить по ней не будем.", "Новую стойку отложили. Старую теперь обходим."),
}


def npc_line(event):
    definition=event_definition(event)
    status=event["status"]
    return definition.npc_line if status=="active" else NPC_OUTCOMES[definition.code][("success","partial","failed").index(status)]


def enabled():
    return settings.enable_needs170 and settings.enable_chronicle158


def now():
    return int(time.time())


def saved(hut):
    return deepcopy((hut.world_flags or {}).get(KEY) or {})


def store(hut, state):
    hut.world_flags = {**(hut.world_flags or {}), KEY: state}


def targets(definition: Definition, count: int) -> dict[str, int]:
    """Sublinear scale (10 slots maximum); pin it at event creation."""
    n = max(1, min(LIMIT, int(count)))
    return {code: base + (n-1)*base//3 for code,base in definition.needs.items()}


def outcome(needs, collected):
    if all(collected.get(code,0) >= qty for code,qty in needs.items()):
        return "success"
    return "partial" if 2*sum(collected.values()) >= sum(needs.values()) else "failed"


def required(event, code):
    return max(0, event["needs"].get(code,0) - event["collected"].get(code,0))


def amount(event, code, owned, quantity):
    # Don't silently increase or reduce a confirmed large contribution. Stale
    # last-unit quotes must be confirmed again; never overdraw a stack.
    return quantity if 0 < quantity <= min(owned, required(event,code)) else 0


def is_resident(char):
    return char.onboarding_step >= 5 and not life153.spirit(char.narrative)


def may_contribute(char):
    from app.domains.hut.service import resident_location
    return is_resident(char) and resident_location(char)[1] and char.status == CharacterStatus.IDLE


def event_definition(event):
    return DEFINITIONS[event["code"]]


def indicator(hut):
    event = (hut.world_flags or {}).get(KEY, {}).get("event")
    active = bool(enabled() and event and event["status"] == "active" and event["deadline"] > now())
    return {
        "enabled": enabled(), "active": active, "title": event_definition(event).title if active else None,
        "id": event["id"] if active else None,
        "remaining": {code:required(event,code) for code in event["needs"]} if active else {},
    }


def bonus(event, stamp):
    if event["status"] not in ("success","partial") or event.get("effect_until",0) <= stamp or event.get("finished_at",0)>stamp:
        return None
    kind = event_definition(event).benefit
    gain = (10 if event["status"] == "success" else 5) if kind == "stamina" else (5 if event["status"] == "success" else 2)
    return kind, gain


def effect_text(event, stamp):
    value = bonus(event,stamp)
    if value:
        kind, gain = value
        return {"text":f"Следующая короткая передышка: +{gain} {'сил' if kind == 'stamina' else 'здоровья'} дополнительно, один раз на жителя.",
                "until":event["effect_until"]}
    if event["status"] == "failed" and event.get("effect_until",0) > stamp:
        return {"text": "Жители ещё вспоминают незавершённое дело. Дополнительной передышки нет.",
                "until":event["effect_until"]}
    return None


def apply_nap(hut, char, raw, stamp, action):
    """Call only after a successful native nap in the existing command tx."""
    if not enabled() or action != "bed_nap" or not is_resident(char):
        return 0
    event=(hut.world_flags or {}).get(KEY,{}).get("event")
    if not event or raw.get(NAP_KEY) == event["id"]:
        return 0
    value=bonus(event,stamp)
    if not value:
        return 0
    attr,gain=value
    actual=min(gain, getattr(char, "max_"+attr)-getattr(char,attr))
    if actual > 0:
        setattr(char,attr,getattr(char,attr)+actual)
        raw[NAP_KEY]=event["id"]
    return actual


async def actors(db, hut, ids):
    if not ids:
        return []
    members = (await db.scalars(select(Character).where(Character.hut_id==hut.id,
                    Character.id.in_([uuid.UUID(str(i)) for i in ids[:LIMIT]])))).all()
    by_id={str(c.id):c for c in members}
    return [by_id[i] for i in ids[:LIMIT] if i in by_id]


async def history(db, hut, event, stage):
    definition=event_definition(event)
    if stage=="start":
        ids=event["started_by"]
        prose=f"Общая беда: {definition.title}. {definition.cause} {definition.npc}: «{definition.npc_line}»"
    else:
        contributors=event["contributors"]
        ids=list(contributors) or event["started_by"]
        if stage=="half":
            prose=f"{definition.title}. Собрали не меньше половины нужного. Работу продолжают."
        else:
            ending={"success":definition.success,"partial":definition.partial,"failed":definition.failure}[event["status"]]
            prose=f"{definition.title}. {ending} Участников: {len(contributors)}."
            effect=effect_text(event,now())
            if effect:
                prose+=" "+effect["text"]
    members=await actors(db,hut,ids)
    if members:
        await chronicle158.record_settlement(db,members,f"needs170:{event['id']}:{stage}",prose)


async def finish(db,hut,state,event,stamp):
    if event["status"] != "active":
        return False
    settled=min(stamp,event["deadline"])
    event.update(status=outcome(event["needs"],event["collected"]), finished_at=settled, effect_until=settled+BENEFIT)
    state["next_at"]=settled+CALM
    # Keep only unclaimed memorial entitlements, not an ever-growing event
    # journal. This avoids any cross-character write/lock during settlement.
    pending=state.setdefault("pending",{})
    for participant,entry in event["contributors"].items():
        if entry["quantity"]>=REWARD_MIN:
            pending.setdefault(participant,{})[event["id"]]={"title":event_definition(event).title,"finished_at":settled}
    await history(db,hut,event,"finish")
    store(hut,state)
    return True


async def advance(db,hut,stamp,*, initiator=None, allow_start=True):
    """Under hut lock. Expiry is authoritative even if no sockets are online.
    Start only with real visible eligible online members (or actual GET caller).
    Never create missed events for days when nobody played.
    """
    if not enabled():
        return False
    state=saved(hut)
    event=state.get("event")
    if event and event["status"] == "active":
        if event["deadline"] <= stamp:
            return await finish(db,hut,state,event,stamp)
        return False
    if not allow_start or stamp < state.get("next_at",0):
        return False
    from app.domains.hut.service import compute_msk_cycle
    from datetime import datetime,timezone
    phase,day,_=compute_msk_cycle(datetime.fromtimestamp(stamp,timezone.utc))
    # Start during daytime. One per day pair at most; no catch-up spamming.
    if phase != HutPhase.DAY or state.get("last_day") == day:
        return False
    ids=await ws_manager.get_online_char_ids(hut.id)
    ids=[i for i in ids if not ws_manager.away(hut.id,i)]
    if initiator and str(initiator.id) not in ids:
        ids=[str(initiator.id),*ids]
    members=[c for c in await actors(db,hut,ids) if is_resident(c)]
    if not members:
        return False
    order=list(DEFINITIONS)
    index=int(state.get("cursor",0))%len(order)
    defn=DEFINITIONS[order[index]]
    event=dict(id=str(uuid.uuid4()), code=defn.code, status="active", day=day,
               deadline=stamp+DURATION, active_count=len(members),
               started_by=[str(c.id) for c in members], needs=targets(defn,len(members)),
               collected={}, contributors={}, requests={}, claimed=[], half=False)
    state.update(event=event,cursor=(index+1)%len(order),last_day=day)
    await history(db,hut,event,"start")
    store(hut,state)
    return True


def usable(item):
    # Explicit event whitelist (all early materials), plus ordinary stack
    # validation; no customized, rare, equipped or story/unique items.
    from app.models.game import ItemRarity
    return item.rarity in (ItemRarity.COMMON,ItemRarity.TRASH) and depositable(item)


def public(hut,char,items,stamp):
    if not enabled():
        return {"enabled":False,"event":None,"nextAt":None,"serverTime":stamp,
                "canContribute":False,"reason":"Потребности общины временно отключены."}
    state=saved(hut)
    event=state.get("event")
    can=may_contribute(char)
    reason="" if can else "Вернись в общую избу после обучения и заверши текущее дело."
    result=dict(enabled=True,event=None,nextAt=state.get("next_at"),serverTime=stamp,canContribute=can,reason=reason,
                pendingRewards=[{"eventId":ident,"title":row["title"],"text":"Забрать памятную запись"}
                  for ident,row in state.get("pending",{}).get(str(char.id),{}).items()
                  if not event or ident!=event["id"]])
    if not event:
        return result
    defn=event_definition(event)
    owned={}
    for item in items:
        if item.hut_id == hut.id and item.owner_char_id == char.id and usable(item):
            owned[item.template_code]=owned.get(item.template_code,0)+item.quantity
    mine=event["contributors"].get(str(char.id),{})
    qty=mine.get("quantity",0)
    eligible=event["status"]!="active" and qty >= REWARD_MIN
    claimed=str(char.id) in event["claimed"]
    effect=effect_text(event,stamp)
    if effect and (char.narrative or {}).get(NAP_KEY)==event["id"]:
        effect={**effect,"text":"Дополнительная передышка уже использована.","used":True}
    result["event"]={
        "id":event["id"], "code":event["code"], "title":defn.title,"description":defn.description,
        "cause":defn.cause,"npc":defn.npc,"npcLine":npc_line(event),
        "status":event["status"],"deadline":event["deadline"],"activeCount":event["active_count"],
        "needs":[{"code":code,"name":game_data_manager.current.get_material(code).name,
                  "target":target,"collected":event["collected"].get(code,0),
                  "owned":owned.get(code,0),"mine":mine.get("materials",{}).get(code,0)} for code,target in event["needs"].items()],
        "participants":[{"id":key,"name":row["name"],"quantity":row["quantity"]}
                        for key,row in event["contributors"].items()],
        "myContribution":qty, "successText":defn.success,"partialText":defn.partial,
        "failureText":defn.failure,
        "reward":{"eligible":eligible,"claimed":claimed,
                  "text":"Памятная запись в личной летописи за вклад от 2 единиц."},
        "effect":effect,
    }
    return result


async def broadcast(hut_id):
    await ws_manager.broadcast_hut(hut_id,"needs170:update",{})
