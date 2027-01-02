"""Private first-family lifecycle. All mutations belong to locked native transactions."""
from __future__ import annotations

import hmac
import hashlib
import time
import math
from copy import deepcopy
from uuid import uuid4

from fastapi import HTTPException

from app.core.config import settings
from app.models.game import Item, ItemCategory, ItemRarity
from . import economy167, mastery, workshop125

CODE = "knotted_cudgel"
PART = "cudgel_binding266"
PART_NAME = "Обойма сработанной дубины"
META = "cudgel266"
TRAIT = "Слышит пустоты"
TRAITS = {
    "voids": (TRAIT,"Улавливает ответ пустот при подходящем обследовании."),
    "true_swing": ("Верный замах","При рабочей дубине урон +1 к нижней и верхней границе."),
    "long_service": ("Долгая служба","Снижает износ при тяжёлой нагрузке в пределах обычного ограничения экипировки."),
}

UPGRADE = {"bog_amber": 1}
REPAIR = {"bog_amber": 1, "dry_branch": 1}
XP = {"ordinary":1,"dangerous":3,"adventure":5,"rescue":7,"boss":10,"critical":5,"unique":15}
LIFETIME_THRESHOLDS = (0,20,60,150,350,700)
# Stable labels are observations, never reveal future checks or bonuses.
KIND_LABELS = {"piles":"Осмотр свай","road":"Бой на тропе","hunt":"Охота","shishiga":"Стычка с Шишигой"}



def enabled():
    return bool(settings.enable_cudgel266)


def naming_enabled():
    return enabled() and settings.enable_cudgel266_new_naming

def exact(item):
    return item is not None and getattr(item,"template_code",None) == CODE and getattr(item,"category",None) == ItemCategory.WEAPON and getattr(item,"quantity",0) == 1


def meta(item):
    raw = deepcopy((item.genetics or {}).get(META) or {
        "schema": 1, "origin": "Сохранившийся экземпляр", "uses": [], "repairs": 0,
    })
    # No retrospective invented date, battles, rescues or experience.
    raw.setdefault("uses", [])
    raw.setdefault("repairs", 0)
    raw.setdefault("breaks", 0)
    raw.setdefault("experienceUnits", 0)
    raw.setdefault("counts", {})
    raw.setdefault("visited", {})
    raw.setdefault("opponents", {})
    raw.setdefault("sources", {})
    raw.setdefault("seen", [])
    raw.setdefault("history", [])
    raw.setdefault("milestones", [])
    raw.setdefault("results", {})
    raw.setdefault("resultKeys", [])
    raw.setdefault("victories", {})
    return raw


def lifetime_rank(units):
    return sum(units >= 4*t for t in LIFETIME_THRESHOLDS)-1


def _chronicle(value, kind, **data):
    entry = {"kind":kind,"at":int(time.time()),**data}
    value["history"] = [*value.get("history",[])[-39:],entry]
    return entry


def equipment_rarity(item):
    from .equipment160 import display
    return display(item)

def observed_owner(value,char,item):
    """A custody observation, not an invented transaction or date of transfer."""
    stamp=hashlib.sha256(f"cudgel-owner:{char.id}".encode()).hexdigest()[:32]
    previous=value.get("observedOwner")
    if stamp!=previous:
        value["observedOwner"]=stamp
        if previous:
            _chronicle(value,"Новый владелец в деле",owner=getattr(char,"name",None))
        else:
            _chronicle(value,"Впервые учтён у владельца",owner=getattr(char,"name",None))

def _bump(counts,key):
    if key:
        counts[key] = int(counts.get(key,0))+1



def _save(item, value):
    item.genetics = {**(item.genetics or {}), META: value}


def family(char):
    raw = deepcopy((char.skills or {}).get(META, {}))
    raw.setdefault("units", 0)  # quarter XP; no floating accumulation
    raw.setdefault("crafts", {})
    raw.setdefault("paidAttempts", 0)
    raw.setdefault("failedAttempts", 0)
    return raw


def _family_save(char, raw):
    char.skills = {**(char.skills or {}), META: raw}


def rank(raw):
    return sum(int(raw["units"]) >= n for n in (4, 12, 24, 40, 64))


def owned(char, item):
    return item.owner_char_id == char.id and item.hut_id == char.hut_id


