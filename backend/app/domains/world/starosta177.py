"""Last Hearth VI: native investigation of the missing elder of the settlement.

Reuses the existing personal chapter transaction, 164 evidence vocabulary,
navigation, tactical combat and Five Sparks. Prior narratives are read-only.
No new physical room, item grant, key, recipe, currency or DB migration.
"""
from __future__ import annotations

import json
import sys
import time
from copy import deepcopy
from functools import lru_cache

from app.core.config import settings

KEY = "starosta177"
REGION = "REG_045_STONE_MEZHA"
FOE = "boundary_guard"
PLACE = "Каменная межа · старый тракт"
TITLE = "Тот, кто запер двери"
ADMISSION = "Сначала закончи личное расследование Знахарского чулана."
COMPLETION = "Расследование завершено. Древнее Капище пока запечатано."
ROOMS = {
    "izba": ("Изба · Борислав", "elder"),
    "cellar_1": ("Сырая клеть · запечатанный проход", "rune_door172"),
    "butchery_2": ("Мясницкий погреб · книга", "ledger172"),
    "smeltery_3": ("Старая плавильня · наковальня", "anvil174"),
    "herbalist_4": ("Знахарский чулан · журнал", "ledger"),
}
PRIOR_CLUES = {
    "ROSTER": {"roster"}, "LEDGER": {"ledger_trace"},
    "BLADE": {"blade_mark", "blade_trace"}, "CROSSING": {"crossing"},
    "HERBALIST": {"herbalist_record"},
}


def enabled():
    from app.domains.world import floor176
    return getattr(settings, "enable_starosta177", False) and floor176.enabled()


def eligible(raw):
    from app.domains.world import progression222
    if not progression222.chapter_available(raw, REGION, KEY):
        return False
    from app.domains.world import floor176, memory175
    raw = raw or {}
    s = floor176.personal(raw)
    return (memory175.complete(memory175.saved(raw)) and floor176.entitlement(raw)
            and s["reported"] and s["archived"] and s["clue"]
            and s["decision"] in floor176.DECISIONS)


def saved(raw):
    value = (raw or {}).get(KEY) or {}
    return value if isinstance(value, dict) else {}


def away(raw):
    return saved(raw).get("away") is True


@lru_cache(maxsize=3)
def _load(path):
    return json.loads((path/"starosta_177.json").read_text(encoding="utf-8"))


def catalogue():
    return _load(settings.game_data_dir)


def scenes():
    return {row["id"]: row for row in catalogue()["scenes"]}


def endings():
    return {row["id"]: row for row in catalogue()["endings"]}


def initial(raw):
    from app.domains.world import adventure164, floor176, grave173, memory175
    flags = []
    floor = floor176.personal(raw)
    memory = memory175.saved(raw)
    grave = grave173.saved(raw)
    prior = ((floor.get("decision"), floor176.DECISIONS, "FLOOR"),
             (memory.get("ending"), memory175.endings(), "MEMORY"),
             (grave.get("ending"), grave173.endings(), "GRAVE"))
    for value, known, source in prior:
        if isinstance(value, str) and value in known:
            flags.append("FLAG_177_"+source+"_"+value.upper())
    learned = set(memory.get("clues", ()))
    for label, keys in PRIOR_CLUES.items():
        if keys <= learned:
            flags.append("FLAG_177_PRIOR_"+label)
    # The 176 personal record corroborates the healing clue even if an old
    # save predates optional 175 evidence labels. It does not expose a choice.
    if floor["clue"]:
        flags.append("FLAG_177_PRIOR_HERBALIST")
    return dict(v=1, revision=0, step=catalogue()["start_scene"], away=False,
                flags=sorted(set(flags)), clues=[], completedStages=[], decisions=[], notes={},
                pending={}, appliedDelayed=[], bag={}, wounds=0,
                journey094=dict(hpLost=0, staminaSpent=0, spent={}),
                sick=False, poison=0, bleed=False, curse=0, **{adventure164.MARK:True})


def state(raw):
    return deepcopy(saved(raw)) if saved(raw) else initial(raw)


def complete(s):
    return (s.get("step") == "complete" and s.get("rewarded") is True
            and s.get("shrineInquiryRight") is True and s.get("ending") in endings())


def active_scene(s):
    return scenes().get(s.get("checkpoint") if s.get("step") in {"paused", "battle"} else s.get("step"))


def location(s):
    if s.get("step") in {"complete", "paused"}:
        return "izba"
    return (active_scene(s) or {}).get("location", "izba")


def competing_away(raw):
    from app.domains.world import grave173, hunt087, memory175, mire063, ridge067, shrine178, leshy179,rune193
    return bool((raw or {}).get("edge") or any(d.away(raw) for d in (grave173, hunt087, memory175, mire063, ridge067, shrine178, leshy179,rune193)))


def entry(raw):
    raw = raw or {}
    if away(raw):
        return {"canOpen":True, "mustResume":True, "location":"field"}
    if not enabled() or not eligible(raw) or competing_away(raw):
        return None
    s = state(raw)
    if complete(s):
        return None
    loc = location(s)
    return {"canOpen": loc == raw.get("room", "izba"), "mustResume":False, "location":loc}


def choices(char, s, items, *, draining=False):
    from app.domains.world import grave173
    raw = char.narrative or {}
    if competing_away(raw):
        return []
    if not s.get("away") and not complete(s):
        room = location(s)
        if room != raw.get("room", char.room_location) or room != char.room_location:
            return []
    return grave173.choices(char,s,items,draining=draining,chapter=sys.modules[__name__])


