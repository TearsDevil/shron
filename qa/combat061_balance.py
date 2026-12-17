"""Reproducible sandbox policy simulation; no network and no database."""
from __future__ import annotations

from collections import Counter
import random
from statistics import median

from app.domains.combat import sandbox_061 as battle


def run(policy, loadout):
    state = battle.advance(battle.initial(), "start", loadout)
    while state["status"] == "active":
        action = policy(state)
        if battle.reason(state, action):
            action = "guard"
        state = battle.advance(state, action)
    return state


profiles = {
    "standard": battle.BASE_LOADOUT,
    "prepared": {**battle.BASE_LOADOUT, "power": 4, "armor": 3, "weaponCondition": 100, "armorCondition": 100},
    "worn": {**battle.BASE_LOADOUT, "power": 4, "armor": 3, "weaponCondition": 30, "armorCondition": 30},
}
policies = {
    "blind_attack": lambda state: "attack",
    "heavy_spam": lambda state: "heavy",
    "read_telegraph": lambda state: {"strike": "attack", "heavy": "dodge", "brace": "heavy"}[state["intent"]],
    "patient_guard": lambda state: {"strike": "guard", "heavy": "dodge", "brace": "heavy"}[state["intent"]],
    "tonic_in_danger": lambda state: "tonic" if state["hp"] <= 45 and state["tonics"] and state["intent"] == "brace"
    else {"strike": "attack", "heavy": "dodge", "brace": "heavy"}[state["intent"]],
}

if __name__ == "__main__":
    for profile, loadout in profiles.items():
        results = {name: run(policy, loadout) for name, policy in policies.items()}
        for name, s in results.items():
            print(f"{profile:8} {name:16} {s['status']:10} turn={s['round']:2} hp={s['hp']:2} "
                  f"enemy={s['enemyHp']:3} stamina={s['stamina']:2}")
        assert results["read_telegraph"]["status"] == "victory"
        assert results["patient_guard"]["status"] == "victory"
        assert results["blind_attack"]["status"] == "defeat"
        assert results["heavy_spam"]["status"] == "defeat"
        rng = random.Random(61017)
        draws = [run(lambda state: rng.choice([a for a in battle.ACTIVE if a != "retreat" and
                               battle.reason(state, a) is None]), loadout) for _ in range(250)]
        counts = Counter(x["status"] for x in draws)
        print(f"{profile}: 250 seeded random *policies*, not game RNG: {dict(counts)}, median turns {median(x['round'] for x in draws)}")
