"""Rules are pinned on departure. No migration of active expeditions."""
from app.core.config import settings
from app.domains.world import attributes203

MARK = "balance275"

# Only physical detours, never a refusal to rob, rescue, trade or make a pact.
DETOURS = frozenset("R1A_BW_02 BW_03 R1A_BW_10 R1A_RM_02 R1A_RM_05 R1A_RM_06 R1A_RM_10 AG_02 AG_03 AG_06 AG_09 AG_10 DV_02 DV_10 SM_02 DM_06 DM_08 SIS_01 SIS_04 RR_02 RR_07 TIKH_01 TIKH_05 TIKH_09".split())

# Independently reviewed early physical bypasses; no adjustment to social
# refusals, waiting, free gathering, short rescue paths, or authored chances.
# Values are extra walking effort above the original action.
BYPASSES278 = {
    "EVT_045_R1A_BW_02": ("c4", 12),
    "EVT_045_BW_03": ("c3", 14),
    "EVT_045_R1A_BW_10": ("c3", 12),
    "EVT_045_R1A_RM_02": ("c3", 12),
    "EVT_045_R1A_RM_06": ("c3", 12),
    "EVT_045_R1A_RM_10": ("c3", 14),
}
MARK278 = "balance278"

# Prepared routes with two ordered results (find / failure). Existing D20
# machinery, tools, weather and profession levels, no additional roll or fee.
EXTRA = {
    "EVT_045_"+k: {"c1":v} for k,v in {
        "AG_02":("will","seer",""), "AG_03":("intellect","seer","OFF_HAND"),
        "AG_09":("dexterity","hunter","BELT"), "DV_01":("dexterity","smith","BELT"),
        "DV_03":("intellect","carpenter","BELT"), "DV_09":("strength","carpenter","BODY"),
        "SM_01":("will","seer",""), "SM_02":("dexterity","smith","BELT"),
        "SM_03":("strength","smith","BELT"), "SM_07":("endurance","hunter","BOOTS"),
        "DM_01":("dexterity","hunter","BELT"), "DM_03":("strength","carpenter","BELT"),
        "DM_07":("endurance","carpenter","BOOTS"), "DM_08":("intellect","hunter","BOOTS"),
        "DM_09":("will","hunter","OFF_HAND"), "SIS_01":("will","seer",""),
        "SIS_02":("intellect","seer",""), "SIS_04":("dexterity","hunter",""),
        "SIS_05":("intellect","herbalist",""), "SIS_08":("will","seer",""),
        "SIS_10":("intellect","seer","OFF_HAND"), "RR_01":("endurance","hunter","BOOTS"),
        "RR_02":("strength","carpenter","BELT"), "RR_03":("dexterity","hunter","BOOTS"),
        "RR_10":("endurance","herbalist",""),
    }.items()
}


def pin(char, raw, edge, items):
    if (settings.enable_balance275 and edge.get("roadDifficulty260") and
            edge["mode"] in (1, 2) and raw.get("road_count", 0) >= 2):
        # Starting in sound boots helps with the first mile of each detour.
        boots = any(i.equipped_slot == "BOOTS" and i.durability > 0 for i in items)
        edge[MARK] = dict(count=0, extra=4-int(boots)-int(attributes203.excess(char,"endurance")>=3))
        if settings.enable_balance278:
            edge[MARK278] = dict(relief=int(boots)*2+int(attributes203.excess(char,"endurance")>=3)*2)


def detour(edge, event, choice):
    if MARK not in edge or choice["id"] not in ("c2","c3","c4") or choice.get("required_items"):
        return None
    if (event["id"].removeprefix("EVT_045_").removeprefix("EVT_268_") not in DETOURS or
            choice["id"] != event["choices"][-1]["id"]):
        return None
    results = choice["outcomes"]
    if len(results)!=1 or results[0].get("loot_gain") or results[0].get("injury"):
        return None
    if pilot_detour := extra278(edge,event,choice):
        return max(pilot_detour, edge[MARK]["extra"] if edge[MARK]["count"] else 0)
    return edge[MARK]["extra"] if edge[MARK]["count"] else 0


def extra278(edge,event,choice):
    """Pinned explicit physical bypass, never changed mid-journey."""
    if MARK278 not in edge:
        return 0
    target = BYPASSES278.get(event["id"])
    if not target or target[0] != choice["id"]:
        return 0
    return max(1,target[1]-edge[MARK278]["relief"])


def salvage(edge, choice, outcome, loot, paid):
    if MARK not in edge or not paid or edge[MARK].get("salvaged"):
        return None
    results = choice["outcomes"]
    if len(results)!=2 or results[0] is not outcome or results[1].get("loot_gain"):
        return None
    for key in outcome.get("loot_gain",()):
        material = loot[key]
        if material in {"bast","rags","scrap_metal","dry_branch","wood_chips","rusty_nails","raw_firewood"}:
            edge[MARK]["salvaged"] = True
            return material

# Only exact existing variants, never art, raw labels or just the base weapon.
WEAPONS = {"160_night_hort_club":"blood275","160_leech_spear":"venom275"}


def direction(item):
    from app.domains.crafting import equipment160
    if (item is None or item.equipped_slot!="MAIN_HAND" or item.quantity!=1
            or item.category!="WEAPON" or item.durability<=0):
        return None
    code=(equipment160.metadata(item) or {}).get("id")
    return WEAPONS[code] if code in WEAPONS and equipment160.canonical(code)==item.template_code else None


def equip(state, weapon):
    state.pop("build275",None)
    if settings.enable_equipment160 and (kind:=direction(weapon)):
        state["build275"]={"kind":kind,"weapon":str(weapon.id),"ticks":0,"drained":0,"spent":False}


def impact(build, *, connected, direct, remaining, missing, boss=False):
    """Pure per-turn budget. Caller already capped direct damage at a phase boundary.
    remaining excludes that direct damage and any invulnerable next phase.
    """
    b=dict(build)
    heal=tick=0
    note=""
    if b["kind"]=="blood275" and connected and direct>0 and remaining>0:
        heal=max(0,min(missing,4-b["drained"],2,direct,(direct+4)//5))
        if heal:
            b["drained"]+=heal
            note=f"Чёрный зуб вернул {heal} здоровья."
    elif b["kind"]=="venom275":
        if b["ticks"]:
            b["ticks"]-=1
            tick=min(2 if boss else 5,max(0,remaining))
            if tick:note=f"Яд снял ещё {tick} здоровья у противника."
        elif not b["spent"] and connected and direct>0 and remaining>0:
            b.update(spent=True,ticks=2)
            note="Яд на острие попал в рану."
    return b,heal,tick,note
