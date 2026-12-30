"""Opt-in supply pouch for new long routes only. Native UUIDs, no second inventory.

Home selection pins a physical list for the route. Unselected rows remain at
home; nothing is deleted on departure. Return, legacy saves and tutorial
routes never require supplies. A broken bag reduces next departure capacity.
"""
from app.core.config import settings
from app.models.game import ItemCategory
from app.domains.world import first_evening224

KEY = "pack261"
HOME = "packSelection261"
BASE_CODES = frozenset({"field_wrap","tonic","antivenom","trail_ration","dried_catch"})
EXTRA_CODES = frozenset({"bell277","steam277","splint261","salve261","rope261","ritual_salt261","smoke261","clean_water261"})


def eligible(item):
    # The native treatment resolver owns the precise allowed codes.
    return (item.template_code in BASE_CODES | EXTRA_CODES and item.category==ItemCategory.CONSUMABLE and item.quantity==1
            and not item.equipped_slot and not (item.genetics or {}).get("protected"))


def capacities(items):
    bag = any(i.template_code=="rawhide_satchel" and i.category==ItemCategory.ARMOR
              and i.equipped_slot=="BACK" and i.durability>0 and i.quantity==1 for i in items)
    return (9 if bag else 6, 27 if bag else 12)


def catalogue(items):
    return sorted((i for i in items if eligible(i)),key=lambda i:str(i.id))


def selection(raw,items):
    capacity,_=capacities(items)
    catalog=catalogue(items)
    codes={str(i.id) for i in catalog}
    if HOME in raw:
        return [uid for uid in dict.fromkeys(raw[HOME]) if uid in codes][:capacity]
    return [str(i.id) for i in catalog[:capacity]]


def choose(raw,items,ids):
    capacity,_=capacities(items)
    ids=list(ids)
    if len(set(ids))!=len(ids) or len(ids)>capacity or not set(ids)<={str(i.id) for i in catalogue(items)}:
        raise ValueError("Проверь выбранные припасы и вместимость сумы.")
    raw[HOME]=ids


def selection_enabled():return bool(settings.enable_pack261 or settings.enable_tikhovodie268)

def pin(raw,edge,items,char,*,force_city=False):
    if (not settings.enable_pack261 and not force_city) or char is None or first_evening224.active_tutorial(char):
        return
    capacity,max_load=capacities(items)
    edge[KEY]={"ids":selection(raw,items),"capacity":capacity,"maxLoad":max_load}


def available(edge,item):
    return (KEY not in edge or item.category!=ItemCategory.CONSUMABLE
            or (str(item.id) in edge[KEY]["ids"] and eligible(item)))


def items_available(edge,items):
    return [i for i in items if available(edge,i)]


def refresh(edge,items):
    if KEY in edge:
        mark=edge[KEY]
        mark["ids"]=[uid for uid in mark["ids"] if any(str(i.id)==uid and eligible(i) for i in items)]


def public(edge):
    if KEY not in edge:return None
    mark=edge[KEY]
    used=len(mark["ids"])
    # Prototype burden unit, not fabricated kilograms. Only selected physical
    # travel supplies and this expedition's ordinary loot; not home holdings.
    load=used+sum(max(0,int(i["qty"])) for i in edge.get("bag",{}).values()
                  if i.get("category")=="RESOURCE" and not i.get("storyReward"))
    return dict(capacity=mark["capacity"],used=used,remaining=mark["capacity"]-used,
                load=load,maxLoad=mark["maxLoad"],overloaded=load>mark["maxLoad"])


def effort(edge):
    state=public(edge)
    return int(bool(state and state["overloaded"]))
