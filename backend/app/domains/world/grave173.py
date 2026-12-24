"""Last Hearth IV: native personal inquiry on the existing graveyard route.

The content uses adventure164's normalized requirement/effect/reward vocabulary.
Combat is the existing ridge_067 tactical engine and Five Sparks transaction,
not a new combat system. No new DB/model, shared unlock, or wall-clock wait.
"""
from __future__ import annotations

import json
from copy import deepcopy
from functools import lru_cache

from app.core.config import settings

KEY = "grave173"
REGION = "REG_045_ABANDONED_GRAVEYARD"
FOE = "boundary_guard"
TOTAL = 12


def enabled():
    return getattr(settings,"enable_grave173",False)


def eligible(raw):
    from app.domains.world import floor172, ridge067
    ridge=(raw or {}).get(ridge067.KEY) or {}
    floor=floor172.personal(raw or {})
    return (isinstance(ridge,dict) and ridge.get("step")=="complete" and ridge.get("rewardGranted") is True
            and ridge.get("bossDefeated") is True and ridge.get("choice") in ridge067.DECISIONS
            and ridge.get("away",False) is False and floor172.eligible(raw or {})
            and floor["ledger"] and floor["reported"] and floor["decision"] in floor172.DECISIONS)


def saved(raw):
    s=(raw or {}).get(KEY) or {}
    return s if isinstance(s,dict) else {}


def away(raw):
    return saved(raw).get("away") is True


def any_away(raw):
    """One guard for competing native investigation sessions."""
    from app.domains.world import memory175,starosta177,shrine178,leshy179,rune193
    return away(raw) or memory175.away(raw) or starosta177.away(raw) or shrine178.away(raw) or leshy179.away(raw) or rune193.away(raw)


def entry(raw):
    from app.domains.world import hunt087, mire063, ridge067, memory175, starosta177, shrine178, leshy179,rune193
    if away(raw):
        return {"canOpen":True,"mustResume":True}
    if not enabled() or not eligible(raw) or raw.get("edge") or any(d.away(raw) for d in (hunt087,mire063,ridge067,memory175,starosta177,shrine178,leshy179,rune193)):
        return None
    return {"canOpen":True,"mustResume":False}


@lru_cache(maxsize=3)
def _load(path):
    data=json.loads((path/"graveyard_173.json").read_text(encoding="utf-8"))
    return data


def catalogue():
    return _load(settings.game_data_dir)


def scenes():
    return {row["id"]:row for row in catalogue()["scenes"]}


def endings():
    return {row["id"]:row for row in catalogue()["endings"]}


def initial(raw):
    from app.domains.world import adventure164, floor172, mire063, ridge067
    # Native previous decisions only: these are immutable historical facts,
    # never chosen from the client or changed by the new graph.
    flags=[]
    for key, prefix in ((mire063.KEY,"MIRE"),(ridge067.KEY,"RIDGE"),(floor172.KEY,"FLOOR")):
        prior=raw.get(key) or {}
        value=prior.get("decision") if key!=ridge067.KEY else prior.get("choice")
        if isinstance(value,str):
            flags.append("FLAG_173_"+prefix+"_"+value.upper())
    endings_prior = {
        "END_045_07_FAMILY_SAVED_DEBT_TAKEN":"DEMYAN_SAVED",
        "END_045_07_SURVIVORS_FREED_RIFT_STIRS":"DEMYAN_FREED",
        "END_045_07_WARDEN_OATH_FULFILLED":"DEMYAN_SEALED",
        "END_045_07_BROKEN_PROMISE_CURSE":"DEMYAN_BROKEN",
        "END_045_10_VOW_RENEWED":"KEEPERS_RENEWED",
        "END_045_10_STONE_ARCHIVE":"KEEPERS_ARCHIVE",
        "END_045_10_FADING_CHARTER":"KEEPERS_FADED",
    }
    prior_complete=(raw.get("fate") or {}).get("complete") or {}
    for key in ("CHN_045_07_MISSING_FAMILY","CHN_045_10_WARDEN_VOWS"):
        if prior:=endings_prior.get(prior_complete.get(key)):
            flags.append("FLAG_173_"+prior)
    return dict(v=1,revision=0,step=catalogue()["start_scene"],away=False,flags=flags,clues=[],
                completedStages=[],decisions=[],notes={},pending={},appliedDelayed=[],
                bag={},wounds=0,journey094=dict(hpLost=0,staminaSpent=0,spent={}),
                sick=False,poison=0,bleed=False,curse=0,**{adventure164.MARK:True})


