"""Bounded XP paid from authoritative accepted native outcomes, never GETs.

The caller already owns the character row lock. All ledger writes use the
existing atomic 201 grant transaction; no independent commits. XP rates are
server-selected only, not client parameters. Identity is a catalogue key, not
an item UUID, operation UUID, other player's identity, or user-supplied prose.
"""
from app.core.config import settings
from app.domains.world import fate201 as f
from sqlalchemy import text

# First achievement / ordinary successful repeat per two-calendar-day game day.
# Distinct first achievements finite; all repeat bonuses share a category/day
# ceiling, independent of how many targets, recipes or alternate routes exist.
# No reward/loot/price/probability changes.
SOURCES = {
    "chapter": (100, 0), "room": (45, 0), "region": (35, 10),
    "craft": (12, 0), "craft_rare": (20, 0), "craft_mythic": (35, 0),
    "enemy": (18, 8), "boss": (85, 0), "hunt": (25, 16),
    "adventure": (70, 5), "coop": (55, 5), "rescue": (30, 0),
    "rare": (18, 0), "cleanse": (30, 0), "expedition": (12, 10),
}
RATES={"slow": (65,100), "moderate": (100,100), "intensive": (150,100)}


def game_day(now=None):
    from app.domains.hut.service import compute_msk_cycle
    return compute_msk_cycle(now)[1]


