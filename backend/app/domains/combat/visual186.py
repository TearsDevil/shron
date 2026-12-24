"""Read-only combat appearance, not combat gear selection or a saved field."""
from math import isfinite
from app.domains.combat import gear_062
from app.domains.world.visual182 import world_kit182
from app.models.game import ItemCategory
from app.domains.world.visual189 import project_prop189


def combat_kit186(char, items, recorded_id, condition, *, percent=False):
    """Exact accepted rig and fitted physical equipment.

    The tracked native weapon must remain uniquely identifiable. Do not
    guess from an old inventory snapshot, especially at a resumed checkpoint.
    For unsupported weapons retain their real code so a rig cannot fake a
    successful bare-hand contact. Neither this kit nor its percentages affect
    combat. The existing renderKit and loadout remain unchanged.
    """
    items = tuple(items)
    kit = world_kit182(char, items)
    if kit is None:
        return None
    hand = [i for i in items if i.equipped_slot == "MAIN_HAND" and i.quantity > 0]
    actual = [i for i in hand if i.category == ItemCategory.WEAPON]
    if len(hand) > 1:
        return None
    if recorded_id:
        row = actual[0] if len(actual) == 1 and str(actual[0].id) == recorded_id else None
        if row is None:
            return None
        if type(condition) not in (int, float) or not isfinite(condition):
            return None
        kit["weapon"] = {"code": row.template_code, "condition": min(max(0, int(condition)) if percent else 100 * max(0, int(condition)) // max(1, row.max_durability), gear_062.condition(row))}
        kit["weapon"] = project_prop189(kit["weapon"], items, "MAIN_HAND")
    elif actual or (condition or 0) > 0:
        return None
    # Hand tools belong to peaceful contexts only.
    kit.pop("wardrobeProps", None)
    return kit


def after_kit186(char, items):
    """Authoritative terminal presentation; no old broken layer remains fitted."""
    kit = world_kit182(char, items)
    if kit is not None:
        kit.pop("wardrobeProps", None)
    return kit
