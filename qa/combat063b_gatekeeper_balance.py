"""Original 063-B baseline matrix for legacy in-flight saves; see the R1 matrix for new attempts."""
from itertools import product

from combat062_balance import KITS, MOVES, item
from app.domains.combat import gatekeeper_063 as boss, gear_062 as gear, sandbox_061 as battle, supplies_062

KITS = dict(KITS) | {
    "plain-cudgel": [item("knotted_cudgel", "WEAPON", "MAIN_HAND"),
                     item("bast_lapti", "ARMOR", "FEET")],
    "mixed-wear": [item("hunter_spear", "WEAPON", "MAIN_HAND", 63),
                   item("hide_coat", "ARMOR", "BODY", 81),
                   item("bark_buckler", "ARMOR", "OFF_HAND", 38)],
}
BASIC = tuple(product(MOVES, repeat=3))
ADAPTIVE = tuple(product(("attack", "heavy"), ("attack", "guard"), ("attack", "heavy"), (12, 19, 25)))


def run(kit, policy, health=90, bandages=0):
    state = battle.advance(battle.initial(), "start", gear.build_loadout(KITS[kit]), boss.ID, enemy_seed=0)
    state.pop(boss.AI_KEY)
    state.update(hp=health, intent="strike", pose="idle")
    phases = []
    used = rounds = 0
    for _ in range(boss.TURN_LIMIT):
        if state["status"] != "active":
            break
        phase = boss.number(state["enemyHp"])
        if not phases or phases[-1] != phase:
            phases.append(phase)
        intent = state["intent"]
        action = policy(state)
        if (bandages > used and (phase, intent) in {(2, "brace"), (3, "brace")} and
                state["hp"] <= 56 and not supplies_062.reason(state, "field_wrap")):
            action = "use"
        if action == "use":
            state = battle.advance(state, action, consumable="field_wrap",
                                   debit={"before": bandages-used, "after": bandages-used-1})
            used += 1
        else:
            state = battle.advance(state, "guard" if battle.reason(state, action) else action)
        rounds += 1
    assert state["status"] != "active" and rounds <= boss.TURN_LIMIT
    return state["status"], state["hp"], rounds, tuple(phases), used


def basic(actions):
    mapping = dict(zip(battle.INTENTS, actions, strict=True))
    return lambda state: mapping[state["intent"]]


def adaptive(strike, shield, recovery, min_energy):
    def decide(state):
        n, intent = boss.number(state["enemyHp"]), state["intent"]
        if intent == "heavy":
            return "dodge"
        if state["stamina"] < min_energy:
            return "guard"
        if intent == "strike":
            return strike
        return recovery if n == 3 else shield
    return decide


def compare():
    full_cases = ("light-slash", "reach-pierce", "heavy-blunt", "plain-cudgel")
    fixed_wins = {}
    for kit in KITS:
        results = {m: run(kit, basic(m)) for m in BASIC}
        fixed_wins[kit] = {m for m, r in results.items() if r[0] == "victory"}
        assert all(r[3] == (1,2,3) for r in results.values() if r[0] == "victory")
        assert all(results[(m,)*3][0] != "victory" for m in MOVES)
        assert results[("guard",)*3][2] <= boss.TURN_LIMIT
        parts = []
        for health, bandage in ((90,0),(76,0),(76,2)):
            cases = [run(kit, adaptive(*p), health, bandage) for p in ADAPTIVE]
            wins = [c for c in cases if c[0] == "victory"]
            parts.append(f"HP {health}, повязки ≤{bandage}: {len(wins)}/{len(cases)}"
                         + (f", лучший остаток {max(w[1] for w in wins)} HP" if wins else ""))
        print(f"{kit}: {len(fixed_wins[kit])}/64 fixed; " + "; ".join(parts))
    common = set.intersection(*(fixed_wins[k] for k in full_cases))
    assert all(fixed_wins[k] for k in full_cases), fixed_wins
    assert not common, common
    print(f"universal fixed policies (4 serviceable kits): {len(common)}/64")


if __name__ == "__main__":
    compare()
