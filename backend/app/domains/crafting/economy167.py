"""Shared read/write economy rules. No new item types or saved revisions."""
from app.models.game import ItemCategory

GEAR = {ItemCategory.WEAPON, ItemCategory.ARMOR, ItemCategory.TOOL}


def repair_quote(item, cfg):
    """Quote full restoration from *current* wear, capped by original tariff.

    Round total required units up once, not separately per ingredient. Ordinary
    non-scrap material comes first; deep repairs retain the original mixture.
    A nearly intact item still costs at least one unit. No free repair/reset.
    """
    from . import equipment160, ridge_gear163
    if item.category not in GEAR or item.quantity <= 0 or item.max_durability <= 0 or item.durability >= item.max_durability:
        return {}
    from . import cudgel266
    if cudgel266.enabled() and cudgel266.named(item):
        return {cudgel266.PART: 2, **cudgel266.REPAIR}
    recipe = cfg.recipes_riddles.recipes.get(item.template_code)
    full = dict(ridge_gear163.REPAIR) if item.template_code == ridge_gear163.CLOAK else (
        equipment160.repair_cost(item, recipe) if recipe and recipe.repair_cost else {})
    if not full:
        return {}
    # Historic gear stacks are kept repairable at their previous tariff;
    # the new wear discount applies to independent physical pieces only.
    if item.quantity != 1:
        return full
    total = sum(full.values())
    missing = item.max_durability - max(0, item.durability)
    units = min(total, max(1, (total * missing + item.max_durability - 1) // item.max_durability))
    def priority(code):
        mat = cfg.get_material(code)
        return (bool(mat and mat.is_scrap), mat.tier_value if mat else 999, code)
    out = {}
    for code in sorted(full, key=priority):
        qty = min(units, full[code])
        if qty:
            out[code] = qty
            units -= qty
    return out


def salvage_policy(item):
    """Finite/story artefacts never dismantled; valuable repeatable gear needs opt-in."""
    from . import equipment160, ridge_gear163
    raw = item.genetics or {}
    from . import cudgel266
    if cudgel266.named(item):
        return "protected"
    if (equipment160.is_protected(item) or ridge_gear163.protected(item)
            or raw.get("unique") or raw.get("storyReward") or raw.get("questReward")):
        return "protected"
    if equipment160.display(item) in {"RARE", "EPIC", "LEGENDARY", "MYTHIC", "RELIC"}:
        return "valuable"
    # Even a plain weapon can have a legitimately bound rare incantation.
    # Use existing confirmation path, never alter its repair/yield economics.
    from app.domains.world import fate200
    if fate200.incantation(item):
        return "valuable"
    return "ordinary"
