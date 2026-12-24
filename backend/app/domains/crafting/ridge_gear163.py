"""The Ridge's special expedition equipment is not a generic main-hand tool."""

from app.domains.world import grave173, memory175, starosta177, shrine178, leshy179, rune193
from app.models.game import ItemCategory
from fastapi import HTTPException

CLOAK = "ridge_wind_cloak"
SLOT = "CLOAK"
CARRIED_TOOLS = frozenset({"ridge_signal_mallet", "ridge_trail_marker"})
SPECIAL = CARRIED_TOOLS | {CLOAK}
REPAIR = {"bast": 1, "rags": 1}


def public_category(item):
    return ItemCategory.ARMOR if item.template_code == CLOAK else item.category


def equip_slot(item):
    if item.template_code == CLOAK:
        return SLOT
    return None


def protected(item):
    # These are built out of finite, named chapter finds.
    return item.template_code in SPECIAL


def normalize_cloak(item):
    # Never touch identity, quality, durability or existing genetics.
    if item.template_code == CLOAK:
        item.category = ItemCategory.ARMOR


def set_cloak(items, target, equip):
    from app.domains.world.mire063 import CARRY_LIMIT
    if equip and target.durability <= 0:
        raise HTTPException(409, "Сначала почини предмет")
    if target.quantity != 1:
        raise HTTPException(409, "Выбери отдельную накидку")
    occupied = [i for i in items if i.id != target.id and i.equipped_slot == SLOT]
    desired = SLOT if equip else None
    # Wearing from the bag releases one slot. Unequipping or correcting a wrongly
    # slotted cloak must never silently overfill the backpack.
    before = sum(i.quantity > 0 and not i.equipped_slot for i in items)
    after = before + int(desired is None) - int(not target.equipped_slot)
    if equip:
        after += sum(i.quantity > 0 for i in occupied)
    if after > max(before, CARRY_LIMIT):
        raise HTTPException(409, "Освободи место в рюкзаке для снятой вещи")
    normalize_cloak(target)
    if equip:
        for i in occupied:
            normalize_cloak(i)
            i.equipped_slot = None
    target.equipped_slot = desired
    return desired


def clear_misplaced_tools(items, target):
    """Do not allow expedition signal tools to occupy a weapon hand again."""
    from app.domains.world.mire063 import CARRY_LIMIT
    if target.equipped_slot and sum(i.quantity > 0 and not i.equipped_slot for i in items) >= CARRY_LIMIT:
        raise HTTPException(409, "Освободи место в рюкзаке")
    target.equipped_slot = None


def needs_home_conversion(item):
    return (item.template_code == CLOAK and (item.category != ItemCategory.ARMOR or
                item.equipped_slot not in (None, SLOT))) or (
        item.template_code in CARRIED_TOOLS and bool(item.equipped_slot))


def can_convert(char):
    from app.models.game import CharacterStatus
    from app.domains.world import hunt087, mire063, ridge067
    raw = char.narrative or {}
    return char.status == CharacterStatus.IDLE and not raw.get("edge") and not any(
        domain.away(raw) for domain in (hunt087, mire063, ridge067, grave173, memory175, starosta177, shrine178, leshy179, rune193))


def convert_at_home(items):
    """No slot reassignment of another item; defer only when the pack is full."""
    from app.domains.world.mire063 import CARRY_LIMIT
    pack = sum(i.quantity > 0 and not i.equipped_slot for i in items)
    cloak_occupied = any(i.equipped_slot == SLOT for i in items)
    changed = False
    for item in sorted(items, key=lambda i: str(i.id)):
        if not needs_home_conversion(item):
            continue
        if item.template_code == CLOAK:
            if item.category != ItemCategory.ARMOR:
                normalize_cloak(item)
                changed = True
            if item.equipped_slot not in (None, SLOT) and not cloak_occupied:
                item.equipped_slot = SLOT
                cloak_occupied = changed = True
                continue
        if item.equipped_slot and item.equipped_slot != SLOT and pack < CARRY_LIMIT:
            item.equipped_slot = None
            pack += int(item.quantity > 0)
            changed = True
    return changed
