"""Paired, deterministic sensitivity check of native duo157, not player telemetry."""
import csv
from collections import Counter
from statistics import median
from app.domains.combat import duo157 as d

KITS = {"weak": (11, 2, 7), "medium": (17, 7, 7), "good": (22, 10, 8)}
POLICIES = ("coordination", "blind", "partner_error", "cautious")
SEEDS = range(128)

def run(seed, kit, hp, stamina, policy, revised):
    attack, armor, cost = KITS[kit]
    heroes = [dict(id=str(i), name=str(i), hp=hp, maxHp=76, stamina=stamina,
                   maxStamina=56, attack=attack, armor=armor, attackCost=cost,
                   aidCharges=1, aidPower=16) for i in range(2)]
    state = d.initial(d.BOSS, heroes, seed=seed, balance159=revised)
    for _ in range(40):
        if state["status"] != "active":
            break
        moves = []
        for i in range(2):
            h, other = state["heroes"][i], state["heroes"][1-i]
            options = d.available(state,i)
            if not options:
                move=None
            elif policy=="cautious" and h["hp"]<=18:
                move="retreat"
            elif policy=="blind" or policy=="partner_error" and i==1:
                move="attack" if "attack" in options else "defend"
            elif "aid" in options and (other["down"] or other["hp"]<15):
                move="aid"
            elif state["intent"]=="heavy":
                move="distract" if i==0 and h["hp"]>=25 else "defend"
            elif state["intent"]=="strike" and h["hp"]<21:
                move="defend"
            else:
                move="attack"
            moves.append(move if move is None or move in options else "defend")
        state=d.turn(state,moves)
    h1,h2=state["heroes"]
    return (state["status"],h1["hp"]+h2["hp"],sum(h["defeated"] or h["down"] for h in state["heroes"]),
            sum(h["retreated"] for h in state["heroes"]),sum(h["aidUsed"] for h in state["heroes"]),
            sum(h["weaponWear"]+h["armorWear"] for h in state["heroes"]),state["round"]-1)

def main(path=None):
    rows=[]
    for kit in KITS:
        for hp,stamina in ((76,56),(35,56),(76,20)):
            for policy in POLICIES:
                for revised in (False,True):
                    runs=[run(seed,kit,hp,stamina,policy,revised) for seed in SEEDS]
                    counts=Counter(r[0] for r in runs)
                    wins=[r[1] for r in runs if r[0]=="victory"]
                    rows.append(dict(kit=kit,hp=hp,stamina=stamina,policy=policy,revision=159 if revised else 157,
                      wins=counts["victory"],defeats=counts["defeat"],retreats=counts["retreated"],unresolved=counts["active"],
                      median_hp=median(wins) if wins else "",defeated_heroes=sum(r[2] for r in runs),
                      retreating_heroes=sum(r[3] for r in runs),medicine=round(sum(r[4] for r in runs)/len(runs),2),
                      wear=round(sum(r[5] for r in runs)/len(runs),2),turns=round(sum(r[6] for r in runs)/len(runs),2)))
    assert not any(row["unresolved"] for row in rows)
    # Acceptance: prepare + tactics retains the known winning route; no
    # random extra death, and blind medium full-HP attack no longer certain.
    match=lambda r,p,v:r["kit"]=="medium" and r["hp"]==76 and r["stamina"]==56 and r["policy"]==p and r["revision"]==v
    baseline=next(r for r in rows if match(r,"blind",157))
    blind=next(r for r in rows if match(r,"blind",159))
    tactical=next(r for r in rows if match(r,"coordination",159))
    assert baseline["wins"]==128 and blind["wins"]<115 and tactical["wins"]>=120
    if path:
        with open(path,"w",newline="",encoding="utf-8") as file:
            writer=csv.DictWriter(file,fieldnames=rows[0],lineterminator="\n");writer.writeheader();writer.writerows(rows)
    for r in rows:
        print(r["kit"],r["hp"],r["stamina"],r["policy"],r["revision"],r["wins"],r["defeats"],r["retreats"],r["defeated_heroes"])

if __name__=="__main__":
    import sys
    main(sys.argv[1] if len(sys.argv)>1 else None)
