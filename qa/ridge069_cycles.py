"""Enumerate blind periodic words. Reject each on the first schedule it loses."""
from itertools import product
from functools import lru_cache

from app.domains.combat import ridge_067 as combat

WORDS = ("attack", "heavy", "guard", "cover", "dodge", "lure", "flank", "field_wrap", "tonic")
KITS = (
    ("minimum", 68, 40, "main", "quick", (), None),
    ("prepared", 100, 40, "shelter", "heavy", (("field_wrap", 1), ("tonic", 2)), 70),
)


def grid(kit):
    _, hp, stamina, route, style, supplies, condition = kit
    import inspect
    wear = {"weapon_condition": condition} if "weapon_condition" in inspect.signature(combat.start).parameters else {}
    states = [combat.start(combat.BOSS, hp=hp, stamina=stamina, route=route, style=style, seed=seed,
                           supplies=dict(supplies), **wear) for seed in range(12)]

    @lru_cache(maxsize=100000)
    def turn(key, want):
        s = dict(key)
        s["supplies"] = dict(s["supplies"])
        action = want if combat._enabled(s, want) else "guard"
        try:
            n = combat.advance(s, action)
        except ValueError:
            n = combat.advance(s, "guard")
        return frozen(n)

    def frozen(s):
        return tuple(sorted({**s, "supplies": tuple(sorted(s["supplies"].items())), "lastEvent": None}.items()))

    def evaluate(cycle, s):
        key = frozen(s)
        step = 0
        while dict(key)["status"] == "active":
            key = turn(key, cycle[step % len(cycle)])
            step += 1
        return dict(key)["status"] == "victory"

    alphabet = WORDS if supplies else WORDS[:7]
    n = 0
    winners = []
    for length in range(1, 7):
        for cycle in product(alphabet, repeat=length):
            n += 1
            if all(evaluate(cycle, s) for s in states):
                winners.append(cycle)
        print(kit[0], length, n, len(winners), winners[:4], flush=True)
    return winners


if __name__ == "__main__":
    for kit in KITS:
        grid(kit)
