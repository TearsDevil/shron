"""One physical learned card per new native encounter; pinned 489 contract.

This pure module is also imported by the standalone engine. No DB, clock,
seed changes, or setting checks during play. A card cannot be born in a
generic fixture deck; the native adapter inserts it at real admission.
"""
KEY="memory489"
VERSION="489-earned-v1"
SHIELD_VERSION="515-shield-v1"

# card: property, role, name, effort, base stamina, damage, block, gate
RULES={
    "memory489_grip": ("club_grip444","weapon","Верный хват",1,1,0,9,"heavy"),
    "memory489_service": ("club_service444","weapon","Долгая служба",2,2,7,0,"attack"),
    "memory489_survivor": ("armor_survivor444","armor","Сшита выжившим",1,1,0,9,"wounded"),
    "memory489_mud": ("boots_mud444","boots","Знает гать",1,1,0,11,"fast"),
    "memory489_far": ("boots_far444","boots","Дальняя тропа",2,1,0,11,"always"),
    "memory515_shield": ("shield_impact444","shield","Помнит натиск",2,2,0,15,"incoming"),
}
DESCRIPTIONS={
    "memory489_grip":"Под тяжёлый замах: 9 защиты. Уверенный хват получает опору, не наносит урона.",
    "memory489_service":"7 базового урона. На этом ударе до 1 меньше реального износа оружия, только если удар дошёл.",
    "memory489_survivor":"При ране (здоровье ниже максимума): 9 защиты. Не лечит и не восстанавливает броню.",
    "memory489_mud":"Против быстрого врага в топи: 11 защиты; такой же уход с линии удара, как обычный манёвр.",
    "memory489_far":"11 защиты. Дорожный манёвр стоит 2 усилия и 1 базовую силу вместо 2.",
    "memory515_shield":"15 базовой защиты при ударе или тяжёлом замахе. Щит изнашивается как обычно; не добавляет отдельное отражение.",
}
C={k:[r[2],r[3],DESCRIPTIONS[k]+" Один раз за бой; заменяет карту того же экземпляра."] for k,r in RULES.items()}
DAMAGE={k:r[5] for k,r in RULES.items() if r[5]}
BLOCK={k:r[6] for k,r in RULES.items() if r[6]}

def contract(cid):return SHIELD_VERSION if cid=="memory515_shield" else VERSION

def legal(s,k,cid):
    p=s.get(KEY) or {};a=s.get("six439") or {};r=RULES.get(cid)
    if not (r and p.get("contract")==contract(cid) and p.get("version")==s.get("version")
            and a.get("road454") and not s.get("targets") and p.get("region") in (
                 "REG_045_BLACKWOODS","REG_045_ROTTEN_MIRE","REG_045_STONE_MEZHA")
            and not p.get("paid") and p.get("card")==cid and p.get("index")==k
            and type(k) is int and k in s["hand"] and k not in s["used"]
            and a["roles"][k]==p.get("role")==r[1] and a["refs"][k]==p.get("uuid")
            and ((s.get("sources") or {}).get(r[1]) or {}).get("uuid")==p.get("uuid")
            and p.get("condition",0)>0 and (r[1]!="weapon" or s.get("weaponWear",0)>0)
            and (r[1]!="shield" or a.get("shieldWear",0)>0)):
        return False
    gate=r[7]
    return (gate=="always" or gate=="attack" or gate=="heavy" and s["intent"]=="heavy"
            or gate=="incoming" and s["intent"] in ("strike","heavy")
            or gate=="wounded" and s["hp"]<s["maxHp"]
            or gate=="fast" and p["region"]=="REG_045_ROTTEN_MIRE" and s["enemyKind"]=="fast")

def consume(s,k,cid):
    p=s[KEY]
    if p.get("card")!=cid or p.get("index")!=k or p.get("paid") or k not in s["used"]:
        raise ValueError("Invalid memory receipt 489")
    p["paid"]=True

def stamina(s,cid,cost):
    p=s.get(KEY) or {}
    return RULES[cid][4] if cid in RULES and p.get("contract")==contract(cid) and p.get("card")==cid else cost

def behavior(cid):
    # Reuse the already tested ordinary movement intent interaction; no
    # additive or separate counter.
    return "ward" if cid=="memory515_shield" else "c454_081" if cid in ("memory489_mud","memory489_far") else cid

def wear(s,cid,wear):
    p=s.get(KEY) or {}
    if cid!="memory489_service" or p.get("contract")!=VERSION or not p.get("paid"):
        return wear
    after=max(0,wear-1)
    available=s["weaponWear"]
    p["wearSaved"]=min(available,wear)-min(available,after)
    return after
