"""Last Hearth V, extending the native 173 investigation and its 164 vocabulary.

No physical fourth floor and no inventory copy of the unfinished blade. Facts,
doubtful memories and the personal relic record are saved with the chapter.
"""
from __future__ import annotations

import json
import sys
import time
from copy import deepcopy
from functools import lru_cache

from app.core.config import settings

KEY = "memory175"
REGION = "REG_045_STONE_MEZHA"
FOE = "boundary_guard"
PLACE = "Каменная межа"
TITLE = "Чужая память"
ADMISSION = "Сначала закончи эпилог «Дым старого горна»."
ROOMS = {
    "izba": ("Изба · Борислав", "elder"),
    "cellar_1": ("Сырая клеть · верстак", "workbench"),
    "butchery_2": ("Мясницкий погреб · книга", "ledger172"),
    "smeltery_3": ("Старая плавильня · наковальня", "anvil174"),
}
OLD_CHAINS = frozenset({
    "CHN_045_04_FALSE_MEMORIES", "CHN_045_07_MISSING_FAMILY",
    "CHN_045_10_WARDEN_VOWS", "CHN_045_11_ANCIENT_PACT",
})


def enabled():
    from app.domains.world import floor174
    return getattr(settings, "enable_memory175", False) and floor174.enabled()


def eligible(raw):
    from app.domains.world import progression222
    if not progression222.chapter_available(raw, REGION, KEY):
        return False
    from app.domains.world import floor174
    floor=floor174.personal(raw or {})
    return floor174.eligible(raw or {}) and floor["reported"] and floor["clue"] and floor["decision"] in floor174.DECISIONS


def saved(raw):
    value=(raw or {}).get(KEY) or {}
    return value if isinstance(value,dict) else {}


def away(raw):
    return saved(raw).get("away") is True


@lru_cache(maxsize=3)
def _load(path):
    return json.loads((path/"memory_175.json").read_text(encoding="utf-8"))


def catalogue():
    return _load(settings.game_data_dir)


def scenes():
    return {row["id"]:row for row in catalogue()["scenes"]}


def endings():
    return {row["id"]:row for row in catalogue()["endings"]}


@lru_cache(maxsize=3)
def _old_endings(path):
    old=json.loads((path/"stories_047.json").read_text(encoding="utf-8"))
    return {row["id"]:row["chain_id"] for row in old["finals"] if row["chain_id"] in OLD_CHAINS}


def initial(raw):
    from app.domains.world import adventure164, floor174
    flags=[]
    prior=floor174.personal(raw)
    if prior["decision"] in floor174.DECISIONS:
        flags.append("FLAG_175_FLOOR_"+prior["decision"].upper())
    old=(raw.get("fate") or {}).get("complete") or {}
    for key in OLD_CHAINS:
        value=old.get(key)
        if _old_endings(settings.game_data_dir).get(value)==key:
            flags.append("FLAG_175_OLD_"+value.removeprefix("END_045_"))
    side_id="ADV_164_07_DEAD_DOUBLE"
    prior_side=adventure164.progress(raw,side_id).get("lastEnding")
    side=adventure164.catalogue().get(side_id,{})
    if prior_side in {e["id"] for e in side.get("endings",())}:
        flags.append("FLAG_175_OLD_"+prior_side.removeprefix("END_"))
    # Read prior histories; never change their decisions or grant their rewards.
    return dict(v=1,revision=0,step=catalogue()["start_scene"],away=False,flags=sorted(flags),clues=[],
                completedStages=[],decisions=[],notes={},pending={},appliedDelayed=[],
                bag={},wounds=0,journey094=dict(hpLost=0,staminaSpent=0,spent={}),
                sick=False,poison=0,bleed=False,curse=0,**{adventure164.MARK:True})


def state(raw):
    return deepcopy(saved(raw)) if saved(raw) else initial(raw)


def complete(s):
    return (s.get("step")=="complete" and s.get("rewarded") is True
            and s.get("herbalistRight") is True and s.get("ending") in endings())


def active_scene(s):
    return scenes().get(s.get("checkpoint") if s.get("step") in {"paused","battle"} else s.get("step"))


def location(s):
    if s.get("step")=="complete":
        return "izba"
    if s.get("step")=="paused":
        return "izba"
    return (active_scene(s) or {}).get("location","izba")


def entry(raw):
    from app.domains.world import grave173,hunt087,mire063,ridge067,starosta177,shrine178,leshy179,rune193
    if away(raw):
        return {"canOpen":True,"mustResume":True,"location":"field"}
    if not enabled() or not eligible(raw) or raw.get("edge") or any(d.away(raw) for d in (grave173,hunt087,mire063,ridge067,starosta177,shrine178,leshy179,rune193)):
        return None
    s=state(raw)
    if complete(s):
        return None
    loc=location(s)
    return {"canOpen":loc==raw.get("room","izba"),"mustResume":False,"location":loc}


def choices(char,s,items,*,draining=False):
    from app.domains.world import grave173
    rows=grave173.choices(char,s,items,draining=draining,chapter=sys.modules[__name__])
    # Opening the panel from the wrong room is read-only. Navigation back to
    # the actual waypoint is offered through Campaign171 and the native home.
    if not s.get("away") and not complete(s):
        raw=char.narrative or {}
        room=location(s)
        if room!=raw.get("room",char.room_location) or room!=char.room_location:
            return []
    return rows


