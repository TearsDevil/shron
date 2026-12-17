"""Deterministic policy matrix; never connects to an inventory or production."""
from __future__ import annotations
from itertools import product
from types import SimpleNamespace

from app.domains.combat import gear_062 as gear, sandbox_061 as battle

MOVES = ("attack", "heavy", "guard", "dodge")


def item(code, category, slot, condition=100):
    return SimpleNamespace(id=code, template_code=code, category=category,
                           equipped_slot=slot, durability=condition, max_durability=100,
                           quantity=1, quality_score=65, genetics={})


KITS = {
    "light-slash": [item("iron_cleaver", "WEAPON", "MAIN_HAND")],
    "reach-pierce": [item("hunter_spear", "WEAPON", "MAIN_HAND"), item("hide_coat", "ARMOR", "BODY")],
    "heavy-blunt": [item("marsh_crusher", "WEAPON", "MAIN_HAND"), item("bark_buckler", "ARMOR", "OFF_HAND")],
    "worn-slash": [item("iron_cleaver", "WEAPON", "MAIN_HAND", 39), item("hide_coat", "ARMOR", "BODY", 38)],
}
POLICIES = {
    "blind": ("attack",) * 3,
    "heavy-only": ("heavy",) * 3,
    "guard-only": ("guard",) * 3,
    "into-opening": ("attack", "dodge", "heavy"),
    "brace-safe": ("attack", "dodge", "attack"),
    "open-window": ("heavy", "dodge", "guard"),
}
CASES = tuple(product(KITS, gear.DOCTYPE))


def run(kit, doctrine, moves):
    policy = dict(zip(battle.INTENTS, moves, strict=True))
    state = battle.advance(battle.initial(), "start", gear.build_loadout(KITS[kit]), enemy_profile=doctrine)
    for _ in range(battle.TURN_LIMIT):
        if state["status"] != "active":
            break
        action = policy[state["intent"]]
        state = battle.advance(state, "guard" if battle.reason(state, action) else action)
    assert state["status"] != "active"
    return state


def compare():
    by_case = {case: {name: run(*case, p) for name, p in POLICIES.items()} for case in CASES}
    alternatives = {case: [p for p in product(MOVES, repeat=3) if run(*case, p)["status"] == "victory"] for case in CASES}
    for (kit, doctrine), results in by_case.items():
        summary = ", ".join(f"{name}={s['status']}/{s['hp']}hp" for name, s in results.items())
        print(f"{kit}/{doctrine}: {summary}; viable fixed policies={len(alternatives[kit, doctrine])}/64")
    universal = set.intersection(*(set(x) for case, x in alternatives.items() if case[0] != "worn-slash"))
    print(f"universal fixed policies on 3 serviceable kits × 2 doctrines: {len(universal)}/64")
    assert not universal
    assert all(good for case, good in alternatives.items() if case[0] != "worn-slash")
    assert all(result["guard-only"]["status"] != "victory" for result in by_case.values())
    assert by_case["heavy-blunt", "pressure"]["into-opening"]["status"] == "victory"
    assert by_case["heavy-blunt", "bulwark"]["into-opening"]["status"] == "defeat"
    assert by_case["heavy-blunt", "bulwark"]["open-window"]["status"] == "victory"
    assert by_case["reach-pierce", "bulwark"]["into-opening"]["status"] == "victory"
    assert not alternatives["worn-slash", "bulwark"]  # replace/repair or bring effective supplies


if __name__ == "__main__":
    compare()
