"""Experimental, pure Five Sparks rules. Never used by production routing."""
from copy import deepcopy
from math import exp

HOUR = 3600
FREE = 24 * HOUR
FLOOR = 12 * HOUR
NATURAL = 48 * HOUR
TASK_REDUCTION = 3 * HOUR
TASKS = ("hearth", "gather", "help", "prepare")
OUTCOMES = ("rescue", "injury", "trauma", "loot_loss", "death")
RITES = {"rite4": (3, 8, 0), "rite5": (4, 12, 1)}
DEMO = {
    "demo_rescue": "rescue", "demo_injury": "injury", "demo_trauma": "trauma",
    "demo_loot_loss": "loot_loss", "demo_lethal": "death",
}
CLOCK_ACTIONS = {"advance_12h": 12 * HOUR, "advance_48h": NATURAL}


class Rejected(ValueError):
    """A command is not available in the server's current state."""


def severity_distribution(*, region: float, enemy: float, hp: float, stamina: float,
                          gear: float, escape: float) -> dict[str, float]:
    """Illustrative distribution for confirmed eligible defeat, not a live rule."""
    inputs = (region, enemy, hp, stamina, gear, escape)
    if not all(0 <= candidate <= 1 for candidate in inputs):
        raise ValueError("outcome inputs outside [0,1]")
    score = 1.00*region + 1.15*enemy + 0.90*(1-hp) + 0.55*(1-stamina) + 0.85*(1-gear) - 0.85*escape
    # Logistic noise with scale 0.42, and mutually exclusive ordered outcomes.
    cdf = [0.] + [1 / (1 + exp((score - cut) / .42)) for cut in (1.45, 2.45, 3.05, 4.30)] + [1.]
    return {outcome: b-a for outcome,a,b in zip(OUTCOMES,cdf,cdf[1:])}


def proposed_outcome(*, region: float, enemy: float, hp: float, stamina: float,
                     gear: float, escape: float, draw: float) -> str:
    """Synthetic draw only, with no route and no approved probabilities."""
    if not 0 <= draw < 1:
        raise ValueError("draw outside [0,1)")
    distribution = severity_distribution(region=region,enemy=enemy,hp=hp,stamina=stamina,
                                         gear=gear,escape=escape)
    boundary = 0.
    for outcome,weight in distribution.items():
        boundary += weight
        if draw < boundary:
            return outcome
    return "death"

def initial(now: int) -> dict:
    return {"v":2,"revision":0,"sparks":5,"cycle":0,"deathAt":None,"readyAt":None,
            "nextNaturalAt":None,"usedTasks":[],"asOf":now,"clockOffset":0,
            "riteUnits":20,"rareTokens":1,"lastOutcome":None}


def project(saved: dict, now: int) -> dict:
    out = deepcopy(saved)
    now = max(now, out["asOf"])
    step = out["nextNaturalAt"]
    if 0 < out["sparks"] < 3 and step is not None and now >= step:
        count = min(3 - out["sparks"], 1 + (now-step)//NATURAL)
        out["sparks"] += count
        out["nextNaturalAt"] = step + count*NATURAL if out["sparks"] < 3 else None
    return out


def _receipt(out: dict, kind: str, before: int, now: int):
    out["lastOutcome"] = dict(kind=kind, sparksBefore=before, sparksAfter=out["sparks"],
                              revision=out["revision"] + 1, at=now,
                              lootLossPct=20 if kind == "loot_loss" else 0)


def settle_defeat(out: dict, kind: str, now: int):
    if out["sparks"] == 0:
        raise Rejected("Дух не может погибнуть или потерять искру повторно.")
    before = out["sparks"]
    if kind == "death":
        out["sparks"] -= 1
        if out["sparks"] == 0:
            out.update(cycle=out["cycle"] + 1, deathAt=now, readyAt=now+FREE,
                       usedTasks=[], nextNaturalAt=None)
        elif out["sparks"] < 3 and out["nextNaturalAt"] is None:
            out["nextNaturalAt"] = now+NATURAL
    _receipt(out,kind,before,now)


def apply(saved: dict, action: str, now: int, *, demo: bool) -> dict:
    now = max(saved["asOf"],now)
    out = project(saved,now)
    if action in DEMO and demo:
        settle_defeat(out,DEMO[action],now)
    elif action in CLOCK_ACTIONS and demo:
        now += CLOCK_ACTIONS[action]
        out["clockOffset"] += CLOCK_ACTIONS[action]
        out = project(out,now)
    elif action in TASKS:
        if out["sparks"] != 0 or action in out["usedTasks"] or now >= out["readyAt"]:
            raise Rejected("Это действие доступно духу один раз до готовности обряда.")
        out["usedTasks"].append(action)
        out["readyAt"] = max(out["deathAt"]+FLOOR,out["readyAt"]-TASK_REDUCTION)
    elif action == "revive":
        if out["sparks"] != 0 or now < out["readyAt"]:
            raise Rejected("Бесплатный обряд пока недоступен.")
        out.update(sparks=1,deathAt=None,readyAt=None,nextNaturalAt=now+NATURAL,usedTasks=[])
        _receipt(out,"revived",0,now)
    elif action in RITES:
        needed,units,tokens=RITES[action]
        if out["sparks"] != needed or out["riteUnits"] < units or out["rareTokens"] < tokens:
            raise Rejected("Недостаточно искр или условных материалов для обряда.")
        out["sparks"] += 1
        out["riteUnits"] -= units
        out["rareTokens"] -= tokens
        _receipt(out,action,needed,now)
    else:
        raise Rejected("Действие недоступно.")
    out.update(revision=saved["revision"]+1,asOf=now)
    return out


def view(saved: dict, now: int, *, demo: bool, applied: bool = False) -> dict:
    now=max(saved["asOf"],now)
    p=project(saved,now)
    spirit=p["sparks"] == 0
    return {k:p[k] for k in ("v","revision","sparks","readyAt","nextNaturalAt","cycle","usedTasks","lastOutcome")} | {
        "serverNow": now,
        "spirit": spirit,
        "applied": applied,
        "demoControls": demo,
        "canRevive": spirit and now>=p["readyAt"],
        "enabledTasks": [task for task in TASKS if task not in p["usedTasks"]] if spirit and now<p["readyAt"] else [],
        "rituals": {name:dict(enabled=p["sparks"]==need and p["riteUnits"]>=units and p["rareTokens"]>=tokens,
                               units=units,tokens=tokens) for name,(need,units,tokens) in RITES.items()},
        "riteUnits":p["riteUnits"],"rareTokens":p["rareTokens"],
    }
