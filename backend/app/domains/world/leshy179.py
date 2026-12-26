"""Last Hearth VIII — personal challenge using the canonical Leshy profile.

0.8.29 activates the owner-accepted art and story together; the two
independent operator flags remain an emergency disable/evacuation gate.
"""
from __future__ import annotations
import json
import sys
from copy import deepcopy
from functools import lru_cache
from app.core.config import settings
from app.domains.world import shrine178,starosta177

KEY = "leshy179"
FOE = "leshy_bonebreaker"
TACTICAL_CLUES = frozenset(("tactic_trees","tactic_foot","tactic_pause"))
TROPHY = dict(code="ancient_heartwood",name="Сердцевина древня",category="RESOURCE",quantity=2)
REGION = "REG_045_SHATTERED_IDOL_SHRINE"
PLACE = "Древнее Капище · корневая арка"
TITLE = "Леший-Костолом"
ADMISSION = "Сначала лично заверши расследование «Капище забытых имён»."
COMPLETION = "Доступное испытание завершено. Получено личное право будущего поиска Рунного ключа; ключ и пятый ярус не открыты."
ROOMS = {"izba": ("Изба · Борислав", "elder")}

def enabled():
    return (str(settings.app_env).lower() in {"development","test","testing","production"} and getattr(settings,"enable_leshy179",False)
            and getattr(settings,"enable_leshy179_art_ready",False) and shrine178.enabled())

def eligible(raw):
    from app.domains.world import progression222
    if not progression222.chapter_available(raw, REGION, KEY):
        return False
    return shrine178.complete(shrine178.saved(raw))

def saved(raw):
    value = (raw or {}).get(KEY) or {}
    return value if isinstance(value, dict) else {}

def away(raw):
    return saved(raw).get("away") is True

@lru_cache(maxsize=3)
def _load(path):
    return json.loads((path/"leshy_179.json").read_text(encoding="utf-8"))

def catalogue():
    return _load(settings.game_data_dir)

def scenes():
    return {row["id"]: row for row in catalogue()["scenes"]}

def endings():
    return {row["id"]: row for row in catalogue()["endings"]}

def initial(raw):
    from app.domains.world import adventure164
    prior=shrine178.saved(raw)
    flags=["FLAG_179_PRIOR_"+prior["ending"].upper()] if eligible(raw) else []
    for key in ("CORRECT","PARTIAL","BROKEN","BYPASS"):
        if "FLAG_178_RITUAL_"+key in prior.get("flags",()):
            flags.append("FLAG_179_RITUAL_"+key)
    known=sorted(TACTICAL_CLUES & set(prior.get("clues",())))
    return dict(v=1,revision=0,step=catalogue()["start_scene"],away=False,flags=sorted(set(flags)),
                clues=known,completedStages=[],decisions=[],notes={},pending={},appliedDelayed=[],
                bag={},wounds=0,journey094=dict(hpLost=0,staminaSpent=0,spent={}),
                sick=False,poison=0,bleed=False,curse=0,**{adventure164.MARK:True})

def state(raw):
    return deepcopy(saved(raw)) if saved(raw) else initial(raw)

def complete(s):
    return (s.get("step")=="complete" and s.get("rewarded") is True
            and s.get("guardianVictory") is True and s.get("encounterResolved") is True
            and s.get("runeInquiryRight") is True and s.get("ending") in endings())

def active_scene(s):
    return scenes().get(s.get("checkpoint") if s.get("step") in {"paused","battle"} else s.get("step"))

def location(s):
    if s.get("step") in {"complete","paused"}:
        return "izba"
    return (active_scene(s) or {}).get("location","izba")

def competing_away(raw):
    from app.domains.world import grave173, hunt087, memory175, mire063, ridge067,rune193
    return bool((raw or {}).get("edge") or any(d.away(raw) for d in (grave173,hunt087,memory175,mire063,ridge067,starosta177,shrine178,rune193)))

def entry(raw):
    raw=raw or {}
    if away(raw):
        return {"canOpen":True,"mustResume":True,"location":"field"}
    if not enabled() or not eligible(raw) or competing_away(raw):
        return None
    s=state(raw)
    if complete(s):
        return None
    loc=location(s)
    return {"canOpen":loc==raw.get("room","izba"),"mustResume":False,"location":loc}

def choices(char,s,items,*,draining=False):
    from app.domains.world import grave173
    raw=char.narrative or {}
    if competing_away(raw):
        return []
    if not s.get("away") and not complete(s):
        room=location(s)
        if room!=raw.get("room",char.room_location) or room!=char.room_location:
            return []
    rows=grave173.choices(char,s,items,draining=draining,chapter=sys.modules[__name__])
    if not draining and s.get("away") and (scene:=active_scene(s)):
        authored={c["id"]:c for c in scene["choices"]}
        for row in rows:
            c=authored.get(row["id"])
            if c is None:
                continue
            cost=sum(-e["delta"] for e in c["effects"] if e["type"]=="stamina" and e["delta"]<0)
            if cost and char.stamina<cost:
                row.update(enabled=False,note="Не хватает сил. Вернись к очагу за припасами.")
            elif cost and row.get("enabled"):
                row["note"]=" · ".join(filter(None,(row.get("note"),f"Силы −{cost} (снаряжение может смягчить потерю)")))
    return rows

