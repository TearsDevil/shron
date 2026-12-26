"""Private 209 tale relic, issued only by an accepted native ending transaction."""
import uuid
from app.models.game import Item, ItemCategory, ItemRarity

CODE = "209_last_bank_oar"
BASE = "ember_brand"
NAME = "Весло последнего берега"
SPELL = "last_bank_oath"
STORY = "ADV_209_FERRY"
ENDING = "END_209_15"
LEDGER = STORY + ":relic:" + CODE
DEBT = "relic209Debt"

def authentic(item):
    g = getattr(item, "genetics", None)
    # Old/malformed metadata is not an authentic relic. Reject it before
    # accessing nested fields, including when a legacy snapshot is rendered.
    if not isinstance(g, dict) or not isinstance(g.get("equipment160Meta"), dict):
        return False
    return (getattr(item,"template_code",None)==BASE
            and g.get("equipment160")==CODE and g.get("custom_name")==NAME
            and (g.get("relic209Binding")==str(item.id) if hasattr(item,"id") else getattr(item,"relic209_verified",False) is True)
            and (g.get("equipment160Meta") or {}).get("rarity")=="RARE"
            and getattr(item,"quantity",0)==1)

def new_item(char):
    from app.domains.world import fate200
    ident=uuid.uuid5(uuid.NAMESPACE_URL, "shron:"+str(char.id)+":"+CODE)
    genetics={"equipment160":CODE,"custom_name":NAME,"relic209Binding":str(ident),
              "equipment160Meta":{"rarity":"RARE","history":"Весло, которым возвращают долг последнему берегу.",
                   "source":"Обратный перевоз","unique":True,"protected":False,
                   "repair_cost":{"dry_branch":3,"ash_dust":2}},
              "stats":{"dmg_min":16,"dmg_max":24,"fire_damage_pct":0},
              "incantation090":{"version":fate200.RULES,"definition_id":SPELL,"binding":str(ident),"rolled_at_operation":LEDGER},
              "active_skill":{"code":SPELL,"name":"Зарок последнего берега","cooldown":3}}
    return Item(id=ident,owner_char_id=char.id,hut_id=char.hut_id,template_code=BASE,
                category=ItemCategory.WEAPON,quantity=1,equipped_slot=None,durability=90,max_durability=90,
                rarity=ItemRarity.FINE,quality_score=75,genetics=genetics)

async def settle(db,char,run,ending,items=None):
    """Call under existing character/run locks. No independent commit or XP.
    A dedicated narrative claim is protected by the same character row lock.
    The XP grant table remains strictly XP-only; immutable UUID and this
    claim persist even if the relic is confiscated/lost."""
    if not ending or ending.get("id")!=ENDING or ending.get("relic209") is not True:
        return None
    if run.get("story")!=STORY and run.get("story_id")!=STORY:
        return None
    raw=dict(char.narrative or {})
    if DEBT in raw:return None
    item=new_item(char)
    # All caller-provided item rows, including custody tombstones, are checked
    # defensively; never recreate a previously issued UUID.
    if items is not None and any(i.id==item.id for i in items):return None
    db.add(item)
    if items is not None:items.append(item)
    raw[DEBT]={"itemId":str(item.id),"status":"owed","story":STORY,"claim":LEDGER}
    char.narrative=raw
    return item

def enforce_equip(target,items,slot):
    """Two-handed item never coexists with an offhand-equipped object.
    Reject with an ordinary inventory message; don't silently overflow bag."""
    from fastapi import HTTPException
    active=[i for i in items if i.quantity>0 and i.id!=target.id]
    if authentic(target) and any(i.equipped_slot=="OFF_HAND" for i in active):
        raise HTTPException(409,"Освободи вторую руку для весла")
    if slot=="OFF_HAND" and any(i.equipped_slot=="MAIN_HAND" and authentic(i) for i in active):
        raise HTTPException(409,"Весло занимает обе руки")
