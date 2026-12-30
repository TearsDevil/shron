"""Presentation-only appearance of a specific cudgel, derived from committed facts.

This deliberately does not consume quality, rarity, XP, trait strength, or
counts of encounters. The same physical item keeps the appearance on breaking.
The two bone-charm images are not mapped to an unearned charm.
"""
from typing import Any


def _real_donors(value: Any, needed: int) -> bool:
    # These are the UUIDs persisted by the existing transactional donor actions;
    # malformed legacy records do not establish a paid adornment.
    from uuid import UUID
    if not isinstance(value, (list, tuple)) or len(value) != needed:
        return False
    if not all(isinstance(x, str) for x in value):
        return False
    try:
        ids = {UUID(x) for x in value}
    except (ValueError, AttributeError):
        return False
    return len(ids) == needed


def appearance267(value: Any) -> str:
    if not isinstance(value, dict):
        return "base"
    # Durable event records survive the bounded display history. No need to
    # infer an upgrade from rarity or the chosen ability/trait's name.
    events = value.get("events")
    if isinstance(events, list):
        for event in events:
            if not isinstance(event, dict):
                continue
            k, ds = event.get("kind"), event.get("donors")
            if ((k == "Именование" and _real_donors(ds, 1)) or
                    (k == "Ремонт" and _real_donors(ds, 2))):
                return "donor"
    repairs = value.get("repairs")
    return "bound" if type(repairs) is int and repairs > 0 else "base"
