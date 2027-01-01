"""Successor 483: observable contact pressure and earned finite openings.

Only completed turns change the next posture; no reads of hidden deck or RNG.
No global change to enemy HP, base damage, cards, native resources or limits.
"""
import hashlib,json

CONTRACT={
    "rules":"483-contact-v1",
    "ordinary_guard_ratio":[1,2], "ordinary_repeat_ratio":[2,3], "ordinary_close_full_cover":True,
    "fast_first_stationary_ratio":[1,2],"fast_followup_stationary_ratio":[1,3],
    "fast_reposition_ratio":[1,2],"fast_followup_pressure":[2,6], "fast_mobile_followup":5,
    "ordinary_posture_pressure":[3,6],
    "recovery_at_power":2,"recovery_uses":3,"recovery_turns":2,"recovery_bonus":2,"recovery_requires_working_weapon":True,
    "blunt_heavy_interrupt_bonus":2,"short_mobile_wide_bonus":2,
    "long_mark_bonus":2,"staff_guard_bonus":2,
}
VERSION=CONTRACT["rules"]+":"+hashlib.sha256(json.dumps(CONTRACT,sort_keys=True).encode()).hexdigest()[:16]
def active(s):return s.get("version")==VERSION and bool(s.get("six439"))

def init(s):
    s["six439"].update(close483=False,nextClose483=False,recovery483=CONTRACT["recovery_uses"],recoveryBoost483=0)

def rule_strike(s):
    # Local configuration, not a global value change.
    from .cards389 import config
    return config(s)[1]

def sufficient(s,block=None):
    n,d=CONTRACT["ordinary_guard_ratio"]
    return (s["block"] if block is None else block)>=((rule_strike(s)*n+d-1)//d)

def reset(s):
    a=s["six439"];a["close483"]=bool(a.pop("nextClose483",False))
    if a["recoveryBoost483"]:
        s["power"]=max(s["power"],min(4,s["powerEach"]+CONTRACT["recovery_bonus"]));a["recoveryBoost483"]-=1

def attack(s,cid,dmg,row,marked,protected):
    from . import cards468_rules as old
    kind=s["enemyKind"];a=s["six439"];family=a.get("family454")
    if kind=="ordinary":
        if s["intent"]=="strike" and not protected and not marked:
            n,d=old.CONTRACT["ordinary_open_guard_ratio"];dmg=dmg*n//d
        if a["close483"] and s["intent"]!="brace" and (a["attacks468"] or s["block"]<rule_strike(s)) and not marked and not a["counter468"]:
            n,d=CONTRACT["ordinary_repeat_ratio"];dmg=dmg*n//d
    elif kind=="fast" and s["intent"]!="brace":
        if not a["mobile468"] and not marked and not a["counter468"]:
            if a["attacks468"] and cid not in old.LONG:n,d=CONTRACT["fast_followup_stationary_ratio"]
            elif a["close483"]:n,d=CONTRACT["fast_reposition_ratio"]
            elif cid not in old.LONG:n,d=CONTRACT["fast_first_stationary_ratio"]
            else:n,d=1,1
            dmg=dmg*n//d
        if cid in old.LONG and family=="long":dmg+=2
    # Extra earned family-specific opportunities; never apply to jab/empty hand.
    if cid in old.BLUNT and family=="blunt" and s["intent"]=="heavy":dmg+=CONTRACT["blunt_heavy_interrupt_bonus"]
    if cid=="c454_022" and family=="short" and a["mobile468"] and a["attacks468"]==0:dmg+=CONTRACT["short_mobile_wide_bonus"]
    if cid=="c454_038" and family=="long" and marked:dmg+=CONTRACT["long_mark_bonus"]
    if cid=="oak" and family=="staff" and protected and a["attacks468"]==0:dmg+=CONTRACT["staff_guard_bonus"]
    return dmg

def adjust_incoming(s,base):
    from . import cards468_rules as old
    a=s["six439"];kind=s["enemyKind"]
    if s["intent"]=="brace":return base
    if kind=="ordinary":
        if s["intent"]=="strike" and not sufficient(s):
            per,cap=old.CONTRACT["ordinary_exposed_response"];base+=min(cap,per*a["attacks468"])
        if a["close483"] and a["attacks468"] and not sufficient(s):
            per,cap=CONTRACT["ordinary_posture_pressure"];base+=min(cap,per*a["attacks468"])
    elif kind=="fast" and a["mobile468"] and a["close483"] and not a["guarded468"]:
        base+=CONTRACT["fast_mobile_followup"]
    elif kind=="fast" and not a["mobile468"]:
        if s["intent"]=="heavy":base+=old.CONTRACT["fast_exposed_pounce"]
        else:
            per,cap=old.CONTRACT["fast_exposed_followup"];base+=min(cap,per*a["attacks468"])
        per,cap=CONTRACT["fast_followup_pressure"];base+=min(cap,per*a["attacks468"])
    return base

def finish_turn(s,incoming,block):
    a=s["six439"]
    if s["enemyKind"] in ("ordinary","fast"):
        a["nextClose483"]=(a["attacks468"]>=2 or (a["attacks468"]>0 and not a["close483"]) if s["enemyKind"]=="ordinary" else a["attacks468"]>=2 or (a["attacks468"]>0 and a["mobile468"]))
    if (s["enemyKind"]=="gatekeeper" and s["powerEach"]==CONTRACT["recovery_at_power"]
            and a.get("family454") not in (None,"none") and s.get("weaponWear",1)>0 and a.get("earnedCounter468")
            and a["recovery483"]>0 and not a["recoveryBoost483"]):
        # Actual defense met a heavy swing, opening a short recovery window.
        # Separate from breath reserve, finite and cannot stack.
        a["recovery483"]-=1
        a["recoveryBoost483"]=CONTRACT["recovery_turns"]

def tell(s):
    a=s["six439"];kind=s["enemyKind"];parts=[]
    if kind=="ordinary" and s["intent"]=="strike":
        parts.append("Слабое прикрытие не останавливает встречный удар.")
    if a["close483"] and kind=="ordinary":parts.append("После увиденного замаха сторож плотнее сомкнул защиту.")
    if kind=="fast" and s["intent"]!="brace":parts.append("Ловит неподвижного бойца; длинное оружие удерживает дистанцию.")
    if a["close483"] and kind=="fast":parts.append("После атаки тварь сменила сторону; у неподвижной цели уязвим бок, а одного уклонения мало, чтобы закрыться от встречного выпада.")
    if kind=="gatekeeper" and s["powerEach"]==CONTRACT["recovery_at_power"] and a["recovery483"]>0 and a.get("family454") not in (None,"none") and s.get("weaponWear",1)>0:
        parts.append("Отражённый тяжёлый замах даёт короткую передышку уставшему вооружённому бойцу.")
    return " ".join(parts)

def description(s,cid,base):
    if cid=="c454_003":return base+" Сбитый тяжёлый замах даёт дополнительный удар дубиной."
    if cid=="c454_022":return base+" Первый широкий рубящий удар после смены позиции сильнее."
    if cid=="c454_038":return base+" Отметка открывает дополнительный просвет наконечнику."
    if cid=="oak":return base+" Первый удар из-под прикрытия особенно силён."
    return base

def details(s):
    a=s["six439"]
    return {"catalogVersion":"483-contact-v1","recoveryWindows483":a["recovery483"],"recoveryTurns483":a["recoveryBoost483"],"enemyPosture":"reposition" if a["close483"] and s["enemyKind"]=="fast" else "close" if a["close483"] else "normal"}
