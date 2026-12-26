"""QA022: exact units pinned only for newly started ordinary solo Mire."""
from app.domains.combat import enemies_063, gear_062

KEY = "weaponUnits222"
CREDIT = "wearCredit222"
HIT = "weaponContact222"
def percent(units, cap):
    return max(1,min(100,100*units//max(1,cap))) if units>0 else 0

def pin(state,row):
    if (row is not None and row.durability>0 and state.get("rules")==62
            and state.get("enemyProfile") in enemies_063.PROFILES
            and gear_062.is_versioned(state["loadout"])
            and state["loadout"].get("weaponMaxDurability")==row.max_durability
            and state["condition"].get("weapon")==gear_062.condition(row)):
        state[KEY]=row.durability
        credit=(row.genetics or {}).get(CREDIT,0)
        state[CREDIT]=credit if type(credit) is int and 0<=credit<100 else 0
        state["condition"]["weapon"]=percent(row.durability,row.max_durability)
    return state

def reconcile(state, row, same):
    if KEY not in state:return
    cap=state["loadout"]["weaponMaxDurability"]
    current=row.durability if row is not None and same and row.max_durability==cap else 0
    state[KEY]=max(0,min(state[KEY],current))
    if not same:state[CREDIT]=0
    state["condition"]["weapon"]=percent(state[KEY],cap)

def charge(state,action):
    before=state[KEY]
    if before<=0:return before,before
    base=2 if action=="heavy" else 1
    # Accumulate discount hundredths per physical item. At small base
    # costs a per-hit rounded discount would silently disable whetstone
    # benefits (20% of 1 or 2 rounds to zero). Rust remains an extra unit.
    reduction=gear_062.trait(state["loadout"],state["condition"],"wear_reduction_pct")
    saved,credit=divmod(state.get(CREDIT,0)+base*reduction,100)
    state[CREDIT]=credit
    state[HIT]=True
    amount=base-saved+int("rust_breath" in state.get("curse202",()))
    state[KEY]=max(0,before-amount)
    state["condition"]["weapon"]=percent(state[KEY],state["loadout"]["weaponMaxDurability"])
    return before,state[KEY]