def equipped(char):
    from app.domains.world import curse202
    if curse202.no_weapon(char):
        return None
    return next((i for i in getattr(char, "_relic252_items", None) or char.__dict__.get("items", []) if exact(i) and owned(char, i) and
                 i.equipped_slot == "MAIN_HAND" and i.durability > 0), None)


def named(item):
    return exact(item) and ((item.genetics or {}).get(META) or {}).get("trait") in {row[0] for row in TRAITS.values()}


def trait_id(item):
    if not named(item):
        return None
    label=((item.genetics or {}).get(META) or {})["trait"]
    return next((k for k,v in TRAITS.items() if v[0]==label),None)


def properties(item):
    if not exact(item) or named(item):
        return []
    value=meta(item)
    if len(value["uses"]) < 3:
        return []
    result=["voids"]
    if sum(value["opponents"].values())>=3:
        result.append("true_swing")
    if value["repairs"] or value["breaks"]:
        result.append("long_service")
    return [{"id":k,"name":TRAITS[k][0],"description":TRAITS[k][1]} for k in result]


def stats_with_trait(item, original):
    """Effects feed existing native stat readers once, no persisted base-stat drift."""
    if not enabled() or not named(item) or getattr(item,"durability",0)<=0:
        return original
    which=trait_id(item)
    if which not in {"true_swing","long_service"}:
        return original
    values=dict(original or {})
    def number(key, default):
        x=values.get(key,default)
        return x if type(x) in (int,float) and math.isfinite(x) else default
    if which=="true_swing":
        for key,default in (("dmg_min",5),("dmg_max",9)):
            old=number(key,default)
            values[key]=max(old,min(40,old+1))
    else:
        old=number("wear_reduction_pct",0)
        values["wear_reduction_pct"]=max(old,min(20,max(0,old)+15))
    return values



def has_voids(char):
    return enabled() and trait_id(equipped(char))=="voids"


def _name(item, value, which="voids"):
    value["trait"] = TRAITS[which][0]
    value["traitId"] = which
    # This is reached only after the authoritative craft/upgrade admission.
    # Persist an event identity in that same transaction for a deduplicable
    # owner-only notice. Old naming history remains history, not a new unlock.
    events = value.get("history", [])
    if events and events[-1].get("kind") == "Именование" and not events[-1].get("eventId"):
        events[-1] = {**events[-1], "eventId": str(uuid4()), "propertyId": which, "noticeOwner": str(item.owner_char_id)}
    _save(item, value)
    item.genetics = {**item.genetics, "custom_name": "Суковатая дубина · "+value["trait"]}



def register_craft(char, item, catalyst=False):
    if not enabled() or not exact(item):
        return
    raw = family(char)
    current = str(rank(raw))
    count = int(raw["crafts"].get(current, 0))
    raw["crafts"][current] = min(3, count + 1)
    raw["units"] = min(64, raw["units"] + ((4, 2, 1)[count] if count < 3 else 0))
    value = {**meta(item),"schema": 2, "origin": "Сделана у верстака", "author": char.name,
             "createdAt":int(time.time()),"uses": [], "repairs": 0}
    _chronicle(value,"Изготовление")
    observed_owner(value,char,item)
    _save(item, value)
    if catalyst:
        # Paid accepted crafts only, keyed by secret and monotonic server sequence.
        secret = settings.fate201_secret.strip()
        if len(secret) < 32:
            raise HTTPException(503, "Мастерская пока недоступна")
        raw["paidAttempts"] += 1
        from app.domains.world import attributes203
        chance = min(25, 4 + min(8, rank(raw) + mastery.level(mastery.experience(char, "carpenter"))) +
                     min(6, max(0, attributes203.excess(char, "intellect"))) + 2 * raw["failedAttempts"])
        stamp = f"cudgel266:{char.id}:{raw['paidAttempts']}".encode()
        roll = int.from_bytes(hmac.digest(secret.encode(), stamp, "sha256")[:8], "big") % 100
        if raw["failedAttempts"] >= 9 or roll < chance:
            value["traitOrigin"]={"type":"catalyst","property":"voids","at":int(time.time())}
            _chronicle(value,"Именование")
            _name(item, value)
            raw["failedAttempts"] = 0
        else:
            raw["failedAttempts"] += 1
    _family_save(char, raw)


