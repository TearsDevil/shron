"""Presentation-only enum derived from real equipped/owned instance; never game input."""
from app.core.config import settings
from app.domains.crafting import cudgel266,art267


def appearance(item, value=None):
    if not settings.enable_equip274_visual or not cudgel266.enabled() or not cudgel266.exact(item):
        return None
    genetics=getattr(item,'genetics',None)
    if not isinstance(genetics,dict) or genetics.get('equipment160'):
        # Existing exact named rarity variants have their own prop, do not alias.
        return None
    return art267.appearance267(value if value is not None else genetics.get(cudgel266.META))
