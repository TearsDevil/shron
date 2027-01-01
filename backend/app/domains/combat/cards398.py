"""Version-pinned, optional training extension of 389. Never replaces native combat.

A stored run selects its rule revision, not the currently enabled flag. The
baseline author version remains byte-for-byte compatible.
"""
from . import cards389 as e

VERSION = "398-native-v2:" + e.VERSION.split(":")[-1]
from .cards414 import VERSIONS
from .cards439 import VERSION as V439
from .cards454_rules import VERSION as V454
from .cards468_rules import VERSIONS as TEMPO_VERSIONS
SUPPORTED = (e.VERSION, VERSION, *VERSIONS, V439, V454,*TEMPO_VERSIONS)

def active(s):
    return s.get("version") in (VERSION,*VERSIONS)

def upgrade(s, *, family="none", shield=0, condition=100, strength=0, wear_reduction=0):
    if s["version"] != e.VERSION:
        raise e.RuleError("Версия тренировки уже закреплена")
    s["version"] = VERSION
    s["initialWear"]=s.get("weaponWear",0)
    s["virtualCosts"]={"wraps":0,"spells":0,"health":0,"weaponWear":0,"shieldWear":0}
    s["tactics"] = {"family":family,"shield":max(0,int(shield)),
                    "condition":max(0,min(100,int(condition))),
                    "strength":max(0,min(3,int(strength))),
                    "wearReduction":max(0,min(20,int(wear_reduction))),
                    "distance":True,"stagger":0,"chain":0,"wearCredit":0,
                    "shieldBlock":0}
    if s["enemyKind"]=="group":
        s["targets"]=[{"id":"front","name":"Первый сторож","hp":42,"maxHp":42,"mark":0},{"id":"rear","name":"Второй сторож","hp":34,"maxHp":34,"mark":0}]
    return s

def target(s,key):
    if not s.get("targets"):
        if key is not None:raise e.RuleError("Цель недоступна")
        return None
    row=next((t for t in s["targets"] if t["id"]==key and t["hp"]>0),None) if key is not None else next((t for t in s["targets"] if t["hp"]>0),None)
    if row is None:raise e.RuleError("Цель недоступна")
    return row

def start(char,items,seed,**kwargs):
    from .cards400_gear import project
    s=e.native_start(char,items,seed,**kwargs)
    from app.domains.world import life153
    s=upgrade(s,**project(char,items,s))
    life=life153.public(char.narrative)
    s["sparksAtStart"]=life.get("sparks") if life.get("enabled") else None
    from .appearance_120 import combat_appearance
    from .visual186 import combat_kit186
    from app.domains.world import fate200,curse202
    s["hero"]=combat_appearance(char)
    usable=fate200.available_items(char,curse202.state(char),items)
    weapon=s["sources"]["weapon"] or {}
    s["heroKit"]=combat_kit186(char,usable,weapon.get("uuid"),s.get("weaponWear",0))
    return s

def details(s):
    if not active(s):return {}
    t=s["tactics"]
    from copy import deepcopy
    kit=deepcopy(s.get("heroKit"))
    if kit:
        for k,wear in (("weapon",s.get("weaponWear",0)),("shield",t["shield"])):
            source=s.get("sources",{}).get(k) or {}
            if kit.get(k):kit[k]["condition"]=min(kit[k].get("condition") or 0,100*wear//max(1,source.get("maxDurability") or 1))
    return {"hero":s.get("hero"),"heroKit186":kit,"trainingRules":"native-v2","shieldCondition":t["shield"],"atDistance":t["distance"],
            "staggered":bool(t["stagger"]), "family":t["family"],"sparks":s.get("sparksAtStart"),"virtualCosts":dict(s["virtualCosts"]),"targets":[{k:v for k,v in row.items() if k!="mark"} for row in s.get("targets",[])]}

def before(s):
    if not active(s):return None
    return (s["hp"],s.get("weaponWear",0),s["tactics"]["shield"],s.get("received",0))

def cost(s,prior,card=None):
    if prior is None:return
    hp,wear,shield,received=prior
    c=s["virtualCosts"]
    c["wraps"]+=int(card=="band");c["spells"]+=int(bool(card and card.startswith("spell_")))
    c["health"]+=max(0,s["received"]-received)
    c["weaponWear"]+=max(0,wear-s.get("weaponWear",0));c["shieldWear"]+=max(0,shield-s["tactics"]["shield"])
