"""QA013 proposal. New creation only, no migration of persisted heroes."""
from copy import deepcopy
from app.domains.crafting import mastery

# Keep all four working legacy bonuses; retire dead fields rather than invent
# new effects. Two field practice XP are below the first unlock threshold.
MODIFIERS = {
    "hunter":{"stamina":5,"profession_hunter_xp":2},
    "craftsman":{"crafting":1},
    "wanderer":{"stamina":10},
    "herbalist":{"health":4,"profession_herbalist_xp":2},
    "rogue_guardsman":{"health":5},
    "fisherman":{"stamina":8},
}
MARKER = "originBonuses222"

def public(origins):
    rows=deepcopy(origins)
    for row in rows:
        row["stat_modifiers"] = dict(MODIFIERS[row["id"]])
        # Old metadata asserted unimplemented benefits and penalties.
        row.pop("strengths",None)
        row.pop("weaknesses",None)
    return rows

def grant(char, origin):
    """Called only in the locked native creation branch before customization."""
    if char.customization_completed or (char.appearance or {}).get(MARKER):
        return False
    for key,value in MODIFIERS[origin].items():
        if key=="stamina":
            char.max_stamina += value
            char.stamina += value
        elif key=="health":
            char.max_hp += value
            char.hp += value
        elif key=="crafting":
            skills=dict(char.skills or {})
            old=dict(skills.get("crafting",{"level":1,"exp":0}))
            # The generic craft XP handler recomputes the level from XP.
            # Seed the real threshold for the awarded rank, rather than losing
            # the rank the first time this new hero uses the workbench.
            target=old.get("level",1)+value
            from app.core.game_data import game_data_manager
            minimum=game_data_manager.current.balance.character.min_skill_level
            threshold, floor=50,0
            for _ in range(max(0,target-minimum)):
                floor += threshold
                threshold = int(threshold * 1.25)
            skills["crafting"]={**old,"level":target,"exp":max(old.get("exp",0),floor)}
            char.skills=skills
        elif key.startswith("profession_") and key.endswith("_xp"):
            mastery.train(char,key[len("profession_"):-len("_xp")],value)
    char.appearance={**(char.appearance or {}),MARKER:1}
    return True
