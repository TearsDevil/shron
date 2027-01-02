"""Isolated P4 accessory cohort: exact passive native equipment, no fake deck."""
import math
from app.core.game_data import game_data_manager
from app.models.game import ItemCategory, ItemRarity
from app.domains.world import fate200
from . import gear_062, gear631, traits169
from app.domains.crafting import mastery

TEMPLATES={
    "smith_hammer":("BELT",ItemCategory.TOOL),
    "hearth_torch":("OFF_HAND",ItemCategory.TOOL),
    "rawhide_satchel":("BACK",ItemCategory.ARMOR),
    "bark_sign":("NECK",ItemCategory.ARMOR),
}
# Canonical service output only. Unknown extensions are not stripped/deleted.
GENETIC_KEYS={"custom_name","materials","stats","perks","active_skill"}

def quote(i):
    if i is None or i.template_code not in TEMPLATES:return None
    slot,category=TEMPLATES[i.template_code]
    if (i.equipped_slot!=slot or i.category!=category or i.quantity!=1 or i.rarity!=ItemRarity.COMMON
            or fate200.protected(i) or fate200.variant(i)!=i.template_code or traits169.item_code(i)
            or fate200.incantation(i)):return None
    g=i.genetics or {}
    if not isinstance(g,dict) or set(g)-GENETIC_KEYS or g.get("active_skill"):return None
    data=game_data_manager.current
    r=data.recipes_riddles.recipes.get(i.template_code);grade=data.balance.crafting.rarity_tiers["COMMON"]
    if not r or r.equipped_slot!=slot or r.category!=category.value:return None
    if (type(i.quality_score) is not int or not grade.min_q<=i.quality_score<=grade.max_q
            or type(i.durability) is not int or type(i.max_durability) is not int
            or not 0<i.durability<=i.max_durability
            or i.max_durability!=max(8,round(r.base_durability*grade.durability_multiplier))):return None
    base=dict(r.base_stats);stats=mastery.stats(i)
    if not isinstance(stats,dict) or set(stats)!=set(base) or any(type(v) not in (int,float) or not math.isfinite(v) for v in stats.values()):return None
    if "materials" not in g:
        # Exact ordinary legacy recipe (not partial/mismatched source).
        if g.get("perks") or stats!=base:return None
    else:
        materials=[k for k in (r.slots.base,r.slots.binding,r.slots.working_part) if k]
        if g.get("materials")!=materials:return None
        genes=[{"code":k,"modifiers":dict(data.get_perk(k).modifiers)} for k in list(dict.fromkeys(data.get_material(code).gene_perk for code in (r.slots.base,r.slots.working_part,r.slots.binding) if code and data.get_material(code).gene_perk))[:grade.inherited_perks_count]]
        perks=g.get("perks",[])
        if not isinstance(perks,list) or any(not isinstance(p,dict) for p in perks) or [{"code":p.get("code"),"modifiers":p.get("modifiers")} for p in perks]!=genes:return None
        if any((p["code"],set(p["modifiers"])) not in (("plait_grip",{"stamina_cost_mult"}),("splinter_bite",{"melee_damage_pct"})) for p in genes):return None
        for key,v in base.items():
            vals=[round(v*grade.stat_multiplier*j,2) if isinstance(v,float) or v*grade.stat_multiplier*j<10 else round(v*grade.stat_multiplier*j) for j in (.95,1.05)]
            if not min(vals)<=stats[key]<=max(vals):return None
    pin={"uuid":str(i.id),"template":i.template_code,"slot":slot,"category":category.value,
         "quality":i.quality_score,"rarity":i.rarity.value,"durability":i.durability,"maxDurability":i.max_durability}
    pin["fingerprint"]=gear631.digest({**pin,"genetics":g})
    return pin

def native_shape(legacy,pins):
    """Nonprotective shoulder/neck pieces remain in the actual native loadout
    for weight and native traits. Tools are not weapon or armor in 062."""
    if not gear_062.is_versioned(legacy["loadout"]):return False
    kit=legacy["loadout"]
    pieces={r["slot"]:r for r in kit["armor"]}
    for slot,q in pins.items():
        if q["category"]=="ARMOR":
            r=pieces.get(slot)
            if not r or r["code"]!=q["template"] or r["protection"]!=0 or r.get("trait169"):return False
        elif slot in pieces or (kit.get("weapon") or {}).get("code")==q["template"]:return False
    return True

def valid(p):
    pins=p.get("accessories714")
    try:
        if not isinstance(pins,dict) or not 1<=len(pins)<=4:return False
        ids={q["uuid"] for q in pins.values()}
        if len(ids)!=len(pins) or ids & {q["uuid"] for q in p["gear"].values()}:return False
        for slot,q in pins.items():
            if set(q)!={"uuid","template","slot","category","quality","rarity","durability","maxDurability","fingerprint"}:return False
            if q["template"] not in TEMPLATES or TEMPLATES[q["template"]][0]!=slot or q["slot"]!=slot or q["category"]!=TEMPLATES[q["template"]][1].value:return False
            if q["rarity"]!="COMMON" or not 0<q["durability"]<=q["maxDurability"] or len(q["fingerprint"])!=64:return False
        return True
    except (TypeError,KeyError,AttributeError):return False
