"""Read-only projections of accepted native P3 actions.

The story owns rewards, wounds, and delivery. This module only records the
visible facts at admission and at terminal settlement; GET is non-mutating.
"""
from app.domains.world import life153, mire063, wisdom266
from .appearance_120 import combat_appearance
from .visual186 import after_kit186

START = "cardMirePresentationStart714"
TERMINAL = "cardMireTerminal714"
TOPIC = "card_mire714"

def admitted(raw):
    wisdom266.mark(raw, TOPIC)

def cast_observed(raw):
    """Successful paid native P4 cast only, never preview or a read."""
    wisdom266.mark(raw, "card_mire_magic714")

def _gear(char, items):
    from app.domains.combat import gear_062
    # Canonical gear loadout already resolves readable equipment names.
    loadout = gear_062.build_loadout(items)
    named = [loadout.get("weapon") or {}, *(loadout.get("armor") or [])]
    names = {r.get("code"):r.get("name") for r in named if isinstance(r,dict)}
    rows = []
    for item in items:
        if item.owner_char_id != char.id or not item.equipped_slot or item.quantity <= 0 or not item.max_durability:
            continue
        rows.append({"uuid":str(item.id),"code":item.template_code,
                     "name":(item.genetics or {}).get("custom_name") or names.get(item.template_code) or item.template_code,
                     "now":max(0,item.durability),"max":item.max_durability})
    return rows

def _bag(s):
    names = mire063.drop_names()
    result = {}
    delivered = set(s.get("deliveredLoot", []))
    for key, code in s.get("loot", {}).items():
        if key not in delivered and code in names:
            result[code] = result.get(code,0)+1
    return [{"code":c,"name":names[c],"quantity":n} for c,n in result.items()]

def active(char, items):
    view = {"hero":combat_appearance(char)}
    try:
        if kit := after_kit186(char,items): view["heroKit186"] = kit
    except (AttributeError, KeyError, TypeError, ValueError):
        pass
    sparks = life153.public(char.narrative).get("sparks")
    if type(sparks) is int: view["sparks"] = sparks
    return view

def capture(char,s,items):
    # Failure to resolve an optional art/presentation fact cannot block a
    # canonical legacy/native action, or create false numerical data.
    try:
        return {"gear":_gear(char,items), "bag":_bag(s)}
    except (AttributeError, KeyError, TypeError, ValueError):
        return None

def start(char,s,items):
    s.pop(TERMINAL,None)
    s[START]=capture(char,s,items)

def finish(char,raw,s,items,before,*,spent_wraps=0,experience=0):
    snap=s.pop(START,None)
    if not snap or not before or s.get("activeEnemy")!="bog_wraith":return
    status=(s.get("battle") or {}).get("status")
    kind={"victory":"victory","defeat":"defeat","retreated":"retreat"}.get(status)
    if not kind:return
    current=capture(char,s,items)
    if current is None:return
    prior={r["uuid"]:r for r in snap["gear"]}
    changed=[]
    # Match the original real slot/UUID; absent confiscated rows aren't
    # guessed as wear. Native life receipt presents actual loss separately.
    for r in current["gear"]:
        if r["uuid"] in prior:
            changed.append({k:v for k,v in r.items() if k!="uuid"}|{"lost":max(0,prior[r["uuid"]]["now"]-r["now"])})
    before_bag={r["code"]:r["quantity"] for r in before["bag"]}
    new_loot=[{**r,"quantity":r["quantity"]-before_bag.get(r["code"],0)} for r in current["bag"] if r["quantity"]>before_bag.get(r["code"],0)]
    view={"revision":s["revision"]+1,"region":"REG_045_ROTTEN_MIRE","hp":max(0,s["battle"]["hp"]),"maxHp":s["battle"]["loadout"]["hp"],
          "stamina":max(0,s["battle"]["stamina"]),"maxStamina":s["battle"]["loadout"]["stamina"],"gear":changed,
          "wraps":spent_wraps,"bag":current["bag"],
          "lootPending":True,"nativeEnemyId":"bog_wraith",**active(char,items)}
    sparks=life153.public(raw).get("sparks")
    if type(sparks) is int:view["sparks"]=sparks
    s[TERMINAL]={"kind":kind,"enemyId":"bog_wraith","enemyName":"Болотник","loot":new_loot,
                 "experience":experience,"presentation714":view}

def public(s):
    receipt=s.get(TERMINAL)
    if receipt and s.get("status") in {"aftermath","return"} and (receipt.get("presentation714") or {}).get("revision")==s.get("revision"):
        return receipt
