"""Bounded standalone ordinary hunts; no story mutation or boss IDs."""
from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo

from app.domains.combat import enemies_063, hunt_tactics_088 as tactics, ridge_067 as ridge_fight, sandbox_061 as mire_fight
from app.domains.world import mire063, ridge067

KEY = "_hunt087"
DAILY_CAP = 10
ACTIVE = frozenset({"tracks", "active"})
TERMINAL = frozenset({"victory", "defeat", "retreated", "found", "lost"})


@dataclass(frozen=True)
class Approach:
    label: str
    description: str
    stamina: int
    lost: int
    found: int
    forced: int


APPROACHES = {
    "cautious": Approach("Осмотреться", "Больше времени на след: потери редки, но нет первого преимущества.", 7, 8, 8, 0),
    "quick": Approach("Догнать", "Экономит силы, но противник может застать врасплох.", 4, 17, 4, 30),
    "ambush": Approach("Подготовить засаду", "Требует сил; при удаче даёт преимущество в первом обмене.", 10, 10, 5, 10),
}

# Exact existing server profile IDs and common, stackable existing resource codes.
REWARDS = {
    "bog_wraith": ("bog_oak", "Морёный дуб"),
    "mavka": ("bast", "Лыко"),
    "pilot_leech": ("marsh_slime", "Болотная слизь"),
    "pilot_marsh_hunter": ("bone_splinters", "Костяные осколки"),
    "slope_wolf": ("wolf_sinew", "Волчья жила"),
    "bell_raven": ("bone_splinters", "Костяные осколки"),
    "boundary_guard": ("scrap_metal", "Лом"),
    "frost_wanderer": ("rags", "Ветошь"),
    "lost_watchman": ("rusty_nails", "Ржавые гвозди"),
}
REGIONS = {
    **{foe: "mire" for foe in mire063.VICTORY_LOOT},
    **{foe: "ridge" for foe in ridge_fight.PROFILES if foe not in {ridge_fight.BOSS, ridge_fight.KEEPER, ridge_fight.SCRIBE, "leshy_bonebreaker"}},
}
TRAIL_FINDS = {"mire": ("bog_oak", "Морёный дуб"), "ridge": ("dry_branch", "Сухой сук")}
assert set(REGIONS) == set(REWARDS) and len(REGIONS) == 9


def current(raw):
    saved = raw.get(KEY) or {}
    return {**saved, "revision": saved.get("revision", 0), "status": saved.get("status", "idle")}


def away(raw):
    return current(raw)["status"] in ACTIVE


def availability(raw, url):
    mire = raw.get(mire063.KEY) or {}
    ridge = raw.get(ridge067.KEY) or {}
    return {
        "mire": (mire.get("status") == "complete" and mire.get("atHut") is True
                 and mire.get("rewardStatus") == "granted" and mire.get("readyForNext") is True
                 and mire063.BOSS in mire.get("defeated", ()) and ridge067.branch(raw) is not None
                 and mire063.runtime_mode(mire, mire063.binding_scope(url)) == "on"),
        "ridge": (ridge.get("step") == "complete" and ridge.get("bossDefeated") is True
                  and ridge.get("rewardGranted") is True and ridge.get("away") is False
                  and ridge.get("choice") in ridge067.DECISIONS and ridge067.branch(raw) is not None
                  and ridge067.runtime_mode(raw, url) == "on"),
    }


def label(foe):
    return enemies_063.PROFILES[foe]["name"] if REGIONS[foe] == "mire" else ridge_fight.PROFILES[foe][0]


def day(now=None):
    if now is None:
        now = datetime.now(ZoneInfo("Europe/Moscow"))
    return now.astimezone(ZoneInfo("Europe/Moscow")).date().isoformat()


def remaining(saved, stamp):
    used = saved.get("dailyUsed", 0) if saved.get("dailyDay") == stamp else 0
    return max(0, DAILY_CAP - used)


def trail(approach, roll):
    rule = APPROACHES[approach]
    if type(roll) is not int or not 0 <= roll < 100:
        raise ValueError("Invalid hunt trail roll")
    if roll < rule.lost:
        return "lost"
    if roll < rule.lost + rule.found:
        return "found"
    if roll < rule.lost + rule.found + rule.forced:
        return "forced"
    return "ambush" if approach == "ambush" else "contact"


def combat_initial(foe, approach, result, *, hp, stamina, max_hp, max_stamina,
                   mire_loadout=None, ridge_kit=None, style="balanced", condition=None, seed=0):
    """Reuse the actual region adapter. Caller owns charges and transaction."""
    region = REGIONS[foe]
    hp = max(1, hp - (4 if result == "forced" else 0))
    if region == "mire":
        battle = mire_fight.advance(mire_fight.initial(), "start", mire_loadout, foe)
        # The caller already paid the fee in the persistent meter. Apply it below
        # the Mire combat ceiling too, instead of erasing it while clamping.
        fee = APPROACHES[approach].stamina
        combat_stamina = max(0, min(stamina + fee, mire_loadout["stamina"]) - fee)
        battle.update(hp=hp, stamina=combat_stamina)
        if result == "ambush":
            battle["effect"] = "covered"
        battle[tactics.KEY] = 1
        return battle
    route = "shelter" if approach == "cautious" and result != "forced" else "main"
    battle = ridge_fight.start(foe, hp=hp, stamina=max(1, max_stamina), route=route, style=style,
                              seed=seed, supplies=ridge_kit or {}, weapon_condition=condition, gear_loadout=mire_loadout)
    battle.update(hp=hp, maxHp=max_hp, stamina=stamina, opening=result == "ambush")
    battle[tactics.KEY] = 1
    if mire_loadout:
        battle["huntDamageType"] = mire_loadout.get("damageType", "blunt")
        battle["huntArmor"] = min(3, mire_loadout.get("armorPoints", 0))
    return battle


def preserve_budget(state):
    return {key: state[key] for key in ("dailyDay", "dailyUsed") if key in state}


def cap_receipt(foe, status):
    if status not in {"victory", "found"}:
        return []
    code, name = TRAIL_FINDS[REGIONS[foe]] if status == "found" else REWARDS[foe]
    return [dict(code=code, name=name, quantity=1)]
