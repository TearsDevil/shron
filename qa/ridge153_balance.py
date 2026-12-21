"""Short paired balance check using real Ridge rules and seeded starts; no DB writes."""
import statistics
from app.domains.combat import ridge_067 as fight

DEFENSE = {"pounce": "cover", "circle": "flank", "screech": "cover",
           "dive": "guard", "brace": "flank", "thrust": "guard",
           "freeze": "cover", "feint": "flank", "listen": "lure",
           "swing": "guard", "bell": "cover", "rampage": "cover"}
KITS = {
    "wounded": dict(hp=50, stamina=32, style="balanced", route="main", weapon_condition=28),
    "starter": dict(hp=80, stamina=40, style="balanced", route="main", weapon_condition=28),
    "prepared": dict(hp=100, stamina=60, style="quick", route="shelter",
                     weapon_condition=65, supplies={"field_wrap": 1, "tonic": 2}),
}

def probe(foe, equipment, policy, seed, balance):
    extra = {"combat_balance": balance} if balance is not None else {}
    state = fight.start(foe, seed=seed, **KITS[equipment], **extra)
    while state["status"] == "active":
        board = fight.view(state)
        allowed = {option["id"] for option in board["actions"] if option["enabled"]}
        intent = board["enemy"]["intent"]["id"]
        if policy == "repeat_attack":
            options = ("attack", "guard")
        elif policy == "repeat_heavy":
            options = ("heavy", "guard")
        elif board["player"]["hp"] <= 32 and (board["opening"] or intent == "rest"):
            options = ("tonic", "field_wrap", "heavy", "attack", "guard")
        elif board["opening"] or intent == "rest":
            options = ("heavy", "attack", "guard")
        else:
            options = (DEFENSE[intent], "guard")
        state = fight.advance(state, next(action for action in options if action in allowed))
    return state

if __name__ == "__main__":
    for foe in fight.PROFILES:
        for equipment in KITS:
            for policy in ("repeat_attack", "repeat_heavy", "read"):
                scores = []
                for revision in (None, 153):
                    if revision is not None and not hasattr(fight, "STORY_BALANCE"):
                        continue
                    rows = [probe(foe,equipment,policy,s,revision) for s in range(12)]
                    wins = [s for s in rows if s["status"] == "victory"]
                    scores.append(f"{len(wins)}/12 · HP{statistics.median(s['hp'] for s in wins):g}" if wins else "0/12")
                print(foe,equipment,policy,*scores,sep="\t")
