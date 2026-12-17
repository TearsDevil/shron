"""Reproduce the 063-R1 before/after balance check without DB or network."""
from collections import Counter
from itertools import product

from combat063b_gatekeeper_balance import ADAPTIVE, KITS as STOCK, MOVES, adaptive, item
from app.domains.combat import gatekeeper_063 as boss, gear_062 as gear, sandbox_061 as battle, supplies_062

CUDGEL = item("knotted_cudgel", "WEAPON", "MAIN_HAND", 90)
CUDGEL.quality_score = 30
KITS = STOCK | {"cudgel-q30": [CUDGEL]}
SERVICEABLE = ("light-slash", "reach-pierce", "heavy-blunt", "plain-cudgel")
SEEDS = (0, 1, 7, 17, 42, 123, 271, 901)
CYCLES = tuple(p for length in range(1, 7) for p in product(MOVES, repeat=length))
REPORTED = ("heavy", "guard", "attack", "guard", "attack", "dodge")


def start(kit, seed, health=90):
    state = battle.advance(battle.initial(), "start", gear.build_loadout(KITS[kit]),
                           boss.ID, enemy_seed=seed)
    if seed is None:  # no AI marker is the in-flight legacy path, unchanged
        state.pop(boss.AI_KEY)
        state.update(intent="strike", pose="idle")
    return state | {"hp": health}


def blind(state, moves):
    for i in range(boss.TURN_LIMIT):
        if state["status"] != "active":
            return state["status"], state["hp"], i
        move = moves[i % len(moves)]
        if battle.reason(state, move):
            # Neither skip nor substitute an unaffordable blind command.
            return "unaffordable", state["hp"], i
        state = battle.advance(state, move)
    assert state["status"] != "active"
    return state["status"], state["hp"], boss.TURN_LIMIT


def guided(state, policy, wraps=0, heal_at=55):
    for i in range(boss.TURN_LIMIT):
        if state["status"] != "active":
            return state["status"], state["hp"], i
        move = policy(state)
        if (wraps and state["intent"] == "brace" and state["hp"] <= heal_at and
                not supplies_062.reason(state, "field_wrap")):
            state = battle.advance(state, "use", consumable="field_wrap",
                                   debit={"before":wraps,"after":wraps-1})
            wraps -= 1
        else:
            state = battle.advance(state, "guard" if battle.reason(state, move) else move)
    assert state["status"] != "active"
    return state["status"], state["hp"], boss.TURN_LIMIT


def matrix():
    universal_across_seeds = set(CYCLES)
    for seed in (None, *SEEDS):
        totals = Counter()
        common = set(CYCLES)
        per_kit = []
        print(f"seed {seed}: old reported cycle " +
              repr([blind(start(kit,seed),REPORTED) for kit in SERVICEABLE]))
        for kit in SERVICEABLE:
            original = start(kit, seed)
            results = {p: blind(original, p) for p in CYCLES}
            good = {p for p, r in results.items() if r[0] == "victory"}
            totals.update(r[0] for r in results.values())
            common &= good
            per_kit.append(len(good))
        print(f"blind {len(common)}/{len(CYCLES)} universal, wins by kit {per_kit}, {dict(totals)}")
        if seed is None:
            assert REPORTED in common, "independent regression no longer reproduces on legacy rules"
        else:
            assert not common, (seed, common)
            universal_across_seeds &= common
            for kit in SERVICEABLE:
                for move in ("attack", "guard"):
                    assert blind(start(kit, seed), (move,))[0] != "victory", (seed, kit, move)
        for kit in KITS:
            values = []
            for hp, wraps in ((90,0),(76,0),(76,2)):
                results = [guided(start(kit,seed,hp), adaptive(*p), wraps) for p in ADAPTIVE]
                winners = [r for r in results if r[0] == "victory"]
                values.append((len(winners), max((r[1] for r in winners), default=0)))
            if seed is not None and kit in SERVICEABLE:
                assert values[0][0], (seed, kit, values)
            print(f"adaptive {kit}: {values}")
    assert not universal_across_seeds, universal_across_seeds
    starter = adaptive("heavy", "guard", "heavy", 25)
    for hp, wraps in ((76,3), (90,2)):
        tested = [guided(start("cudgel-q30", seed, hp), starter, wraps, heal_at=65) for seed in range(128)]
        winners = [r for r in tested if r[0] == "victory"]
        assert len(winners) == len(tested), (hp, wraps, tested)
        print(f"Q30 no armor, {hp} HP and up to {wraps} wraps: {len(winners)}/{len(tested)} "
              f"with lowest ending HP {min(r[1] for r in winners)}")
    print("universal across serviceable kits and tested R1 seeds: 0/5460")


if __name__ == "__main__":
    matrix()
