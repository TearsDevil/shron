"""Native 063 telegraphed timing for retained 5×3, P4 only.

In the one-action native turn, exposure/coverage are previous-action effects.
A multi-card turn has a single enemy response; use committed physical
actions, never dealt-card availability or client predictions. A heavy trade
is charged once per enemy response, not once per card. A native guard and
field wrap share one coverage reduction; if both a wrap and a closing heavy
occurred the two distinct next-response effects offset, never stack two
coverage reductions. Ordinary 5×3 block remains separate from this timing.
"""
from . import cards389 as cards

KEY = "intent714"
RULE = "mire-native-intent-v1"
STANCES = {"neutral","heavy","guard"}

def init():
    return {"heavy":False,"attack":False,"stance":"neutral","exposed":False}

def valid(p):
    t=p.get(KEY)
    return (isinstance(t,dict) and set(t)=={"heavy","attack","stance","exposed"}
            and all(type(t[k]) is bool for k in ("heavy","attack","exposed"))
            and t["stance"] in STANCES)

def guard_card(cid,role):
    return cid=="parry" and role in ("body","armor")

def heavy_card(cid,role):
    return role=="weapon" and cid in cards.HEAVY

def play(p,legacy,cid,role,result):
    """Observe exactly one accepted physical card, not a quote/retry/read."""
    t=p[KEY]
    if heavy_card(cid,role):
        t["heavy"]=True;t["stance"]="heavy"
    elif guard_card(cid,role):
        t["stance"]="guard"
    elif cid=="duck" or (role=="supply" and cid=="band"):
        t["stance"]="neutral"
    elif result.get("damage",0)>0 and (role=="weapon" or cid=="jab"):
        t["attack"]=True;t["stance"]="neutral"
    # Mark, breath and other abstract skills don't retroactively erase a
    # concrete heavy wind-up/guard. Shield cards grant their own block.

def incoming(p,legacy,raw):
    """Apply the canonical classic values at most once to the real threat."""
    if raw<=0:return 0
    t=p[KEY]; b=p["battle"]
    enrage=p["turnStartEnemy"]<=b["enemyMax"]*.4
    if b["intent"]=="strike" and t["attack"] and not enrage and legacy["loadout"]["initiative"]>=8:
        raw-=2
    if b["intent"]=="heavy" and t["heavy"]:
        raw+=6
    if t["exposed"]:raw+=4
    if p["covered"]:raw-=4
    return max(0,raw)

def finish(p):
    """After one accepted response only; preserve next-turn stance in pin."""
    t=p[KEY];terminal=bool(p["battle"]["result"])
    p["covered"]=not terminal and (t["stance"]=="guard" or p["pendingCover"])
    p["pendingCover"]=False
    p[KEY]=init()
    p[KEY]["exposed"]=not terminal and t["stance"]=="heavy"

def describe(p):
    t=p[KEY];out=[]
    if t["exposed"]:out.append("После тяжёлого приёма ты открыт: ближайший удар сильнее на 4.")
    if p["covered"]:out.append("Прикрытие ослабляет ближайший удар на 4.")
    if t["heavy"] and p["battle"]["intent"]=="heavy":out.append("Тяжёлый приём против замаха: ответ сильнее на 6, если не уйти.")
    if t["stance"]=="heavy":out.append("Последний тяжёлый приём открывает героя на следующий ход.")
    if t["stance"]=="guard":out.append("Последнее парирование даст прикрытие на следующий ход.")
    return out

def preview_rows(p,cid,role):
    """Server-authored conditional card-face labels; no draws/probabilities."""
    if heavy_card(cid,role):
        out=["Если последний значимый приём хода тяжёлый, следующий удар +4."]
        if p["battle"]["intent"]=="heavy":
            out.append("Ответ врага +6 один раз за ход, если не уклониться.")
        return out
    if guard_card(cid,role):
        return ["Если закончить парированием, следующий входящий удар −4; с повязкой не складывается."]
    return []
