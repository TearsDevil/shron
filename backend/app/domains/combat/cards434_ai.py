"""Private v4 foe profiles: fixed and observable, never inspect hand or future seed.
Opening changes apply only to new v4 training runs; all earlier versions immutable.
"""
from copy import deepcopy
from . import cards389 as e

# Deliberately only training opponents; not global damage multipliers.
PROFILE = {"ordinary": (72, 13, 23), "fast": (62, 12, 19)}

def open_v4(s):
    if s["enemyKind"] in PROFILE:
        hp,strike,heavy=PROFILE[s["enemyKind"]]
        s["enemyMax"]=s["enemy"]=hp
        s["enemyRules"]=deepcopy(s["enemyRules"])
        s["enemyRules"][1:3]=[strike,heavy]
    react_v4(s)

def react_v4(s):
    r=s["rhythm"]; kind=s["enemyKind"];intent=s["intent"]
    r["reaction"]=""
    if intent=="brace":return
    if kind=="ordinary":
        if r["lastAttack"]>=2:r["reaction"]="close_guard"
        elif r["lastDefense"]>=1:r["reaction"]="feint"
    elif kind=="fast":
        r["reaction"]="flank" if r["lastDefense"] else "circling"
    elif kind=="heavy" and r["lastAttack"]>=2:r["reaction"]="planted"
    elif kind=="magic" and r["lastDefense"]>=2:r["reaction"]="veil"
    elif kind=="group" and r["lastDefense"]>=2 and sum(t["hp"]>0 for t in s.get("targets",[]))>=2:r["reaction"]="split"
    elif kind=="control" and r["lastAttack"]>=2:r["reaction"]="distance"

def modifier_v4(s,cid,dmg):
    reaction=s["rhythm"]["reaction"]
    if reaction in ("close_guard","planted") and cid not in e.PIERCE:return dmg*2//3
    if reaction in ("circling","flank","distance") and cid in ("club","chop","finish","thrust") and not s["mark"]:
        return dmg*2//3
    return dmg

def block_v4(s,b):
    if s["rhythm"]["mobility"]:return b
    reaction=s["rhythm"]["reaction"]
    if reaction in ("flank","split"):return b//2
    if reaction in ("feint","veil"):return b*3//4
    return b

def tell_v4(s,original):
    reaction=s["rhythm"]["reaction"]
    desc={"close_guard":"Сторож прикрывает плечо после твоих ударов.","feint":"Сторож обманчиво открывает плечо.",
          "circling":"Тварь мечется между корнями.","flank":"Тварь метит в бок, где кончается твоя защита.",
          "planted":"Громила упирает ноги, закрывает себя каменным плечом.",
          "veil":"Тень растягивает морок вокруг неподвижной защиты.","split":"Сторожа расходятся, обходят твою стойку.",
          "distance":"Вымогатель отступает на шаг после серии ударов."}.get(reaction)
    return original+(" · "+desc if desc else "")
