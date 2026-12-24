"""Read-only, bounded presentation of equipped items for the shared hero rig.

No bag, item IDs, quality, genetics, coordinates or changes to the game kit.
Use the same physical slot vocabulary as the wardrobe and base rig. This is
never input to combat, crafting, movement or persisted narrative.
"""
from types import SimpleNamespace

from app.domains.combat.appearance_120 import combat_appearance, visual_accessories179d
from app.models.game import ItemCategory

RIGS = frozenset({"preset_m_wanderer_0", "preset_f_scout_0",
                  "preset_m_hunter_0", "preset_f_fisher_0", "preset_f_herbalist_0",
                  "preset_m_guardsman_0", "preset_m_fisherman_0",
                  "preset_f_craftsman_0", "preset_f_leatherworker_0"})
WEAPONS = frozenset({"knotted_cudgel", "spiked_club", "iron_cleaver",
                     "marsh_crusher", "hunter_spear", "polearm_pike", "ember_brand"})
HAND_TOOLS = {
    "MAIN_HAND": frozenset({"bone_fishing_rod", "iron_pick_axe"}),
    "OFF_HAND": frozenset({"hearth_torch"}),
}
GARMENTS = {
    "BODY": {"hide_coat": "Куртка ходока"},
    "BOOTS": {"bast_lapti": "Крепкие онучи и лапти", "marsh_boots": "Болотные сапоги"},
}


def _slot(slot):
    return "BOOTS" if slot == "FEET" else slot


def _occupied(items, slot):
    rows = [item for item in items if item.quantity > 0 and _slot(item.equipped_slot) == slot]
    if len(rows) != 1:
        return None
    item = rows[0]
    if item.quantity != 1 or item.max_durability <= 0 or item.durability <= 0:
        return None
    return item


def _piece(item, name=None):
    return {
        "code": item.template_code,
        "condition": max(1, min(100, int(100 * item.durability / item.max_durability))),
        **({"name": name, "slot": item.equipped_slot} if name is not None else {}),
    }


def world_kit182(char, items, *, public=False):
    """Return a kit only for an exact authenticated saved appearance.

    Occupied-but-broken/wrong/duplicate slots suppress visuals. A rare variant
    of a garment must not silently inherit the ordinary garment's overlay.
    Equipped weapon variants already share their canonical base art. Public
    observers get a positive marker, never the exact durability percentage.
    """
    if combat_appearance(char).get("preset") not in RIGS:
        return None
    items = tuple(items)
    main = _occupied(items, "MAIN_HAND")
    off = _occupied(items, "OFF_HAND")
    weapon = (_piece(main) if main and main.category == ItemCategory.WEAPON
              and main.template_code in WEAPONS else None)
    shield = (_piece(off) if off and off.category == ItemCategory.ARMOR
              and off.template_code == "bark_buckler" else None)
    tools = {}
    for hand, slot, item in (("main", "MAIN_HAND", main), ("off", "OFF_HAND", off)):
        if item and item.category == ItemCategory.TOOL and item.template_code in HAND_TOOLS[slot]:
            tools[hand] = _piece(item)

    armor = []
    for slot, names in GARMENTS.items():
        item = _occupied(items, slot)
        if not item or item.category != ItemCategory.ARMOR or item.template_code not in names:
            continue
        name = names[item.template_code]
        genetics = item.genetics
        if (not isinstance(genetics, dict) or genetics.get("equipment160") or
                genetics.get("custom_name") not in (None, "", name) or
                (genetics.get("custom_name") or genetics.get("name") or item.template_code)
                not in (name, item.template_code)):
            continue
        armor.append(_piece(item, name))

    # The established inventory presentation treats a legacy CLOAK as armor,
    # even when an old row still has TOOL category. Normalize only this local
    # visual DTO, never the item row. An incorrectly occupied hand stays absent.
    visual_rows = [SimpleNamespace(
        template_code=item.template_code, equipped_slot=item.equipped_slot,
        category=ItemCategory.ARMOR, quantity=item.quantity,
        durability=item.durability, max_durability=item.max_durability,
        genetics=item.genetics,
    ) if item.template_code == "ridge_wind_cloak" and item.equipped_slot == "CLOAK"
          and item.category == ItemCategory.TOOL else item for item in items]
    accessories = []
    for piece in visual_accessories179d(visual_rows):
        row = _occupied(visual_rows, piece["slot"])
        if not row:
            continue
        displayed = row.genetics.get("custom_name") or row.genetics.get("name") or row.template_code
        if displayed in (piece["name"], row.template_code):
            accessories.append(piece)

    if public:
        for piece in [weapon, shield, *armor, *accessories, *tools.values()]:
            if piece is not None:
                piece["condition"] = 1

    return {"weapon": weapon, "shield": shield, "armor": armor,
            "visualAccessories": accessories,
            **({"wardrobeProps": tools} if tools else {})}
