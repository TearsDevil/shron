"""Shared firewood. Called under hut and character row locks."""
from datetime import datetime, timedelta, timezone

from app.domains.hut.hearth import COST
from app.models.game import ItemCategory

MSK = timezone(timedelta(hours=3))


def allowance(flags, stock, char, now=None):
    today = (now or datetime.now(MSK)).date().isoformat()
    from app.core.config import settings
    alternative = settings.enable_wood226 and (stock.get("raw_firewood", 0) >= 1 or stock.get("wood_chips", 0) >= 3)
    reserve = 1 if alternative else COST + 1
    remaining = max(0, stock.get("dry_branch", 0) - reserve)
    narrative = char.narrative or {}
    from app.domains.world import floor172, floor174, floor176
    at_lower_chest = (floor172.enabled() and floor172.entitlement(narrative) and
                      char.room_location==floor172.ROOM and floor172.current_room(char)==floor172.ROOM
                      and floor172.idle(char) and floor172.at(char,"wp_chest"))
    if not (at_lower_chest or floor174.chest_access(char) or floor176.chest_access(char)) and (char.status.value != "IDLE" or char.room_location != "izba"
            or narrative.get("room", "izba") != "izba" or narrative.get("edge")):
        reason = "Сначала вернись в избу и закончи дела"
    elif flags.get("issued053", {}).get(str(char.id)) == today:
        reason = "Сегодняшняя выдача уже получена. Новая выдача после полуночи по Москве"
    elif not remaining:
        reason = "Остался только запас для печи и двери"
    else:
        reason = ""
    return dict(reserve=reserve, available=remaining, reason=reason, day=today)



# These labels are emitted by existing live drop tables, not custom item names.
# Old build used different labels for several materials; floor resources also
# predate the crafting material catalog. Do not include unique quest finds.
LEGACY_LABELS = {
    "bast": {"Лыко"},
    "eternal_ember": {"Уголь вечного горна"},
    "scrap_metal": {"Кованый лом"},
    "marsh_ore": {"Болотная руда"},
    "marsh_slime": {"Болотная слизь"},
    "rune_key": {"Рунный ключ"},
    "ancient_heartwood": {"Сердцевина древня"},
    "glowing_moss": {"Светящийся мох"},
    "mavka_tear": {"Слеза Мавки"},
    "plakun_dew": {"Роса плакун-травы"},
}


def depositable(item):
    """Ordinary named stacks may be deposited; bound/customized items may not.

    Normal grants set genetics.custom_name to their display label. That alone
    is not personalization. The hut stock loses all other item data, so only
    accept the known material label (or old nameless stacks).
    """
    if item.category != ItemCategory.RESOURCE or item.quantity <= 0 or item.equipped_slot:
        return False
    from app.core.game_data import game_data_manager
    material = game_data_manager.current.get_material(item.template_code)
    allowed = LEGACY_LABELS.get(item.template_code, set())
    if not material and not allowed:
        return False
    names = {item.template_code, *allowed}
    if material:
        names.add(material.name)
    genetics = item.genetics or {}
    label = genetics.get("custom_name")
    return not (genetics.keys() - {"custom_name"}) and (
        not label or (isinstance(label, str) and label in names)
    )


def bulk_deposit_totals(items):
    totals = {}
    for item in items:
        if depositable(item):
            totals[item.template_code] = totals.get(item.template_code, 0) + item.quantity
    return totals