async def here(db,char,raw,scene,s):
    from app.api.mire_063 import here as native_izba
    from app.models.game import CharacterStatus
    return (s.get("away") and char.status==CharacterStatus.EXPEDITION) if scene["location"]=="field" else (not s.get("away") and native_izba(char,raw))

def scene_context(char,scene):
    return ""

def relic(s):
    return None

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



def chapter_goal(raw,s):
    if complete(s):
        return None
    scene=active_scene(s)
    if not scene:
        return None
    step=s.get("step")
    loc=location(s)
    action=scene.get("objective") or scene["title"]
    if step=="paused":
        action="Подготовиться и вернуться к корневой арке"
    go_field=loc=="field" or step=="paused" or any(c.get("action")=="depart" for c in scene.get("choices",()))
    return dict(id=KEY+"_"+step,where=PLACE if go_field else ROOMS["izba"][0],action=action,
                why="Пройди личное испытание хозяина бурелома; установи след для будущего поиска ключа.",
                kind=KEY,mapId=REGION if go_field else "shelter",
                **({"room":"izba","target":"elder"} if loc=="izba" else {}))

def report_ready(s,ending):
    data=catalogue()
    return (ending is not None and set(data["required_flags"])<=set(s.get("flags",()))
            and set(data["required_clues"])<=set(s.get("clues",()))
            and s.get("guardianVictory") is True and s.get("encounterResolved") is True and not s.get("rewarded"))

def finish_fields(s,ending):
    s.update(step="complete",ending=ending["id"],rewarded=True,runeInquiryRight=True,away=False)

def campaign_facts(raw):
    if not eligible(raw) and not saved(raw):
        return None
    s=state(raw)
    data=catalogue()
    stage_by_id=scenes()
    complete_ids=[k for k in s.get("completedStages",()) if k in stage_by_id]
    completed=complete(s)
    rows=[dict(id="8:"+key,title=stage_by_id[key]["title"],
               summary=(s.get("notes") or {}).get(key,"") or stage_by_id[key].get("summary",""),
               done=True,chapter=8) for key in dict.fromkeys(complete_ids)]
    clues=[dict(title=c["title"],text=c["text"],kind=c.get("kind","fact"),
                **({"refutedBy":c["refutedBy"]} if c.get("refutedBy") else {})) for c in clue_rows(s)]
    decisions=[dict(title=r["title"],text=r["text"]) for r in s.get("decisions",()) if isinstance(r,dict)]
    characters=[dict(name=r["name"],text=r["text"]) for r in data.get("characters",())
                if r.get("requires_clue") in s.get("clues",()) or r.get("requires_flag") in s.get("flags",())]
    ending=endings().get(s.get("ending"))
    recap="После Капища дорогу заслонил древний хозяин бурелома. Он охраняет предел, но не подтвердил судьбу старосты."
    if completed and ending:
        recap+=" "+ending["description"]+" "+COMPLETION
    total=len(stage_by_id)
    result=dict(steps=rows,clues=clues,decisions=decisions,characters=characters,
                progress={"done":total if completed else min(total-1,len(set(complete_ids))),"total":total},
                complete=completed,goal=chapter_goal(raw,s),recap=recap)
    if known_relic:=relic(s):
        result["relic"]=known_relic
    if not enabled() and not completed:
        result["blocked"]="Расследование временно приостановлено; сведения сохранены."
    return result


async def evacuate_all(db):
    from app.domains.world import grave173
    from app.domains.combat import coop_battle157
    await coop_battle157.evacuate_leshy(db)
    return await grave173.evacuate_all(db,chapter=sys.modules[__name__])

def tactical_clues(s):
    """Only authentic evidence earned/carried from chapter VII or these scenes."""
    return sorted(TACTICAL_CLUES & set(s.get("clues",())))

def coop_victory(s):
    """After adapter confirms a personal joint victory, mirror solo transition."""
    from app.api.grave_173 import completed_stage,remember
    if s.get("step")!="challenge" or not s.get("away") or s.get("guardianVictory"):
        return ""
    prose=catalogue()["victory_text"]
    s.update(guardianVictory=True,encounterResolved=True,step="aftermath",battle=None,
             lastNote=prose,outcome={"kind":"victory","enemyId":FOE})
    s.pop("checkpoint",None)
    s.pop("battleNext",None)
    s.pop("battleEarned",None)
    remember(s,"flags","FLAG_179_VICTORY")
    remember(s,"clues","bark_mark")
    completed_stage(s,scenes()["challenge"],prose)
    return prose

async def grant_report_reward(db,char,s):
    """One-time old raid material, but never its key. Called after report_ready
    under the same row locks and revision gate as all native reports.
    """
    from app.domains.combat.service import grant_item_to_character
    await grant_item_to_character(db,char.id,char.hut_id,TROPHY["code"],TROPHY["category"],TROPHY["quantity"],TROPHY["name"])
    return TROPHY["name"]+" ×"+str(TROPHY["quantity"])