def record_use(char, context: str, kind: str, item=None, *, category="ordinary",
               location=None, opponent=None, outcome=None) -> bool:
    """Only accepted, server-resolved significant use. One award per encounter.

    Native call sites choose category from authoritative result; no client
    input. Repeated source categories diminish after three comparable uses.
    """
    if not enabled() or not context or not kind or category not in XP:
        return False
    item = item if item is not None else equipped(char)
    from app.domains.world import curse202
    if not exact(item) or not owned(char,item) or item.equipped_slot != "MAIN_HAND" or item.durability <= 0 or curse202.no_weapon(char):
        return False
    value = meta(item)
    rows = list(value.get("uses", []))
    digest=hashlib.sha256(context.encode()).hexdigest()[:32]
    if digest in value["seen"] or any(r["context"] == context for r in rows):
        return False
    observed_owner(value,char,item)
    value["seen"].append(digest)
    if len(rows) < 3:
        rows.append({"kind":KIND_LABELS.get(kind,kind), "context":context})
        value["uses"] = rows
        if len(rows) == 3:
            raw = family(char)
            raw["units"] = min(64, raw["units"] + 4)
            _family_save(char, raw)
    # Distinct encounter IDs, not turns. Source repetition does not reset
    # merely by leaving and coming back (category + kind + region + opponent).
    source="|".join(str(x or "") for x in (category,kind,location,opponent))
    repeats=int(value["sources"].get(source,0))
    factor=4 if repeats<3 else 2 if repeats<6 else 1
    units=XP[category]*factor
    old_rank=lifetime_rank(value["experienceUnits"])
    value["experienceUnits"]+=units
    value["sources"][source]=repeats+1
    _bump(value["counts"],category)
    _bump(value["visited"],location)
    _bump(value["opponents"],opponent)
    event=_chronicle(value,KIND_LABELS.get(kind,kind),category=category,
                     experience=units/4,location=location,opponent=opponent,outcome=outcome)
    new_rank=lifetime_rank(value["experienceUnits"])
    if new_rank>old_rank:
        value["milestones"].append({"rank":new_rank,"at":event["at"],"kind":event["kind"]})
    _save(item,value)
    return True


def record_result(char, item, context, outcome, *, opponent=None):
    """Terminal outcome only for an already recorded contribution; no new XP."""
    if not enabled() or not exact(item) or not owned(char,item) or outcome not in {"victory","defeat","retreated"}:
        return False
    value=meta(item)
    digest=hashlib.sha256(context.encode()).hexdigest()[:32]
    if digest in value["resultKeys"] or (digest not in value["seen"] and not any(r["context"]==context for r in value["uses"])):
        return False
    value["resultKeys"].append(digest)
    _bump(value["results"],outcome)
    if outcome=="victory":
        _bump(value["victories"],opponent)
    _chronicle(value,"Исход встречи",outcome=outcome,opponent=opponent)
    _save(item,value)
    return True


def record_break(item, before, after, *, source="Износ"):
    if not enabled() or not exact(item) or not (before > 0 and after == 0):
        return False
    value=meta(item)
    if value.get("breakOpen"):
        return False
    value["breakOpen"]=True
    value["breaks"]+=1
    _chronicle(value,"Поломка",source=source)
    _save(item,value)
    return True


def record_repair(item, before, *, source="Починка", donors=()):
    if not enabled() or not exact(item) or item.durability<=before:
        return False
    value=meta(item)
    value["breakOpen"]=False
    value["repairs"]+=1
    _chronicle(value,"Ремонт",source=source,donors=list(donors))
    _save(item,value)
    return True


def last_usable(char, target):
    return (target.category in economy167.GEAR and target.durability > 0 and
            not any(i.id != target.id and i.category == target.category and i.durability > 0
                    and i.quantity > 0 and owned(char, i) for i in char.items))


def guard_salvage(char, target):
    if named(target) or (enabled() and exact(target) and last_usable(char, target)):
        raise HTTPException(409, "Нельзя разобрать именованную или последнюю рабочую вещь")
    if enabled() and exact(target) and len(meta(target)["uses"]) >= 3:
        raise HTTPException(409, "Выбери разбор с получением обоймы")


