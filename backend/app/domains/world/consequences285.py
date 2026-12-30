"""Specific cross-story recollections. No new state, reward or timer.

The author writes a native conditional choice, never sends a condition via API.
Only committed endings can satisfy a gate.
Unknown gate names deny. No global setting: gated content is admitted by 284.
"""
from copy import deepcopy
from app.domains.world import fate201, fate200, curse202
from app.domains.crafting import cudgel266

HISTORY = {
    "HISTORY288_SEAT_WITNESS": ("ADV_164_01_EXTRA_SEAT", frozenset({"X288_SEAT_WITNESS"})),
    "HISTORY285_REEDS_RESCUE": (
        "ADV_164_10_REEDS", frozenset({"END_164_10_J", "END_164_10_G", "X284_REEDS_SAVE", "X284_REEDS_WITNESS"}),
    ),
    "HISTORY285_FIRE_NAMES": (
        "ADV_164_05_LAST_FIRE", frozenset({"END_164_05_FREE", "END_164_05_SPARK", "X284_FIRE_FREE", "X284_FIRE_TRUTH"}),
    ),
}

def allowed(raw, gate):
    if gate in HISTORY:
        story_id, valid = HISTORY[gate]
        ledger=(raw or {}).get("roadStories164") or {}
        if not isinstance(ledger,dict):return False
        row=ledger.get(story_id) or {}
        if not isinstance(row,dict):return False
        # A partial branch/current flags, projected ending, or old prose are
        # deliberately insufficient. Only completed ending IDs already saved.
        endings=row.get("endings", ())
        return isinstance(endings, (list, tuple)) and any(isinstance(x,str) and x in valid for x in endings)
    return False


def inflict(char, raw, code, *, now=None):
    """Reuse the existing persistent condition clock while preserving working raw.

    survival.advance's working narrative is committed after choose(). Use the
    canonical conditions and synchronize only that key; never overwrite pending
    history/edge mutations from raw. A repeated active curse cannot prolong it.
    """
    prior=char.narrative or {}
    # A previous effect in this same transaction may already have changed raw.
    # No other working raw fields need to be persisted through this helper.
    if raw.get(fate201.CONDITIONS) != prior.get(fate201.CONDITIONS):
        char.narrative={**prior, fate201.CONDITIONS:deepcopy(raw.get(fate201.CONDITIONS) or {})}
    conditions=fate201.condition_state(char,now)
    changed=fate200.inflict(conditions,code)
    if changed:
        fate201.save_condition_state(char,conditions)
        raw[fate201.CONDITIONS]=deepcopy(char.narrative[fate201.CONDITIONS])
    return changed


def voids_item(items):
    return next((i for i in items if cudgel266.enabled() and cudgel266.exact(i)
                 and i.equipped_slot=="MAIN_HAND" and i.durability>0
                 and cudgel266.trait_id(i)=="voids"),None)


def use_voids(char,edge,items,story,choice_key):
    """One real use of an already-named UUID. Native durability and biography."""
    from app.domains.world import expedition, survival
    item=voids_item(items)
    survival.check(item is not None and cudgel266.owned(char,item) and not curse202.no_weapon(char),
                   "Свойство дубины сейчас недоступно")
    context=f"story285:{story['id']}:{choice_key}"
    cudgel266.record_use(char,context,"Осмотр пустоты дубиной",item=item,category="adventure",
                         location=story["region"],outcome="Проверена опора")
    before=item.durability
    expedition.wear([item],char=char,weapon=True,edge=edge)
    cudgel266.record_break(item,before,item.durability,source="Осмотр опоры")
