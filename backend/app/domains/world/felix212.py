"""Felix's personal history, shared by authored tales and native roadside asides.

No second inventory, API or commit. Callers hold the native character lock and
persist the same narrative/decision transaction. Public views expose only the
current scene and its presently available choices.
"""
from __future__ import annotations

import hashlib
import json
from copy import deepcopy
from functools import lru_cache

from app.core.config import settings

KEY = "felix212"
PREFIX = "felix212_"
STORY = "felix212"
STORY_LABEL = "Встречи с Феликсом"
NORMAL_CHANCE = 35
GHOST_CHANCE = 3
COOLDOWN_JOURNEYS = 2
ALIASES = {
    "trusted":"trusted", "trust":"trusted",
    "grudge":"grudge", "debt":"debt", "debt_paid":"debt_paid",
    "saved":"saved", "rescued":"saved", "betrayed":"betrayed",
    "crime":"crime", "dead":"dead",
}
NUMBERS = ("trust","grudges","debts","rescues","betrayals","crimes")


def read(raw):
    saved = (raw or {}).get(KEY) or {}
    if not isinstance(saved,dict):
        saved={}
    def number(key,minimum=0,maximum=1000000):
        val=saved.get(key,0)
        return min(maximum,max(minimum,val)) if type(val) is int else 0
    def strings(key):
        value=saved.get(key,[])
        return list(dict.fromkeys(x for x in value if isinstance(x,str) and 0<len(x)<=240)) if isinstance(value,list) else []
    last=saved.get("lastAt",-1)
    return {
        "trust":number("trust",-100,100),
        **{k:number(k) for k in NUMBERS[1:]},
        "dead":saved.get("dead") is True,
        "seen":strings("seen"),
        "appliedFlags":strings("appliedFlags"),
        "lastAt":last if type(last) is int and last>=0 else -1,
        "ghostSeen":saved.get("ghostSeen") is True,
    }


def _flag(value):
    if not isinstance(value,str) or not 1<=len(value)<=240:return None
    head,_,suffix=value.lower().partition(":")
    if head.startswith("felix212_"):head=head.removeprefix("felix212_")
    elif head.startswith("felix_"):head=head.removeprefix("felix_")
    else:return None
    name=ALIASES.get(head)
    return (name,name+(":"+suffix if suffix else "")) if name else None


def apply_raw(raw,new_flags):
    """Only accepted semantic outcome flags; repeat aliases normalize to one key."""
    state=read(raw)
    prior=set(state["appliedFlags"])
    # Stable input order, death last, so a fatal betrayal registers its betrayal
    # once without allowing later unrelated living events to revive Felix.
    incoming=[x for f in new_flags if (x:=_flag(f))]
    incoming.sort(key=lambda pair:(pair[0]=="dead",pair[1]))
    changed=False
    for name,key in incoming:
        if key in prior or state["dead"]:
            continue
        prior.add(key);state["appliedFlags"].append(key);changed=True
        if name=="trusted":state["trust"]+=2
        elif name=="grudge":state["grudges"]+=1;state["trust"]-=2
        elif name=="debt":state["debts"]+=1
        elif name=="debt_paid":state["debts"]=max(0,state["debts"]-1)
        elif name=="saved":state["rescues"]+=1;state["trust"]+=3
        elif name=="betrayed":state["betrayals"]+=1;state["grudges"]+=1;state["trust"]-=5
        elif name=="crime":state["crimes"]+=1;state["trust"]-=2
        elif name=="dead":state["dead"]=True
        state["trust"]=max(-100,min(100,state["trust"]))
    if changed:
        raw[KEY]=state
    return state


def apply_flags(char,new_flags):
    raw=deepcopy(char.narrative or {})
    state=apply_raw(raw,new_flags)
    if raw != (char.narrative or {}):
        char.narrative=raw
    return state


@lru_cache(maxsize=3)
def _load(path):
    data=json.loads((path/"felix_212.json").read_text(encoding="utf-8"))
    rows=data["encounters"]
    if data["schema"]!=1 or len(rows)!=30 or len({s["id"] for s in rows})!=30:
        raise ValueError("Invalid Felix catalogue")
    return {scene["id"]:scene for scene in rows}


def catalogue():
    return _load(settings.game_data_dir)


def enabled():
    return bool(settings.enable_fate212 and settings.enable_fate201)


def _ready(edge):
    if not (edge.get("asides129") and edge.get("solved",0)>0):
        return False
    return not any(edge.get(k) for k in (
        "foe","encounter","scene047","scene122","stop","sideScene123",
        "roadWeatherScene130","roadSecretScene131","mireScene146","adventure164"
    )) and (edge.get("_remains155") or {}).get("status") not in {"offered","full"}