def state(raw):
    return deepcopy(saved(raw)) if saved(raw) else initial(raw)


def complete(s):
    return (s.get("step")=="complete" and s.get("rewarded") is True
            and s.get("smelteryRight") is True and bool(s.get("ending")))


def active_scene(s):
    return scenes().get(s.get("checkpoint") if s.get("step") in {"paused","battle"} else s.get("step"))


def choice_row(char,s,choice,*,boss=False):
    from app.domains.world import adventure164
    reason=adventure164.requirement(char,s,s,choice)
    out={"id":choice["id"],"label":choice["label"],"enabled":not reason}
    if reason:
        out["note"]=reason
    elif choice.get("hint"):
        out["note"]=choice["hint"]
    if choice.get("action")=="fight":
        from app.domains.world import life153
        out["label"]=life153.risk_label(out["label"],"boss" if boss else "elite")
        out["warning"]="Опасная схватка. Проверь оружие, щит и припасы; при поражении можно потерять искру."
    if choice.get("warning"):
        out["warning"]=choice["warning"]
    elif any(effect.get("type")=="injury" for effect in choice.get("effects",())):
        out["warning"]="Возможны ранения. Есть безопасные способы исследования."
    return out


def choices(char,s,items,*,draining=False,chapter=None):
    # Used by both native Last Hearth investigations; vocabulary remains 164.
    complete_fn=chapter.complete if chapter else complete
    scene_fn=chapter.active_scene if chapter else active_scene
    from app.domains.world import adventure164, legacy155, life153, survival
    from app.domains.combat import ridge_067 as fight
    if complete_fn(s):
        return []
    if draining:
        if s.get("step")=="battle":
            return [{"id":"retreat","label":"Отступить к очагу","enabled":True}]
        return [{"id":"home","label":"Вернуться в избу","enabled":True}] if s.get("away") else []
    if s.get("step")=="battle":
        return fight.view(s["battle"])["actions"]
    if s.get("step")=="paused":
        why="Сначала восстановись у очага." if survival.recovery(char.narrative or {}) else None
        if life153.spirit(char.narrative):
            why="Сначала вернись к жизни у очага."
        return [{"id":"resume","label":"Продолжить расследование","enabled":not why,**({"note":why} if why else {})}]
    scene=scene_fn(s)
    if not scene:
        return []
    adventure164.refresh(items,s)
    result=[]
    for choice in scene["choices"]:
        if set(choice.get("exclude_flags",())) & set(s.get("flags",())):
            continue
        row=choice_row(char,s,choice,boss=bool(chapter and chapter.KEY=="leshy179"))
        # A failed hidden condition must not disclose a secret choice.
        if (choice.get("hidden") or choice.get("action")=="report") and not row["enabled"]:
            continue
        if life153.spirit(char.narrative):
            row.update(enabled=False,note="Сначала вернись к жизни у очага.")
        elif choice.get("action") in {"depart","fight"} and (char.hp<=1 or char.stamina<=0):
            row.update(enabled=False,note="Сначала проверь здоровье и силы.")
        # Actual departure computes passive rest as in previous native routes;
        # recovery/spirits never leave, regardless of UI state.
        if choice.get("action")=="depart" and survival.recovery(char.narrative or {}):
            row.update(enabled=False,note="Сначала восстановись у очага.")
        result.append(row)
    if s.get("away") and legacy155.enabled() and (s.get(legacy155.KEY) or {}).get("status") in legacy155.PENDING:
        result.extend([{"id":legacy155.SEARCH,"label":"Обыскать останки","enabled":True},
                       {"id":legacy155.PASS,"label":"Пройти мимо","enabled":True}])
    if s.get("away") and not any(c["id"]=="home" for c in result):
        result.append({"id":"home","label":"Вернуться в избу и продолжить позднее","enabled":True})
    return result


def chapter_goal(raw,s):
    if complete(s):
        return None
    scene=active_scene(s)
    if not scene:
        return None
    step=s.get("step")
    where="Изба · Борислав" if scene.get("location")=="home" and not s.get("away") else "Заброшенный погост"
    action=scene.get("objective") or scene["title"]
    if step=="paused":
        action="Вернуться на Погост к месту расследования"
        where="Карта · Заброшенный погост"
    elif step=="battle":
        action="Разорвать стойку Межевого сторожа"
    kind="grave173"
    map_id="shelter" if scene.get("location")=="home" and step not in {"paused"} and scene["id"] in {"s01","s12"} else REGION
    return dict(id="grave173_"+step,where=where,action=action,
                why="След старой записи ведёт к тайне снабжения запечатанного Схрона.",
                kind=kind,mapId=map_id)


