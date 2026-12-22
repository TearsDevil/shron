"""Small reproducible sensitivity matrix; use PYTHONPATH=backend."""
from statistics import median

from app.domains.combat import duo157 as d


def run(seed, attack, armor, hp, plan):
    heroes = [dict(id=str(i), name=str(i), hp=hp, maxHp=76, stamina=56,
                   maxStamina=56, attack=attack, armor=armor,
                   aidCharges=1, aidPower=16) for i in range(2)]
    state = d.initial(d.BOSS, heroes, seed=seed)
    for _ in range(60):
        if state["status"] != "active":
            break
        moves = []
        for i in range(2):
            options = d.available(state, i)
            other = state["heroes"][1-i]
            h = state["heroes"][i]
            if not options:
                move = None
            elif plan == "blind" or plan == "partner error" and i == 1:
                move = "attack" if "attack" in options else "defend"
            elif "aid" in options and (other["down"] or other["hp"] < 15):
                move = "aid"
            elif state["intent"] == "heavy":
                move = ("defend" if i == 1 or h["hp"] < 25 else "distract")
            elif state["intent"] == "strike" and h["hp"] < 21:
                move = "defend"
            else:
                move = "attack"
            moves.append(move if move is None or move in options else "defend")
        state = d.turn(state, moves)
    return state["status"], sum(h["hp"] for h in state["heroes"])


def main():
    for kit, attack, armor in [("weak", 11, 2), ("medium", 17, 7)]:
        for hp in [76, 35]:
            for plan in ["coordination", "blind", "partner error"]:
                results = [run(seed, attack, armor, hp, plan) for seed in range(128)]
                wins = [left for outcome, left in results if outcome == "victory"]
                pending = sum(outcome == "active" for outcome, _ in results)
                print(kit, hp, plan, f"{len(wins)}/128", "median live HP",
                      median(wins) if wins else "-", "unfinished", pending)


if __name__ == "__main__":
    main()
