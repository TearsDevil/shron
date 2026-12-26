"""Versioned elite field tactics; reuses the established hunt counter rule.
Only the road Lovchiy is changed; existing fights, boss and hunt are untouched.
Every intent is telegraphed, the sequence is pinned on the accepted start.
"""
from . import hunt_tactics_088 as hunt

KEY = "eliteField226"
FOE = "pilot_marsh_hunter"
PATTERNS = (
    ("strike", "brace", "strike", "heavy"),
    ("brace", "strike", "heavy", "strike"),
    ("strike", "heavy", "brace", "strike"),
)

def pin(state, seed):
    if state.get("enemyProfile") != FOE or state.get(hunt.KEY):
        return False
    state[KEY] = int(seed) % len(PATTERNS)
    state["intent"] = PATTERNS[state[KEY]][0]
    return True

def live(state, foe):
    index = state.get(KEY)
    return foe == FOE and type(index) is int and 0 <= index < len(PATTERNS)

def intent(state):
    return PATTERNS[state[KEY]][(state["round"] - 1) % 4]