def campaign_facts(raw):
    if not eligible(raw) and not saved(raw):
        return None
    s=state(raw)
    data=catalogue()
    stage_by_id=scenes()
    complete_ids=[k for k in s.get("completedStages",()) if k in stage_by_id]
    completed=complete(s)
    rows=[dict(id="4:"+key,title=stage_by_id[key]["title"],
               summary=(s.get("notes") or {}).get(key,"") or stage_by_id[key].get("summary",""),
               done=True,chapter=4) for key in dict.fromkeys(complete_ids)]
    clue_rows=[dict(title=data["clues"][key]["title"],text=data["clues"][key]["text"])
               for key in s.get("clues",()) if key in data["clues"]]
    decisions=[dict(title=row["title"],text=row["text"]) for row in s.get("decisions",()) if isinstance(row,dict)]
    characters=[]
    for row in data.get("characters",()):
        if row.get("requires_clue") in s.get("clues",()) or row.get("requires_flag") in s.get("flags",()):
            characters.append(dict(name=row["name"],text=row["text"]))
    if s.get("step")=="battle" or s.get("guardianVictory"):
        characters.append(dict(name="Межевой сторож",text="Страж, закрывавший путь у старого подземного хода."))
    ending=endings().get(s.get("ending"))
    recap=("Сопоставление записей из погреба и сведений с Кряжа требует проверить старое захоронение."
           if not clue_rows else "Расследование Погоста связывает записи снабжения и прежних Хранителей Межи.")
    if completed and ending:
        recap += " "+ending["description"]+" Доступная история завершена; обнаружен запечатанный проход, а не работающий третий этаж."
    result=dict(steps=rows,clues=clue_rows,decisions=decisions,characters=characters,
                progress={"done":TOTAL if completed else min(TOTAL,len(set(complete_ids))),"total":TOTAL},
                complete=completed,goal=chapter_goal(raw,s),recap=recap)
    if not enabled() and not completed:
        result["blocked"]="Расследование временно приостановлено; сведения сохранены."
    return result


async def evacuate_all(db, *, chapter=None):
    """Flag-off safety before older code starts: drain only native chapter visits.

    Preserve earned decisions, current checkpoint and actual earned bag (deliver
    once). No additional attack, death roll, reward, floor or trust mutation.
    """
    is_enabled=chapter.enabled if chapter else enabled
    key=chapter.KEY if chapter else KEY
    is_away=chapter.away if chapter else away
    state_fn=chapter.state if chapter else state
    if is_enabled():
        return 0
    import time
    from sqlalchemy import select
    from app.models.game import Character,CharacterStatus,Hut
    from app.domains.combat.service import grant_item_to_character
    rows=(await db.execute(select(Character.id,Character.hut_id).where(
        Character.narrative[key]["away"].astext=="true").order_by(Character.hut_id,Character.id))).all()
    count=0
    for char_id,hut_id in rows:
        # Keep standard hut -> character order. Commit separately so never hold
        # locks across settlements. A concurrently completed trip is untouched.
        house=await db.get(Hut,hut_id,with_for_update=True)
        char=await db.get(Character,char_id,with_for_update=True,populate_existing=True)
        if not house or not char or char.hut_id!=hut_id or not is_away(char.narrative):
            await db.rollback()
            continue
        raw=deepcopy(char.narrative or {})
        s=state_fn(raw)
        checkpoint=s.get("checkpoint") if s.get("step")=="battle" else s.get("step")
        for code,row in s.get("bag",{}).items():
            if row.get("qty",0)>0:
                await grant_item_to_character(db,char.id,hut_id,code,row["category"],row["qty"],row["name"])
        s.update(away=False,step="paused",checkpoint=checkpoint,battle=None,bag={},revision=s["revision"]+1)
        s.pop("battleNext",None)
        s.pop("battleEarned",None)
        s["lastNote"]="Ты вернулся к очагу. Расследование временно приостановлено; сведения сохранены."
        raw.update({key:s,"revision":raw.get("revision",0)+1,"room":"izba",
                    "rest":int(time.time()),"rest_s":0,"rest_h":0})
        if s.get("poison"):
            raw["poison"]=max(raw.get("poison",0),s["poison"])
        char.narrative=raw
        char.room_location="izba"
        char.status=CharacterStatus.IDLE
        point=raw.get("position",[185,765]);char.pos_x,char.pos_y=point[0]/540,point[1]/960
        await db.commit()
        count+=1
    return count