async def here(db,char,raw,scene,s):
    from app.api.mire_063 import here as native_izba
    from app.domains.world import floor172, floor174, floor176
    from app.models.game import CharacterStatus,HutRoom
    from sqlalchemy import select
    loc = scene["location"]
    if loc == "field":
        return s.get("away") and char.status == CharacterStatus.EXPEDITION
    if loc == "izba":
        return not s.get("away") and native_izba(char,raw)
    if (s.get("away") or char.status != CharacterStatus.IDLE or raw.get("arrive_at",0) > time.time()
            or loc != char.room_location or raw.get("room",char.room_location) != loc):
        return False
    if loc == "herbalist_4":
        return await floor176.permitted_here(db,char)
    if loc == "smeltery_3":
        return await floor174.permitted_here(db,char)
    if loc == "butchery_2":
        return floor172.accessible(char,await floor172.load_room(db,char))
    if loc == "cellar_1":
        return bool(await db.scalar(select(HutRoom.is_unlocked).where(
            HutRoom.hut_id==char.hut_id,HutRoom.room_code==loc)))
    return False


def scene_context(char,scene):
    # Previous evidence is represented by authored variant flags, not player
    # identity assumptions or invented information from another branch.
    return ""


def clue_rows(s):
    data = catalogue()["clues"]
    learned = set(s.get("clues", ()))
    rows = []
    for key in s.get("clues", ()):
        if key not in data:
            continue
        row = dict(data[key])
        refutation = row.pop("refuted_by", None)
        if refutation in learned:
            row["refutedBy"] = data[refutation]["title"]
        rows.append({"id":key, **row})
    return rows


def relic(s):
    known = set(s.get("flags", ()))
    if "FLAG_177_PRIOR_BLADE" not in known and not any(k in s.get("clues", ()) for k in ("blade_duty",)):
        return None
    record = "Личная сюжетная реликвия. Сам клинок хранится в плавильне; это не предмет рюкзака."
    if "blade_duty" in s.get("clues", ()):
        record += " "+catalogue()["clues"]["blade_duty"]["text"]
    if "hidden_stamp" in s.get("clues", ()):
        record += " "+catalogue()["clues"]["hidden_stamp"]["text"]
    return {"id":"unfinished_blade","title":"Незаконченный клинок","record":record,
            "traceKnown":True, "decision":next((v for v in ("keep","share","question") if "FLAG_177_MEMORY_"+v.upper() in known),None),
            "investigationDecision":s.get("ending") if complete(s) else None,
            "restoration":"unavailable"}


def chapter_goal(raw,s):
    if complete(s):
        return None
    scene = active_scene(s)
    if not scene:
        return None
    step=s.get("step")
    loc=location(s)
    if loc=="field":
        where,target=PLACE,None
    else:
        where,target=ROOMS[loc]
    action=scene.get("objective") or scene["title"]
    if step=="paused":
        action="Вернуться на Каменную межу и продолжить расследование"
    elif step=="battle":
        action="Пережить встречу с Межевым сторожем"
    go_field=loc=="field" or step=="paused" or any(c.get("action")=="depart" for c in scene.get("choices",()))
    g=dict(id=KEY+"_"+step,where=where,action=action,
           why="След старосты ведёт от запертых дверей Схрона к Каменной меже.",
           kind=KEY,mapId=REGION if go_field else "shelter")
    if loc in ROOMS:
        g.update(room=loc,target=target)
    return g


def report_ready(s,ending):
    data=catalogue()
    return (ending is not None and s.get("encounterResolved") is True
            and set(data.get("required_clues",()))<=set(s.get("clues",()))
            and set(scenes())<=set(s.get("completedStages",())) and not s.get("rewarded"))


def finish_fields(s,ending):
    # This right is a narrative record only. Neither a room nor a historical
    # route is unlocked and no key goes to the bag; a future chapter may use it.
    s.update(step="complete",ending=ending["id"],rewarded=True,shrineInquiryRight=True,away=False)


def campaign_facts(raw):
    if not eligible(raw) and not saved(raw):
        return None
    s=state(raw)
    data=catalogue()
    stage_by_id=scenes()
    complete_ids=[k for k in s.get("completedStages",()) if k in stage_by_id]
    completed=complete(s)
    rows=[dict(id="6:"+key,title=stage_by_id[key]["title"],
               summary=(s.get("notes") or {}).get(key,"") or stage_by_id[key].get("summary",""),
               done=True,chapter=6) for key in dict.fromkeys(complete_ids)]
    clues=[dict(title=c["title"],text=c["text"],kind=c.get("kind","fact"),
                **({"refutedBy":c["refutedBy"]} if c.get("refutedBy") else {})) for c in clue_rows(s)]
    decisions=[dict(title=r["title"],text=r["text"]) for r in s.get("decisions",()) if isinstance(r,dict)]
    characters=[dict(name=r["name"],text=r["text"]) for r in data.get("characters",())
                if r.get("requires_clue") in s.get("clues",()) or r.get("requires_flag") in s.get("flags",())]
    ending=endings().get(s.get("ending"))
    recap="След старосты из журнала ведёт к старым затворам и Каменной меже. Предположения пока не доказательства."
    if completed and ending:
        recap+=" "+ending["description"]+" "+COMPLETION
    total=len(stage_by_id)
    result=dict(steps=rows,clues=clues,decisions=decisions,characters=characters,
                progress={"done":total if completed else min(total,len(set(complete_ids))),"total":total},
                complete=completed,goal=chapter_goal(raw,s),recap=recap)
    if known_relic:=relic(s):
        result["relic"]=known_relic
    if not enabled() and not completed:
        result["blocked"]="Расследование временно приостановлено; сведения сохранены."
    return result


async def evacuate_all(db):
    from app.domains.world import grave173
    return await grave173.evacuate_all(db,chapter=sys.modules[__name__])
