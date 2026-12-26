"""Small bounded benefits of allocated 201 characteristics in native actions.

No second character model. Before allocation or with the development flag off,
classic formulas are unchanged. Only server-owned Character.skills is read.
No choice names, thresholds, or hidden luck are projected to adventure clients.
"""

# Individual authored actions; do not map every 'DARING' action to strength
# (e.g. blind reaching into bees is not helped by force). Each selected first
# outcome of 042 was inspected; it is the actual favorable outcome.
TRAVEL_SKILLS = {
    "strength": {"OE_01:c1","OE_02:c2","OE_03:c2","OE_04:c1","OE_04:c2",
                 "OE_07:c2","OE_09:c2","RM_06:c1","RM_07:c1","BG_02:c1",
                 "BG_07:c1","AS_02:c1"},
    "dexterity": {"OE_05:c1","OE_09:c1","OE_13:c1","OE_16:c2","RM_01:c2",
                  "RM_03:c1","RM_03:c2","RM_07:c2","RM_09:c1","RM_10:c1","BG_05:c1"},
    "endurance": {"OE_05:c2","RM_06:c2","RM_10:c2","BG_08:c2"},
    "intellect": {"OE_01:c2","OE_03:c1","OE_06:c1","OE_08:c1","OE_13:c2",
                  "OE_15:c1","RM_01:c1","RM_05:c1","BG_01:c1","BG_03:c1",
                  "BG_04:c1","BG_06:c1","AS_01:c2","AS_05:c1","AS_06:c1"},
    "will": {"OE_11:c1","RM_02:c1","RM_02:c2","BG_08:c1","AS_01:c1","AS_03:c1","AS_03:c2"},
    # Only an actual negotiation, not every FOLKSY craft/departure action.
    "charisma": {"AS_04:c1"},
}
BY_ACTION = {key: skill for skill, actions in TRAVEL_SKILLS.items() for key in actions}
assert len(BY_ACTION) == sum(map(len,TRAVEL_SKILLS.values()))


def excess(char, stat, now=None):
    """Effective points above baseline; null or invalid old data is inert.

    This path reads only the stored allocation and version. Fate201.profile
    validates the existing canonical point ledger; no new milestone or XP.
    """
    from app.core.config import settings
    from app.domains.world import fate201, fate199, curse202
    if not settings.enable_fate201 or not (getattr(char,"skills",None) or {}).get(fate201.KEY):
        return 0
    try:
        p = fate201.profile(char)
        value = fate199.BASE + p["allocated"][stat]
        effective = curse202.effective_stat(stat,value,curse202.active_codes(char,now))
    except (fate199.RuleError,KeyError,AttributeError,TypeError):
        return 0
    return max(0, min(fate199.MAX_STAT-fate199.BASE,effective-fate199.BASE))


def travel_bonus(char, event_id, choice_id):
    prefix="PROP_042_EVT_"
    if not isinstance(event_id,str) or not event_id.startswith(prefix):
        return 0.0
    stat=BY_ACTION.get(event_id[len(prefix):]+":"+str(choice_id))
    # +1 percentage point relative weight per allocated effective
    # point, capped at 0.18: probability
    # is still normalized by the authored alternatives, never guaranteed.
    return min(.18, .01*excess(char,stat)) if stat else 0.0


def rest_period(char, now):
    # Existing rate 1/10s. At 9 and 15 effective endurance, 1/9s or 1/8s.
    # Sleepless remains an actual half-rate affliction; fractional time is
    # accumulated by the existing rest_s remainder, not rounded per poll.
    from app.domains.world import curse202
    period=10-min(2,excess(char,"endurance",now)//6)
    return period*(2 if "sleepless" in curse202.active_codes(char,now) else 1)


def craft_bonus(char):
    # +1 per six effective allocated intellect, at most +3 quality points;
    # all material, mastery, tool, catalyst, station and recipe gates remain.
    return min(3,excess(char,"intellect")//6)
