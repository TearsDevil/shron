"""Recovery between captive episodes, using the native rest clock.

Only an authenticated, revision-locked continuation invokes this. The reader,
active stage, item custody, currency, sparks and historical receipt are untouched.
"""
from copy import deepcopy


def captive_rest(char, previous, now):
    """Apply elapsed time, not one reward per request or stage.

    Prison is not a warm hearth: it permits recovery to one half of the usual
    HP and stamina caps (never reduces a healthier captive). Preserve native
    time/remainders, recovery timer and curse rules. A new stage/operation
    cannot manufacture time. No food, resources, weapons, claims or XP.
    """
    if not previous or previous.get('stage') or previous.get('captivity') != 'held':
        return []
    raw = deepcopy(char.narrative or {})
    since = raw.get('rest')
    if type(since) not in (int, float) or since >= now:
        return []
    from app.domains.world import survival
    old_hp, old_stamina=char.hp,char.stamina
    survival.rest(char,raw,now)
    cap_hp,cap_stamina=max(old_hp,char.max_hp//2),max(old_stamina,char.max_stamina//2)
    char.hp=min(char.hp,cap_hp);char.stamina=min(char.stamina,cap_stamina)
    if char.hp>=cap_hp:raw['rest_h']=0
    if char.stamina>=cap_stamina:raw['rest_s']=0
    # No stock/hearth bonus and no change of resident/expedition status here.
    char.narrative=raw
    changes=[]
    for label,before,after in [('Здоровье',old_hp,char.hp),('Силы',old_stamina,char.stamina)]:
        if after>before:changes.append({'label':label,'text':f'+{after-before}'})
    return changes


def carried_wounds(char, previous, now):
    """Do not preserve a stale tale injury indefinitely after native healing.

    Genuine active captivity, low HP, poison, spirit, recovery and heavy wounds
    retain their previous outcome as before. Full native home healing clears
    only the new tale's residual numeric injury, not history/custody or curses.
    """
    wounds=previous.get('wounds',0)
    if not wounds or previous.get('captivity')=='held' or previous.get('stage'):
        return wounds
    from app.domains.world import sparks153
    raw=char.narrative or {}
    life=sparks153.public(raw,now=now)
    if (char.hp>=char.max_hp and not raw.get('poison') and not life.get('spirit')
            and not life.get('heavyWoundUntil') and (raw.get('recover_until',0) or 0)<=now):
        return 0
    return wounds
