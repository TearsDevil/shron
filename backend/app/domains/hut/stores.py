"""Shared firewood. Called under hut and character row locks."""
from datetime import datetime, timedelta, timezone

from app.domains.hut.hearth import COST
from app.models.game import ItemCategory

MSK = timezone(timedelta(hours=3))


def allowance(flags, stock, char, now=None):
    today = (now or datetime.now(MSK)).date().isoformat()
    reserve = COST + 1
    remaining = max(0, stock.get("dry_branch", 0) - reserve)
    narrative = char.narrative or {}
    if (char.status.value != "IDLE" or char.room_location != "izba"
            or narrative.get("room", "izba") != "izba" or narrative.get("edge")):
        reason = "Сначала вернись в избу и закончи дела"
    elif flags.get("issued053", {}).get(str(char.id)) == today:
        reason = "Сегодня уже получил. Новая выдача после полуночи по Москве"
    elif not remaining:
        reason = "Остался только запас для печи и двери"
    else:
        reason = ""
    return dict(reserve=reserve, available=remaining, reason=reason, day=today)



def depositable(item):
    """Only unbound materials; the communal stock does not preserve item identity."""
    return (
        item.category == ItemCategory.RESOURCE and item.quantity > 0
        and not item.equipped_slot
        and not (item.genetics or {}).get("huntTrophy")
        and not (item.genetics or {}).get("custom_name")
    )


def bulk_deposit_totals(items):
    totals = {}
    for item in items:
        if depositable(item):
            totals[item.template_code] = totals.get(item.template_code, 0) + item.quantity
    return totals
