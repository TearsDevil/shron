"""Rhythm reacts to previous committed player turns, never cards in hand or
hidden decisions. These are training opponents, not the authored boss AI."""
from . import cards414

def active(s):return s.get("version") in (cards414.V415,cards414.V416,cards414.V416R2,cards414.V430)

def react(s):
    if not active(s):return
    if s["version"]==cards414.V430:
        from .cards434_ai import react_v4
        return react_v4(s)
    r=s["rhythm"];kind=s["enemyKind"]
    r["reaction"]=""
    if kind=="ordinary":
        if r["lastRepeated"]>=2 and s["intent"]!="heavy":
            # The enemy visibly tightens a guarded stance after repeated attack.
            s["intent"]="brace";r["reaction"]="close_guard"
            r["lastRepeated"]=0
        elif r["lastDefense"]>=2 and not r["lastAttack"] and s["intent"]!="brace":
            r["reaction"]="feint"
    elif kind=="fast" and r["lastDefense"]>=1 and s["intent"]!="brace":
        r["reaction"]="flank"

def modifier(s,cid,dmg):
    if not active(s):return dmg
    if s["version"]==cards414.V430:
        from .cards434_ai import modifier_v4
        return modifier_v4(s,cid,dmg)
    if s["enemyKind"]=="fast" and s["intent"]=="strike" and cid in ("club","chop","finish","thrust") and not s["mark"]:
        # A wide, committed strike against movement may not connect fully.
        return dmg*2//3
    return dmg

def effective_block(s,block):
    if not active(s):return block
    if s["version"]==cards414.V430:
        from .cards434_ai import block_v4
        return block_v4(s,block)
    r=s["rhythm"]
    if r["reaction"]=="feint" and not r["mobility"]:return block*3//4
    if r["reaction"]=="flank" and not r["mobility"]:return block//2
    return block

def tell(s,original):
    if not active(s):return original
    if s["version"]==cards414.V430:
        from .cards434_ai import tell_v4
        return tell_v4(s,original)
    return {"close_guard":"Сторож замечает повторяющиеся удары и смыкает защиту.",
            "feint":"Сторож переносит вес и обманчиво открывает плечо.",
            "flank":"Тварь кружит у края опоры, ищет бок."}.get(s["rhythm"]["reaction"],original)
