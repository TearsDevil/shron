"""Read-only, exact individually adapted prop appearance. Never combat input."""
from app.models.game import ItemCategory

PROPS189 = {
    "209_last_bank_oar": ("ember_brand", "Весло последнего берега", "RARE", "MAIN_HAND", ItemCategory.WEAPON),
    "160_grip_club": ("knotted_cudgel", "Дубина с плотным хватом", "UNCOMMON", "MAIN_HAND", ItemCategory.WEAPON),
    "160_hunter_buckler": ("bark_buckler", "Щиток костяного зацепа", "RARE", "OFF_HAND", ItemCategory.ARMOR),
    "160_leech_spear": ("hunter_spear", "Копьё болотного промысловика", "RARE", "MAIN_HAND", ItemCategory.WEAPON),
    "160_marsh_crusher": ("marsh_crusher", "Костолом тлеющей гати", "EPIC", "MAIN_HAND", ItemCategory.WEAPON),
    "160_boundary_pike": ("polearm_pike", "Рогатина каменной межи", "EPIC", "MAIN_HAND", ItemCategory.WEAPON),
    "160_watch_cleaver": ("iron_cleaver", "Последний караул", "LEGENDARY", "MAIN_HAND", ItemCategory.WEAPON),
}


def prop_variant189(item, slot):
    if not item or item.equipped_slot != slot or item.quantity != 1 or item.durability <= 0 or item.max_durability <= 0:
        return None
    genetics = item.genetics
    if not isinstance(genetics, dict):
        return None
    code = genetics.get("equipment160")
    spec = PROPS189.get(code) if isinstance(code, str) else None
    meta = genetics.get("equipment160Meta")
    if code=="209_last_bank_oar":
        from app.domains.world.relic209 import authentic
        if not authentic(item):return None
    if not spec or not isinstance(meta, dict):
        return None
    base, name, rarity, actual_slot, category = spec
    if (item.template_code, genetics.get("custom_name"), meta.get("rarity"), slot, item.category) != (
            base, name, rarity, actual_slot, category):
        return None
    return code


def project_prop189(piece, items, slot, *, require_name=False):
    """Existing snapshot code and wear remain authoritative; only append an
    optional bounded visual style after checking the actual unique slot.
    """
    if not piece or (piece.get("condition") or 0) <= 0:
        return piece
    rows = [i for i in items if i.equipped_slot == slot and i.quantity > 0]
    if len(rows) != 1:
        return piece
    item = rows[0]
    from app.domains.crafting import held274
    if slot == "MAIN_HAND" and piece.get("code") == "knotted_cudgel" and item.durability > 0 and item.max_durability > 0:
        appearance = getattr(item, "heldAppearance274", None) or held274.appearance(item)
        if appearance in ("base", "bound", "donor"):
            piece = {**piece, "heldAppearance274": appearance}
    variant = prop_variant189(item, slot)
    if not variant or piece.get("code") != PROPS189[variant][0]:
        return piece
    if require_name and piece.get("name") != PROPS189[variant][1]:
        return piece
    return {**piece, "visualVariant189": variant}