def part_meta(item):
    return (item.genetics or {}).get(META, {}) if item.template_code == PART and item.category == ItemCategory.QUEST and item.quantity == 1 else {}


def donate_reason(char, item):
    if item.equipped_slot:
        return "Сначала сними вещь"
    if economy167.salvage_policy(item) != "ordinary" or named(item):
        return "Ценную или связанную вещь нельзя использовать как донора"
    if last_usable(char, item):
        return "Сохрани последнюю рабочую вещь"
    if len(meta(item)["uses"]) < 3:
        return "Обойма пока не заслужена"
    return None


def require_home(char, rooms, version):
    from app.domains.world import fate201, hunt087, mire063, ridge067, grave173, memory175, starosta177, shrine178, leshy179, rune193, life153
    workshop125.require_home(char, rooms, version)
    fate201.ensure_not_away(char)
    fate201.require_awake251(char)
    raw = char.narrative or {}
    if raw.get("edge") or life153.spirit(raw) or any(
            d.away(raw) for d in (mire063,ridge067,hunt087,grave173,memory175,starosta177,shrine178,leshy179,rune193)):
        raise HTTPException(409,"Сначала вернись к верстаку")


def projection(char, rooms):
    from .service import inventory_version
    from .art267 import appearance267
    family_data = family(char)
    present = enabled()
    rows = []
    parts = []
    home = True
    try:
        require_home(char, rooms, inventory_version(char))
    except HTTPException:
        home = False
    if present:
        for i in char.items:
            if not owned(char, i):
                continue
            if exact(i):
                g = meta(i)
                reason = donate_reason(char, i)
                rows.append(dict(id=str(i.id), name=(i.genetics or {}).get("custom_name", "Суковатая дубина"),
                                 durability=i.durability, maxDurability=i.max_durability, equipped=bool(i.equipped_slot),
                                 quality=i.quality_score, rarity=equipment_rarity(i),
                                 origin=g["origin"], author=g.get("author"), uses=g["uses"], repairs=g.get("repairs", 0),
                                 events=g.get("events",[]), creator=g.get("author"),
                                 ageHours=max(0,(int(time.time())-g["createdAt"])//3600) if g.get("createdAt") else None,
                                 experience=g["experienceUnits"]/4, lifetimeRank=lifetime_rank(g["experienceUnits"]),
                                 counts=g["counts"], visited=g["visited"], opponents=g["opponents"],
                                 results=g["results"], victories=g["victories"],
                                 breaks=g["breaks"], history=[{k:v for k,v in entry.items() if k not in {"noticeOwner","eventId","propertyId"}} for entry in g["history"] if isinstance(entry,dict)], milestones=g["milestones"],
                                 traitOrigin=g.get("traitOrigin"),
                                 trait=g.get("trait"), propertyOptions=properties(i) if naming_enabled() else [], traitId=trait_id(i),
                                 cudgelAppearance267=appearance267(g), canDonate=home and reason is None,
                                 canUpgrade=home and naming_enabled() and not named(i) and len(g["uses"]) >= 3,
                                 canRepair=home and named(i) and i.durability < i.max_durability,
                                 reason=reason, donorOutput={"id":PART,"name":PART_NAME,"qty":1} if reason is None else None))
            elif g := part_meta(i):
                parts.append(dict(id=str(i.id), donorId=g["donorId"], origin=g["origin"], donorName=g.get("donorName","Суковатая дубина"), uses=g.get("uses",[]), name=PART_NAME))
    return dict(enabled=present,version=inventory_version(char),canOperate=home and present,
                family=dict(xp=family_data["units"]/4,rank=rank(family_data)),
                items=rows,parts=parts,upgradeCost={"parts":1,"amber":1},repairCost={"parts":2,"amber":1,"branch":1})


async def operate(db, char, rooms, body):
    if not enabled():
        raise HTTPException(404, "Мастерская семейства недоступна")
    # Durable receipts are per-character and atomic with consumed inventory.
    receipt = deepcopy((char.narrative or {}).get("cudgel266Receipts", {}))
    key = str(body.requestId)
    selected=getattr(body,"traitId",None)
    sig = [body.action, str(body.itemId), [str(x) for x in body.partIds], body.version, bool(body.confirm), selected]
    if key in receipt:
        saved = receipt[key]
        if saved["signature"] != sig and not (selected is None and saved["signature"]==sig[:-1]):
            raise HTTPException(409, "Этот запрос уже использован")
        return saved["result"]
    if body.action == "upgrade" and not naming_enabled():
        raise HTTPException(409, "Именование новых вещей временно недоступно; прежние можно чинить")
    require_home(char, rooms, body.version)
    target = next((i for i in char.items if i.id == body.itemId and exact(i) and owned(char, i)), None)
    if target is None:
        raise HTTPException(404, "Предмет не найден")
    value = meta(target)
    result = {"action":body.action,"itemId":str(target.id)}
    if body.action != "upgrade" and selected is not None:
        raise HTTPException(409,"Свойство выбирается только при именовании")
    if body.action == "donate":
        if not body.confirm or body.partIds:
            raise HTTPException(409, "Подтверди разбор донора")
        if reason := donate_reason(char, target):
            raise HTTPException(409, reason)
        part = Item(id=uuid4(),owner_char_id=char.id,hut_id=char.hut_id,template_code=PART,
                    category=ItemCategory.QUEST,quantity=1,durability=0,max_durability=0,quality_score=0,
                    rarity=ItemRarity.COMMON,genetics={"custom_name":PART_NAME,"unique":True,META:{
                        "schema":1,"donorId":str(target.id),"origin":value["origin"],
                        "donorName":(target.genetics or {}).get("custom_name","Суковатая дубина"),
                        "uses":value["uses"]}})
        await db.delete(target)
        db.add(part)
        result.update(partId=str(part.id),text="Снята одна заслуженная обойма. Дубина разобрана.")
    else:
        needed = 1 if body.action == "upgrade" else 2
        if len(body.partIds) != needed or len(set(body.partIds)) != needed:
            raise HTTPException(409, "Выбери разные обоймы")
        parts = [i for i in char.items if i.id in body.partIds and owned(char,i) and part_meta(i) and not i.equipped_slot]
        donor_ids = [part_meta(i)["donorId"] for i in parts]
        if len(parts) != needed or len(set(donor_ids)) != needed or str(target.id) in donor_ids:
            raise HTTPException(409, "Нужны обоймы от других предметов")
        if body.action == "upgrade":
            which=selected or "voids"
            if which not in {row["id"] for row in properties(target)}:
                raise HTTPException(409, "Эта вещь пока не готова к выбранному именованию")
            await workshop125.spend(db,char.items,UPGRADE)
            value["events"] = [*value.get("events",[]), {"kind":"Именование","donors":donor_ids}]
            value["traitOrigin"]={"type":"donor","property":which,"at":int(time.time()),"donors":donor_ids}
            _chronicle(value,"Именование",donors=donor_ids)
            _name(target,value,which)
            result.update(text=f"Дубина получила имя «{TRAITS[which][0]}». Её история и прочность сохранены.")
        elif body.action == "repair":
            if not named(target) or target.durability >= target.max_durability:
                raise HTTPException(409, "Именованной вещи сейчас не нужен ремонт")
            await workshop125.spend(db,char.items,REPAIR)
            before=target.durability
            target.durability = target.max_durability
            value["breakOpen"]=False
            value["repairs"] = int(value.get("repairs",0))+1
            _chronicle(value,"Ремонт",source="Две обоймы",donors=donor_ids,before=before,after=target.durability)
            value["events"] = [*value.get("events",[]), {"kind":"Ремонт","donors":donor_ids}]
            _save(target,value)
            result.update(text="Две обоймы закреплены. Прежняя дубина восстановлена.", durability=target.durability)
        for part in parts:
            await db.delete(part)
        result["donorIds"] = donor_ids
    receipt[key] = {"signature":sig,"result":result}
    # Old requests become stale by inventory version; bounded replay window avoids unbounded JSON.
    if len(receipt)>128:
        # JSONB key order isn't insertion order. Remove one deterministically except current request.
        old = next(k for k in sorted(receipt) if k!=key)
        receipt.pop(old)
    char.narrative = {**(char.narrative or {}),"cudgel266Receipts":receipt}
    from app.domains.world import wisdom266
    wisdom266.mark_char(char, {"donate":"salvage","upgrade":"item_history","repair":"repair"}[body.action])
    await db.commit()
    return result
