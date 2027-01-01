"""Bounded v2 family rules. V1 never enters this module."""
from . import cards398

def weapon_modifier(s,cid,k,dmg):
    if not cards398.active(s) or type(k) is not int or k>=4 or not dmg or not s.get("weaponWear",0):
        return dmg
    t=s["tactics"]; family=t["family"]
    # These are distinct weapon roles, never universal class bonuses.
    if family=="long":
        from .cards414 import V416,V416R2,V430
        dmg=max(1,dmg+((1 if t["distance"] else -3) if s.get("version") in (V416,V416R2,V430) else (2 if t["distance"] else -2)))
    elif family=="short" and cid=="chop" and t["chain"]:
        dmg+=3
    dmg += t["strength"]
    if t["condition"] <= 20:dmg=max(1,dmg-2)
    return dmg

def after_attack(s,cid,k,damage,block):
    if not cards398.active(s):return
    t=s["tactics"]
    if cid=="aim":t["distance"]=True
    from .cards414 import V416,V416R2,V430
    if s.get("version") in (V416,V416R2,V430) and cid=="thrust":t["distance"]=False
    if type(k) is not int:return
    if k<4 and damage:
        if t["family"]=="blunt" and cid=="club" and s["intent"]!="brace":t["stagger"]=min(4,max(t["stagger"],3))
        if t["family"]=="short":t["chain"]=int(cid in ("cut","nick"))
    if 4<=k<7 and t["shield"]>0 and cid in ("ward","rip"):
        t["shieldBlock"]+=block

def reduce_incoming(s,amount):
    if not cards398.active(s):return amount
    return max(0,amount-s["tactics"]["stagger"])

def after_end(s,loss,absorbed):
    if not cards398.active(s):return
    t=s["tactics"]
    if loss:t["distance"]=False
    t["stagger"]=0;t["chain"]=0
    # One wear charge per turn with real shield participation and absorption.
    if t["shield"]>0 and t["shieldBlock"]>0 and absorbed>0:
        t["shield"]-=1
        if not t["shield"]:s["cards"][4:7]=["duck","parry","knock"]
    t["shieldBlock"]=0
