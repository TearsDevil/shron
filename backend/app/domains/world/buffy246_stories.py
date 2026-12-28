"""The two authored Buffy/Marineris meetings on the native 164 road graph.

Only actual prior encounters permit new admission. The second episode inherits
committed plot clues, not a second inventory or demo counters. The ordinary
journey scheduler owns discovery, pause and reconnect just as for 245.
"""
from __future__ import annotations

import json
from functools import lru_cache

from app.core.config import settings
from app.domains.world import buffy245_stories as b, marineris234w

MEET, SEA = IDS = ("ADV_232_BUFFY_MAR_MEET", "ADV_232_BUFFY_MAR_SEA")
SPECS = {
    MEET: (0, 3, 4, 4, b.WOODS, "Ты же моя маленькая!", "Подойти к конюшне"),
    SEA: (4, 9, 10, 12, b.MIRE, "Отпуск на море", "Свернуть к лесному озеру"),
}
DAY="finishedGameDay246"
XP="unpaidXp246"

@lru_cache(maxsize=1)
def source():
    return json.loads((settings.game_data_dir/"buffy246"/"marineris.json").read_text(encoding="utf-8"))["nodes"]


def is_story(story_id):return story_id in IDS


def art(pic):return f"/assets/buffy246/marineris-{pic}.webp"


def extend(stories):
    data=source()
    for sid,(start,stop,first_end,last_end,region,title,cue) in SPECS.items():
        scenes=[];endings=[]
        for index in range(start,stop+1):
            n=data[index];choices=[]
            for ordinal,c in enumerate(n["choices"]):
                terminal=c["to"]>=first_end
                choices.append(dict(id=b.choice_id(index,ordinal),label=c["label"],result_text=c["result"],
                    requirements=["BUFFY245"],buffy245=c,
                    effects=[dict(type="buffy246_choice",package="marineris",index=index,ordinal=ordinal,delta=c["delta"])],
                    set_flags=[],next_scene=None if terminal else f"N{c['to']}",ending_id=f"E{c['to']}" if terminal else None))
            scenes.append(dict(id=f"N{index}",title=n["title"],text=n["text"],choices=choices,art232=art(n["pic"])))
        for index in range(first_end,last_end+1):
            n=data[index] if sid==SEA else dict(title="Первый шаг",text="Жеребёнок поднялся. Маринерис и Баффи остались у конюшни.",pic=1)
            # End E4 is a real completion receipt, never the lake's still or
            # next chapter prose, both of which remain undiscovered until due.
            endings.append(dict(id=f"E{index}",title=n["title"],description=n["text"],chronicle_text=n["text"],
                outcome_type="escape",art232=art(n["pic"]),effects=[dict(type="buffy246_ending",index=index)],reward={},facts232=[]))
        stories[sid]=dict(id=sid,title=title,region=region,start_scene=f"N{start}",description=data[start]["text"].split("\n")[0],
            art=art(data[start]["pic"]),cue232=cue,buffy246=True,scenes=scenes,endings=endings)
    return stories


def acquainted(raw):
    return b.finished(raw,b.MEET) and bool(b.progress(raw,marineris234w.key("meet")).get("endings"))


def eligible(raw,story,edge=None,*,day=None):
    from app.domains.world import xp203
    sid=story["id"];saved=b.progress(raw,sid)
    if sid not in IDS:return False
    # These are accepted stages, not fresh admissions. Disable only new starts.
    if saved.get("stage"):return True
    if "hurt" in marineris234w.read(raw)["flags"]:return False
    if not (settings.enable_buffy245 and settings.enable_marineris234w and settings.enable_buffy_marineris246):return False
    if saved.get("firstSeenAt") or not acquainted(raw):return False
    if sid==MEET:return True
    prior=b.progress(raw,MEET)
    stamp=prior.get(DAY)
    return prior.get("lastEnding")=="E4" and type(stamp) is int and (xp203.game_day() if day is None else day)>=stamp+3


def on_open(char,raw,story,saved):
    if b.LOCAL in saved:return
    flags={}
    if story["id"]==SEA:
        prior=b.progress(raw,MEET)
        flags={k:v for k,v in prior.get(b.LOCAL,{}).items() if k in {"узел","свои","кобыла","сигнал","птица","бронза"}}
    saved[b.LOCAL]=flags
    saved[XP]=0


def description(story,saved,scene):
    i=int(scene["id"][1:]);s=saved.get(b.LOCAL,{})
    prefix=""
    if i==2 and s.get("кобыла"):prefix="Зорька уже вылизывала детёныша. "
    if i==8 and s.get("доска"):prefix="Доска забилась в твоих руках, точно живая. "
    if i==9 and s.get("ответ"):prefix="Узнаёшь голос из тумана. "
    return prefix+scene["text"]


async def choice_effect(db,char,raw,edge,items,saved,story,effect):
    # The manuscript's XP is earned at each completed meeting only, once;
    # branch XP at intermediate N5 remains pending when pausing the story.
    delta=dict(effect["delta"])
    saved[XP]=int(saved.get(XP,0))+int(delta.pop("опыт",0))
    return await b.choice_effect(db,char,raw,edge,items,saved,story,{**effect,"delta":delta})


async def ending_effect(db,char,raw,edge,saved,story,effect):
    from app.domains.world import xp203, fate201, buffy246_rewards
    notes=[]; index=effect["index"]
    if fate201.enabled():
        await xp203.claim(db,char,f"246:{story['id']}:completion",int(saved.get(XP,0)))
    saved[DAY]=xp203.game_day()
    # Both women were actually met. Preserve preexisting personal gifts,
    # kindness/hurt/trust, and use the native 234W cooldown for fresh encounters.
    state=marineris234w.read(raw)
    state["lastAt"]=int(raw.get("journeys",0));raw[marineris234w.STATE]=state
    if story["id"]==SEA:notes.extend(buffy246_rewards.award_marineris(char,raw,edge,index))
    return notes


@lru_cache(maxsize=1)
def _projection():return extend({})


def result_art(story_id,stage,receipt):
    if story_id not in IDS:return None
    story=_projection()[story_id]
    current=next((x for x in story["scenes"] if x["id"]==stage),None)
    if not current:return None
    choice=next((x for x in current["choices"] if x["label"]==receipt.get("choice")),None)
    if not choice or not receipt.get("endingId") or receipt["endingId"]!=choice["ending_id"]:return None
    end=next((x for x in story["endings"] if x["id"]==receipt["endingId"]),None)
    return end.get("art232") if end else None
