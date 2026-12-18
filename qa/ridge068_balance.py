"""Reproducible pure-engine 0.7.1 grid; run PYTHONPATH=backend python qa/ridge068_balance.py."""
from app.domains.combat import ridge_067 as combat

PREP = {"scout": ("quick", 68, 40, "ledge"), "usual": ("balanced", 68, 40, "main"),
        "bulwark": ("heavy", 68, 40, "shelter")}
COUNTERS = {"pounce": "cover", "circle": "flank", "screech": "cover", "dive": "guard", "brace": "flank",
            "thrust": "guard", "freeze": "cover", "feint": "flank", "listen": "lure", "swing": "guard",
            "bell": "cover", "rampage": "flank"}
DODGE = {"pounce", "dive", "thrust", "swing"}


def run(foe, preparation, seed, tactic, kit=None):
    style, hp, stamina, route = PREP[preparation]
    state = combat.start(foe, hp=hp, stamina=stamina, route=route, style=style, seed=seed, supplies=kit)
    phases = set()
    while state["status"] == "active":
        shown = combat.view(state)
        intent = shown["enemy"]["intent"]["id"]
        phases.add(state["phase"])
        enabled = {a["id"] for a in shown["actions"] if a["enabled"]}
        if tactic in {"attack", "heavy", "guard", "cover", "dodge"}:
            choice = tactic
        elif intent == "rest" and shown["player"]["hp"] <= 44 and enabled & {"field_wrap", "tonic"}:
            choice = "tonic" if "tonic" in enabled else "field_wrap"
        elif tactic == "avoid" and intent in DODGE and not shown["opening"] and "dodge" in enabled:
            choice = "dodge"
        elif shown["opening"] or intent == "rest":
            choice = "heavy" if "heavy" in enabled else "attack"
        else:
            choice = COUNTERS[intent]
        state = combat.advance(state, choice if choice in enabled else "guard")
    return state, phases


if __name__ == "__main__":
    for foe in combat.PROFILES:
        print(foe)
        for prep in PREP:
            summary = []
            for tactic in ("guard", "cover", "dodge", "attack", "heavy", "adaptive", "avoid", "supplies"):
                kit = {"field_wrap": 1, "tonic": 1} if tactic == "supplies" else None
                attempts = [run(foe, prep, seed, tactic, kit) for seed in range(12)]
                wins = [s for s, _ in attempts if s["status"] == "victory"]
                lo, hi = (min(s["hp"] for s in wins), max(s["hp"] for s in wins)) if wins else (0, 0)
                summary.append(f"{tactic}={len(wins):2d}/12 HP={lo:2d}–{hi:2d}")
            print(f"  {prep}: " + "; ".join(summary))
