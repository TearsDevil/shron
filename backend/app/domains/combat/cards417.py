"""Closed contextual pilot. Admission uses the server's native scene record,
never a client-declared location. The native adapter does not call this yet."""
from . import cards389 as e,cards414
CAUSEWAY="mire_sluice_plank"
ART="assets/art413-private/e01_2_swamp_causeway.webp"

def admit_from_native(s,story):
    # This is the exact existing Mire story state, not a fake new item.
    if (not cards414.active(s) or s["enemyKind"]!="gatekeeper" or s["turn"]!=1 or s["played"]
        or story.get("status")!="combat" or story.get("episode")!="sluice"
        or story.get("atHut") is not False or story.get("activeEnemy")!="story_gatekeeper"
        or (story.get("battle") or {}).get("status")!="active"):
        return False
    # Pin only the witnessed environment, no private boss script or future facts.
    if "environment417" in s:return False
    s["environment417"]={"scene":"mire_boss063:sluice","id":CAUSEWAY,"used":False}
    return True

def available(s):
    c=s.get("environment417")
    return bool(cards414.active(s) and c and c.get("scene")=="mire_boss063:sluice" and c.get("id")==CAUSEWAY and not c.get("used") and not s["result"] and s["power"]>=1)

def public(s):
    if not cards414.active(s) or not s.get("environment417"):return []
    return [{"id":CAUSEWAY,"name":"Опереться о настил","cost":1,"image":ART,
             "description":"Перенеси вес к краю старого настила. Доски могут не выдержать.",
             "enabled":available(s),"used":s["environment417"]["used"]}]

def play(s,key):
    if key!=CAUSEWAY or not available(s):raise e.RuleError("Окружение недоступно")
    s["environment417"]["used"]=True
    s["power"]-=1;s["block"]+=8
    # One actual tactical action, consumes a slot in accumulated effort.
    rhythm=s["rhythm"];rhythm["turnSpent"]+=1;rhythm["turnPlays"]+=1;rhythm["defenseCount"]+=1
    broke=s["intent"]=="heavy"
    if broke:s["recoil"]+=4
    return {"environment":key,"powerCost":1,"block":8,"recoil":4 if broke else 0,
            "text":"Доска треснула, опора ушла из-под ног." if broke else "Настил выдержал, появилась опора."}
