"""P4 local contract: native paid Mire spells and supported real curse/trait effects.

No ambient spell reducer and no extra classic response. All mutations happen
inside the existing revision-checked Mire transaction, with exact UUID rows.
"""
from copy import deepcopy
from types import SimpleNamespace
from app.core.config import settings
from app.models.game import ItemCategory
from app.domains.crafting import cudgel266
from app.domains.world import curse202, fate200, fate201
from . import gear631, gear663, fate202_mire_magic as native_magic, fate201_magic

MAGIC={"ash_edge","knot_guard"}
CURSES={"rust_breath","cold_blood","sleepless","ash_thirst"}
TRAITS={"long_service"}

def _copy_row(item,genetics,durability=None):
    return SimpleNamespace(id=item.id,owner_char_id=item.owner_char_id,hut_id=item.hut_id,
        template_code=item.template_code,category=item.category,quantity=item.quantity,
        equipped_slot=item.equipped_slot,rarity=item.rarity,quality_score=item.quality_score,
        durability=item.durability if durability is None else durability,max_durability=item.max_durability,
        genetics=genetics)

def admitted_codes(char,items):
    run=fate201.condition_state(char)
    actual=fate200.calculation_codes(char,run,items)
    if actual!=set(run["curses"]) or actual-CURSES:return None
    return actual

def quote_item(item):
    """Canonical base quotation plus only the known accepted UUID extension.

    Strip extensions only on a temporary read-only quote object, never from
    the real item's genetics. The actual native trait stat reader supplies
    the differential once, and full identity proof is in the fingerprint.
    """
    if item is None:return None
    g=deepcopy(item.genetics or {})
    hist=g.get(cudgel266.META,{})
    if not isinstance(hist,dict) or not isinstance(hist.get("journey443",{}),dict) or hist.get("journey443",{}).get("discovered"):return None
    trait=cudgel266.trait_id(item)
    if hist.get("trait") and not trait:return None
    if trait:
        origin=hist.get("traitOrigin")
        if trait not in TRAITS or not isinstance(origin,dict) or origin.get("property")!=trait or origin.get("type") not in ("catalyst","donor"):return None
    spell=fate200.incantation(item)
    if spell not in MAGIC and (spell or g.get("active_skill")):return None
    if spell and item.category!=ItemCategory.WEAPON:return None
    if spell is None and not trait:return gear631.quote(item)
    proof={"trait":trait,"traitOrigin":hist.get("traitOrigin") if trait else None,
           "seal":g.get("incantation090") if spell else None,"active":g.get("active_skill") if spell else None}
    g.pop("active_skill",None);g.pop("incantation090",None)
    if trait:g.pop(cudgel266.META,None)
    q=gear631.quote(_copy_row(item,g))
    if q is None:return None
    # Named long_service is the native loadout wear trait; it is not an
    # attack bonus and no additional card-level discount is invented.
    q["fingerprint"]=gear631.digest({"base":q["fingerprint"],"proof":proof})
    return q

def profile(char,items):
    if not settings.enable_card663_release:return None
    rows={}
    for i in items:
        q=quote_item(i)
        if q is None:return None
        role=gear631.TEMPLATES[i.template_code][0]
        if role in rows or (role!="weapon" and (q["attackActual"] or q["attackBase"])):return None
        rows[role]=q
    return {"contract":gear663.VERSION,"rows":rows,
            "armorWear":next((i.durability for i in items if i.equipped_slot=="BODY"),0),"supplyQuotes":{}}

def plan(b,weapon):
    """Mark physical card slots without consulting the random hand/deck.

    Ash edge explicitly attaches to one existing weapon heavy index. Knot
    guard normally casts passively on guard; display the exact paid variant on
    existing body/armor parries during an incoming strike, no surprise debit.
    """
    spell=fate200.incantation(weapon)
    if not spell:return None
    from . import cards389 as e
    a=b["six439"]
    slots=[i for i,(code,role) in enumerate(zip(b["cards"],a["roles"]))
           if ((spell=="ash_edge" and role=="weapon" and code in e.HEAVY)
               or (spell=="knot_guard" and role in ("body","armor") and code=="parry"))]
    if not slots:return None
    return {"code":spell,"uuid":str(weapon.id),"slots":slots[:1] if spell=="ash_edge" else slots}

def refresh(p,legacy,char,items,gear_rows):
    """Native current condition state, once, read-only for previews."""
    from . import cards391_stats
    pre=native_magic.effective(char,legacy,items,gear_rows)
    codes=set(pre.get("curse202",()))
    if codes-CURSES: # a previously unsupported external change cannot be silently simulated
        return None
    mods=p["battle"]["mods"]
    # Card cold path already invokes native combat_damage, and physical rust
    # is charged by wear222 / native armor hit. Never charge both engines.
    mods["cold"]=int("cold_blood" in codes)
    mods["rust"]=0
    info=cards391_stats.derive(char)[1]
    p["battle"]["conditions"]=info+(["Силы восстанавливаются медленнее."] if "sleepless" in codes else [])
    return pre

def spell_quote(p,legacy,char,items,idx):
    magic=p["magic714"]
    if not magic or idx not in magic["slots"] or p["gear"]["weapon"]["units"]<=0:return None
    from . import cards389 as e
    cid=e.code(p["battle"],idx)
    if magic["code"]=="knot_guard" and (cid!="parry" or p["battle"]["intent"] not in ("strike","heavy")):return None
    if magic["code"]=="ash_edge" and cid not in e.HEAVY:return None
    run=fate201.condition_state(char)
    q=native_magic.quote(char,run,items,legacy)
    if not q or q[0]!=magic["code"]:return None
    code,spec,action,wear,total=q
    if legacy.get("weaponItemId")!=magic["uuid"]:return None
    return {"code":code,"uuid":magic["uuid"],"name":spec["name"],"hp":spec["hp"],
            "surcharge":spec["stamina"],"wear":wear,"cost":total,"price":dict(spec["price"]),"nativeAction":action}

async def debit(db,char,raw,p,items,quote):
    """One native payment, no action/answer; verify actual costs in transaction."""
    run=fate201.condition_state(char)
    weapon=fate200.actual_weapon(char,run,items)
    if not weapon or str(weapon.id)!=quote["uuid"]:raise ValueError("Источник наговора изменился")
    before_hp=char.hp;before_stamina=char.stamina;before_wear=weapon.durability
    qty={str(i.id):i.quantity for i in items};observed=[]
    fate200.apply_magic(char,run,items,quote["code"],observed,fate201.secret())
    if (before_hp-char.hp,before_stamina-char.stamina,before_wear-weapon.durability)!=(quote["hp"],quote["surcharge"],quote["wear"]):
        raise ValueError("Цена наговора изменилась")
    spent=[]
    for item in items:
        delta=qty[str(item.id)]-item.quantity
        if delta:
            if item.template_code not in quote["price"]:raise ValueError("Неверный расход")
            spent.append({"uuid":str(item.id),"code":item.template_code,"quantity":delta})
            if not item.quantity:await db.delete(item)
    if {code:sum(i["quantity"] for i in spent if i["code"]==code) for code in quote["price"]}!=quote["price"]:
        raise ValueError("Расход наговора не совпал")
    fate201.save_condition_state(char,run)
    raw[fate201.CONDITIONS]=deepcopy(char.narrative[fate201.CONDITIONS])
    return {"code":quote["code"],"weaponUUID":quote["uuid"],"materials":spent,
            "hpCost":quote["hp"],"staminaSurcharge":quote["surcharge"],"extraWear":quote["wear"],
            "nativeAction":quote["nativeAction"],"observed":observed}