def amount(n, *, mode=None):
    mul,div=RATES[mode or settings.fate203_progression]
    return max(1,(n*mul+div//2)//div) if n else 0


async def claim(db,char,key,n):
    # Never repay a grant at a larger experimental rate if operators eventually
    # change the profile. A paid key stays paid. All queries under actor lock.
    if n<=0:return 0
    existing=await db.scalar(text("SELECT amount FROM public.shron_fate201_grant WHERE character_id=:c AND grant_key=:k FOR UPDATE"),dict(c=char.id,k=key))
    if existing is not None:return 0
    return await f.grant_once(db,char,key,n)


async def award(db,char,kind,identity,*,quality="full",day=None):
    if not f.enabled():return 0
    if ((getattr(char,"skills",None) or {}).get(f.KEY) or {}).get("xp",0)>=f.base.MAX_XP:return 0
    if kind not in SOURCES or not isinstance(identity,str) or not identity or len(identity)>160:
        raise ValueError("Invalid native XP source")
    if quality not in {"full","partial"}:raise ValueError("Invalid native XP quality")
    first,repeat=SOURCES[kind]
    key=f"203:{kind}:{identity}"
    # Partial narrative success earns half. A later full ending earns the other
    # half once, without re-paying the first portion (even if tempo changes).
    if kind in {"adventure","coop"}:
        xp=await claim(db,char,key+":base",amount(first//2))
        if quality=="full":xp+=await claim(db,char,key+":full",amount(first-first//2))
    elif quality=="partial":
        raise ValueError("Partial XP not supported for this source")
    else:
        xp=await claim(db,char,key,amount(first))
    if repeat:
        # One paid repeat bucket per category/game day, not one per encounter.
        # Initial achievements also occupy the bucket, so replays don't create
        # a new repeat award even when no event id is carried by legacy callers.
        stamp=game_day() if day is None else day
        if type(stamp) is not int or stamp<1:raise ValueError("Invalid game day")
        xp+=await claim(db,char,f"203:repeat:{kind}:{stamp}",amount(repeat))
    return xp


def road_quality(ending):
    if ending.get("id") in ROAD_ZERO:return None
    kind=ending.get("outcome_type")
    if kind in {"good","jackpot","jackpot_max"}:return "full"
    if kind in {"bittersweet","trade"}:return "partial"
    return None


async def craft(db,char,recipe,rarity=None):
    if not f.enabled(): return 0
    xp=await award(db,char,"craft",recipe)
    code=getattr(rarity,"value",rarity)
    if code in {"RARE","EPIC","LEGENDARY","MYTHIC","RELIC","ENCHANTED"}:
        xp+=await award(db,char,"craft_rare",recipe)
    if code=="MYTHIC":xp+=await award(db,char,"craft_mythic",recipe)
    return xp

# Co-op content has no outcome-type field. This conservative author-side
# whitelist was reviewed against actual ending text, not order, button labels
# or a player's role. Positive accomplishment earns full, incomplete but real
# progress earns partial. Pure avoidance, lost objectives, refusal and unclear
# results default to zero (no inferred reward by translated keywords).
COOP_FULL=frozenset('''
END_RESPECTED_FIND END_DAM_HELD END_CLEAR_SIGHT END_CELLAR_FOUND END_SEAL_KEPT END_FORD_CROSSED
END_FORK_RESOLVED END_WARM_SHELTER END_TOKEN_RETURNED END_SHADOW_SHAKEN END_WAGON_SHARED END_OATH_KEPT
END_RIDGE_BROTHERHOOD END_MARKED_KINDLING END_WATCHMAN_SAVED END_DUTY_RETURNED END_BELL_STILLED END_FELT_NOTCH
END_WARM_SATCHEL END_PIT_MARKER END_TRUE_CAIRN END_PINE_MARK END_STONE_FAVOR END_EVEN_PULL END_BRACE_TRACE END_HOOK_MARK
END_HONOR_RESCUE END_SHARED_SPOILS END_HERBAL_BOON END_HEARTH_SPARK END_LURE_BROKEN END_RESCUE_COMPLETE END_BRIDGE_OPEN
END_AMBUSH_DODGED END_BARRIER_BALANCED END_FROST_TRUST END_ECHO_PASSED END_BOUNDARY_KEPT END_WELL_ASCENT
'''.split())
COOP_PARTIAL=frozenset('''
END_FAIR_TRADE END_HONOR_SCAR END_QUIET_BARGAIN END_FIRST_LOOK END_HALF_TRUTH END_TIRED_ALLIES
END_UNEVEN_FORK END_QUIET_CAMP END_QUIET_RETURN END_STAINED_TOKEN END_STEADY_EXIT END_LINGERING_DOUBT
END_FAIR_HAUL END_HEAVY_DEBT END_QUIET_OATH END_SHARED_KINDLING END_WARNING_OVER_WIND END_QUIET_SHELTER END_SHELF_SHELTER
END_HIDDEN_COPPER END_SLAB_ECHO END_ASH_RESENTMENT END_BRIEF_HALT END_SHARED_COIN END_FALSE_BEACON END_RETURNED_POUCH
END_HOLLOW_VICTORY END_BARGAIN_STRUCK END_UNPAID_DEBT END_CLOSE_CALL END_GUARDIAN_DEBT END_UNSHARED_SCOUT END_COLD_GUARD
END_GRUDGING_SHARE END_QUICK_CLIMB END_PARTED_RUINS END_STONE_GRUDGE END_MARK_SET END_TAKEN_BOUNDARY END_DAWN_MARCH
'''.split())
SAGA_FULL=frozenset('''
END_045_01_ALLY END_045_01_PARTING_WAYS END_045_02_CACHE_FOUND END_045_03_SECRET_WATCHMAN
END_045_04_WARDEN_MEMORY_CLUE END_045_05_CLEANSED_WARDEN_SEAL END_045_05_RESTORED_TO_JUDGE
END_045_06_PREPARED_VANGUARD END_045_06_WARDEN_CONTAINMENT END_045_06_RESONANCE_LISTENER
END_045_07_FAMILY_SAVED_DEBT_TAKEN END_045_07_SURVIVORS_FREED_RIFT_STIRS END_045_07_WARDEN_OATH_FULFILLED
END_045_08_WAYFARER_ALLY END_045_08_ORIGIN_RESOLVED_PEACE END_045_09_EXPOSED_SCHEME
END_045_10_VOW_RENEWED END_045_10_STONE_ARCHIVE END_045_11_PACT_HONORED END_045_11_PACT_REFORGED
END_045_12_BIGHT_CONTAINED END_045_12_SHRINE_SCARRED
'''.split())
SAGA_PARTIAL=frozenset('''
END_045_01_DEBT_COLLECTED END_045_02_AMBUSHER_PACT END_045_03_HOSTILE_INTRUDER END_045_03_ANCIENT_PACT_ECHO
END_045_04_BLIGHT_MEMORY_HAZE END_045_05_CURSED_BEARER END_045_05_BROKEN_OR_PASSED_ON
END_045_08_DARK_PACT_BOUND END_045_09_BITTER_TRUCE END_045_09_SEVERED_TIES END_045_11_PACT_BROKEN
END_045_12_LONG_WINTER
'''.split())
ROAD_ZERO=frozenset({"END_164_08_BITTERSWEET_PEACE","END_164_11_S","END_164_13_S"})


def coop_quality(ending):
    return "full" if ending in COOP_FULL else "partial" if ending in COOP_PARTIAL else None


def saga_quality(ending):
    return "full" if ending in SAGA_FULL else "partial" if ending in SAGA_PARTIAL else None