async def here(db,char,raw,scene,s):
    from app.api.mire_063 import here as native_izba
    from app.domains.world import floor172,floor174
    from app.models.game import CharacterStatus,HutRoom
    from sqlalchemy import select
    loc=scene["location"]
    if loc=="field":
        return s.get("away") and char.status==CharacterStatus.EXPEDITION
    if loc=="izba":
        return not s.get("away") and native_izba(char,raw)
    if s.get("away") or char.status!=CharacterStatus.IDLE or raw.get("arrive_at",0)>time.time() or (
        loc!=char.room_location or raw.get("room",char.room_location)!=loc):
        return False
    if loc=="smeltery_3":
        return await floor174.permitted_here(db,char)
    if loc=="butchery_2":
        return floor172.accessible(char,await floor172.load_room(db,char))
    if loc=="cellar_1":
        return bool(await db.scalar(select(HutRoom.is_unlocked).where(HutRoom.hut_id==char.hut_id,HutRoom.room_code==loc)))
    return False


def scene_context(char,scene):
    # The association changes role-specific sensory framing, never an identity
    # fact, choice condition or a reconstructed personal history.
    if scene.get("id")!="s05":
        return ""
    origin=(char.appearance or {}).get("origin")
    sensations={
        "hunter":"запах влажной коры и сухой шорох листьев",
        "craftsman":"скрежет точильного камня и запах нагретого железа",
        "wanderer":"дым далёкого костра и шорох придорожной травы",
        "herbalist":"горечь корней и запах настоянной полыни",
        "rogue_guardsman":"звон ременных пряжек и тяжесть доспеха",
        "fisherman":"запах речной воды и звук натянутой снасти",
    }
    association=sensations.get(origin)
    if not association:
        return ""
    female=getattr(getattr(char,"gender",None),"value",None)=="FEMALE"
    verb="встречала" if female else "встречал"
    return (" Смутная ассоциация: словно когда-то уже "+verb+" эти знакомые ощущения — "+association+
            ". Но это может быть обычная память о ремесле, а не свидетельство о прошлом.")

def clue_rows(s):
    data=catalogue()["clues"]
    learned=set(s.get("clues",()))
    rows=[]
    for key in s.get("clues",()):
        if key not in data:
            continue
        row=dict(data[key])
        # Do not expose a future clue ID or disclose its text before discovery.
        refutation=row.pop("refuted_by",None)
        if refutation in learned:
            row["refutedBy"]=data[refutation]["title"]
        rows.append({"id":key,**row})
    return rows


def relic(s):
    clues=set(s.get("clues",()))
    if "blade_mark" not in clues:
        return None
    return {"id":"unfinished_blade","title":"Незаконченный клинок",
            "record":"Личная сюжетная реликвия. Сам клинок хранится в плавильне; это не предмет рюкзака.",
            "traceKnown":"blade_trace" in clues,
            "decision":s.get("ending") if complete(s) else next((d["id"] for d in reversed(s.get("decisions",()))
                        if d.get("stage")=="s14"),None),
            "restoration":"unavailable"}


def chapter_goal(raw,s):
    if complete(s):
        return None
    scene=active_scene(s)
    if not scene:
        return None
    step=s.get("step")
    loc=location(s)
    if loc=="field":
        where=PLACE
        target=None
    else:
        where,target=ROOMS[loc]
    action=scene.get("objective") or scene["title"]
    if step=="paused":
        action="Вернуться на Каменную межу и продолжить расследование"
    elif step=="battle":
        action="Пережить встречу с Межевым сторожем"
    go_field=loc=="field" or step=="paused" or any(c.get("action")=="depart" for c in scene.get("choices",()))
    g=dict(id=KEY+"_"+step,where=where,action=action,why="Клеймо клинка и следы прошлого ведут к разгадке памяти.",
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
    s.update(step="complete",ending=ending["id"],rewarded=True,herbalistRight=True,away=False)


def campaign_facts(raw):
    if not eligible(raw) and not saved(raw):
        return None
    s=state(raw)
    data=catalogue()
    stage_by_id=scenes()
    complete_ids=[k for k in s.get("completedStages",()) if k in stage_by_id]
    completed=complete(s)
    rows=[dict(id="5:"+key,title=stage_by_id[key]["title"],
               summary=(s.get("notes") or {}).get(key,"") or stage_by_id[key].get("summary",""),
               done=True,chapter=5) for key in dict.fromkeys(complete_ids)]
    clues=[dict(title=c["title"],text=c["text"],kind=c.get("kind","fact"),
                **({"refutedBy":c["refutedBy"]} if c.get("refutedBy") else {})) for c in clue_rows(s)]
    decisions=[dict(title=r["title"],text=r["text"]) for r in s.get("decisions",()) if isinstance(r,dict)]
    characters=[dict(name=r["name"],text=r["text"]) for r in data.get("characters",())
                if r.get("requires_clue") in s.get("clues",()) or r.get("requires_flag") in s.get("flags",())]
    ending=endings().get(s.get("ending"))
    recap="Незаконченный клинок ведёт к расследованию прошлого. Воспоминания остаются сомнительными, пока их не подтверждают улики."
    if completed and ending:
        recap+=" "+ending["description"]+" Знахарский чулан пока физически закрыт."
    if r:=relic(s):
        clues.append(dict(title=r["title"],text=r["record"],kind="fact"))
    total=len(stage_by_id)
    result=dict(steps=rows,clues=clues,decisions=decisions,characters=characters,
                progress={"done":total if completed else min(total,len(set(complete_ids))),"total":total},
                complete=completed,goal=chapter_goal(raw,s),recap=recap)
    if not enabled() and not completed:
        result["blocked"]="Расследование временно приостановлено; сведения сохранены."
    return result


async def evacuate_all(db):
    from app.domains.world import grave173
    return await grave173.evacuate_all(db,chapter=sys.modules[__name__])
