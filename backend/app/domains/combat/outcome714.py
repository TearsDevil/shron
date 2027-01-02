"""Presentation-only facts from the same committed native road settlement.

No grant, inventory mutation, choice, RNG, hidden hand or new game rule. An
older receipt without these optional facts keeps the existing generic surface.
"""
from app.domains.world import life153, fate200, curse202
from .appearance_120 import combat_appearance
from .visual186 import after_kit186

def bag_projection(edge):
    return [{"code":str(code),"name":item["name"],"quantity":item["qty"]}
            for code,item in edge.get("bag",{}).items() if item.get("qty",0)>0]

def snapshot(char,raw,edge,pin,items,kind):
    # A presentation-only error must never strand a valid existing battle.
    if not life153.enabled():return None
    try:return _snapshot(char,raw,edge,pin,items)
    except (AttributeError,KeyError,TypeError,ValueError,IndexError):
        return None

def _snapshot(char,raw,edge,pin,items):
    battle=pin["battle"]
    sources=battle.get("sources") or {}
    # Use only identified source rows that still match their pinned slot and
    # owner. An unmatched source must not fabricate a durability change.
    gear=[]
    for role,slot in (("weapon","MAIN_HAND"),("shield","OFF_HAND"),("armor","BODY"),("boots","BOOTS")):
        source=sources.get(role)
        if not source:continue
        row=next((x for x in items if str(x.id)==source.get("uuid") and x.owner_char_id==char.id and x.quantity>0 and x.equipped_slot==slot),None)
        if row is None:continue
        before=source.get("durability")
        gear.append({"code":row.template_code,"name":source.get("name") or row.template_code,
                     "now":row.durability,"max":row.max_durability,
                     **({"lost":before-row.durability} if type(before) is int and before>=row.durability else {})})
    kit=after_kit186(char,fate200.available_items(char,curse202.state(char),items))
    a=battle["six439"]
    spent=sum(1 for index in battle.get("used",[]) if a["roles"][index]=="supply")
    view={"revision":raw.get("revision",0)+1,"region":pin["region"],
          "hp":max(0,char.hp),"maxHp":char.max_hp,"stamina":char.stamina,"maxStamina":char.max_stamina,
          "hero":combat_appearance(char),"gear":gear,"wraps":spent,
          "bag":bag_projection(edge)}
    if kit is not None:view["heroKit186"]=kit
    if life153.enabled():view["sparks"]=life153.public(raw)["sparks"]
    return view

def settled_retreat(view,edge):
    # The canonical retreat has already removed actual material. Read the
    # remaining bag, expose only observed differences (never a guessed %).
    if view is None:return
    current=bag_projection(edge)
    qty={x["code"]:x["quantity"] for x in current}
    view["lostLoot"]=[{**x,"quantity":x["quantity"]-qty.get(x["code"],0)}
                      for x in view["bag"] if x["quantity"]>qty.get(x["code"],0)]
    view["bag"]=current

def settled_defeat(view,raw):
    if view is None:return
    # Raw pre-defeat bag is never a reward. Only the canonical delivered
    # summary may be carried forward. The life receipt records actual losses.
    view["bag"]=list(raw.get("return_summary",{}).get("loot",[]))
    if life153.enabled():view["sparks"]=life153.public(raw)["sparks"]