def encounter_roll(char,raw,region):
    # Stable across reloads: only completing a real journey changes a trial.
    # An ignored offer cannot be rerolled by opening/closing screens.
    key=f"felix212:{char.id}:{raw.get('journeys',0)}:{region}"
    return int.from_bytes(hashlib.sha256(key.encode()).digest()[:4],"big")


def offer(char,raw,edge,region):
    if (not enabled() or char is None or getattr(char,"id",None) is None
            or getattr(char,"hp",0)<=0 or not _ready(edge)
            or edge.get("roadAsideScene129") or edge.get("asideUsed129")):
        return None
    state=read(raw)
    turn=raw.get("journeys",0)
    if state["lastAt"]>=0 and turn-state["lastAt"]<COOLDOWN_JOURNEYS:
        return None
    alive=not state["dead"]
    candidates=[s for s in catalogue().values() if s["region"]==region
                and s["id"] not in state["seen"]
                and (not s.get("ghost") if alive else s.get("ghost") and not state["ghostSeen"])]
    if not candidates:
        return None
    roll=encounter_roll(char,raw,region)
    if roll%100 >= (NORMAL_CHANCE if alive else GHOST_CHANCE):
        return None
    return candidates[(roll//100)%len(candidates)]


def opened(raw,scene):
    state=read(raw)
    state["seen"].append(scene["id"])
    state["seen"]=list(dict.fromkeys(state["seen"]))
    state["lastAt"]=raw.get("journeys",0)
    if scene.get("ghost"):state["ghostSeen"]=True
    raw[KEY]=state


def current(raw,edge,region):
    # Existing pending roadside encounter drains when flag switched off.
    # A dead Felix can never reappear alive, even if a stale marker remains.
    sid=edge.get("roadAsideScene129")
    if not isinstance(sid,str) or not sid.startswith(PREFIX) or not _ready(edge):
        return None
    state=read(raw);scene=catalogue().get(sid)
    if (not scene or scene["region"]!=region or sid not in state["seen"]
            or bool(scene.get("ghost"))!=state["dead"]):
        return None
    return scene


def _matches(state,requires):
    return all(k in NUMBERS and state[k]>=n for k,n in (requires or {}).items())


def available(raw,edge,scene):
    state=read(raw)
    bag=edge.get("bag") or {}
    return [c for c in scene["choices"] if _matches(state,c.get("requires"))
            and all((bag.get(code) or {}).get("qty",0)>=n for code,n in c.get("cost",{}).items())]


def action_id(scene,choice):
    return "aside129:"+scene["id"]+":"+choice["id"]


def present(raw,edge,scene):
    state=read(raw)
    intro=scene["description"]
    if not scene.get("ghost") and len(state["seen"])<=1 and not state["appliedFlags"]:
        intro="Путник представляется Феликсом. "+intro
    from app.domains.narrative import npc_reactions215
    if reaction:=npc_reactions215.road_text(raw,scene):
        intro+=" "+reaction
    from app.domains.world import felix214_art
    portrait=felix214_art.road(scene,raw)
    return dict(id=scene["id"].upper(),title=scene["title"],description=intro,
                **({"portrait":portrait} if portrait else {}),
                choices=[dict(id=action_id(scene,c),label=c["label"],stamina_cost=0) for c in available(raw,edge,scene)])


def choose(char,raw,edge,scene,action):
    from app.domains.world import survival,curse202,decision_receipt163
    choice=next((c for c in available(raw,edge,scene) if action_id(scene,c)==action),None)
    survival.check(choice is not None,"Это решение недоступно")
    state=read(raw)
    variant=next((row for row in choice.get("variants",[]) if _matches(state,row["when"])),None)
    result={**choice,**(variant or {})}
    # The scene is consumed in the accepted native command; all measurable
    # costs/rewards are existing expedition bag/energy deltas captured in 163.
    for code,n in result.get("cost",{}).items():
        row=edge["bag"][code]
        survival.check(row["qty"]>=n,"Предмет уже недоступен")
        row["qty"]-=n
        if not row["qty"]:edge["bag"].pop(code)
    for code,n in result.get("loot",{}).items():
        survival.add_material(edge,code,n)
    stamina=result.get("stamina",0)
    if stamina:
        char.stamina=max(0,min(char.max_stamina,char.stamina+curse202.stamina(char,stamina)))
    apply_raw(raw,[f"felix_{flag}:road:{scene['id']}:{choice['id']}" for flag in result["flags"]])
    edge.pop("roadAsideScene129",None)
    edge["notice"]=result["result"]
    edge[decision_receipt163.PROSE]=result["result"]
    return result["result"]
