"""Small deterministic hunt probe: authoritative rule functions, not a campaign.

Run with GAME_DATA_DIR="$PWD/game_data" PYTHONPATH=backend python qa/hunt087_balance.py.
"""
import json
from pathlib import Path
from collections import Counter
from types import SimpleNamespace

from app.domains.combat import gear_062, ridge_067, sandbox_061, hunt_tactics_088

RECIPES = json.loads((Path(__file__).resolve().parents[1] / "game_data/recipes_riddles.json").read_text())["recipes"]

MIRE = ("bog_wraith", "mavka", "pilot_leech", "pilot_marsh_hunter")
RIDGE = ("slope_wolf", "bell_raven", "boundary_guard", "frost_wanderer", "lost_watchman")
RIDGE_DEFENSE = {
    "pounce": "cover", "circle": "flank", "screech": "cover", "dive": "guard", "brace": "flank",
    "thrust": "guard", "freeze": "cover", "feint": "flank",
}


def kit(strong):
    def item(code, category, slot, score=60):
        recipe=RECIPES[code]
        assert (recipe["category"], recipe["equipped_slot"]) == (category, slot)
        return SimpleNamespace(id=code, template_code=code, category=category, equipped_slot=slot,
                               quantity=1, durability=recipe["base_durability"], max_durability=recipe["base_durability"],
                               quality_score=score,genetics={"stats": recipe["base_stats"]})
    if not strong:
        return [item("knotted_cudgel", "WEAPON", "MAIN_HAND", 30)]
    return [item("hunter_spear","WEAPON","MAIN_HAND"), item("bark_buckler","ARMOR","OFF_HAND"),
            item("hide_coat","ARMOR","BODY")]


def decision(foe, state, public, *, adaptive):
    """Policy reads only battle intent/abilities and status, never RNG or future turns."""
    allowed={a["id"] for a in public["actions"] if a["enabled"]}
    if not adaptive:
        return "attack" if "attack" in allowed else "guard"
    intent=public["enemy"]["intent"]["id"]
    if hunt_tactics_088.live(state, foe):
        special,counter,_=hunt_tactics_088.PROFILES[foe]
        opened=bool(state.get("opening"))
        if opened or intent=="rest" or (intent=="brace" and foe in {"bog_wraith","mavka","pilot_leech"}):
            return next((a for a in ("heavy","attack") if a in allowed), "guard")
        if intent==special and counter in allowed:
            return counter
        if foe not in RIDGE:
            if foe=="pilot_marsh_hunter" and intent=="strike" and "attack" in allowed:
                return "attack"
            return "guard"
    if foe in RIDGE:
        order=("heavy","attack") if public.get("opening") or intent=="rest" else (RIDGE_DEFENSE[intent],)
    elif intent=="heavy":
        order=("dodge",)
    elif intent=="brace":
        order=("guard",) if foe=="pilot_marsh_hunter" else ("heavy","attack")
    else:
        order=("heavy","attack") if state.get("opening") else ("attack",)
    return next((a for a in order if a in allowed), "guard")


def trail_grid():
    from app.domains.world import hunt087
    for approach in hunt087.APPROACHES:
        counts=Counter(hunt087.trail(approach, roll) for roll in range(100))
        print(approach, dict(counts))
        assert sum(counts.values())==100

def engine_probe():
    """Unmodified encounter math using canonical equipped items, no supplies."""
    for foe in (*MIRE, *RIDGE):
        engine=sandbox_061 if foe in MIRE else ridge_067
        for strong in (False,True):
            load=gear_062.build_loadout(kit(strong))
            outcomes=[]
            for adaptive in (False,True):
                rounds=[]
                for seed in range(1 if foe in MIRE else 4):
                    if foe in MIRE:
                        state=engine.advance(engine.initial(load,foe),"start",load,foe)
                    else:
                        state=engine.start(foe,hp=load["hp"],stamina=load["stamina"],seed=seed,
                                           style="quick" if load["damageType"]=="pierce" else "balanced")
                    while state["status"]=="active":
                        state=engine.advance(state, decision(foe,state,engine.view(state),adaptive=adaptive))
                    rounds.append((state["status"],state["hp"],state["revision"]))
                outcomes.append(rounds)
            def summary(rows):
                wins = [hp for status,hp,_ in rows if status=="victory"]
                return f"{len(wins)}/{len(rows)} wins; HP {min(wins)}–{max(wins)}" if wins else f"0/{len(rows)} wins"
            print(foe, "prepared" if strong else "starter",
                  f"blind: {summary(outcomes[0])}; adaptive: {summary(outcomes[1])}")


def hunt_probe():
    from app.domains.world import hunt087
    assert set(hunt087.REGIONS)==set(MIRE+RIDGE)
    print("Maximum receipts/hero/MSK day:",hunt087.DAILY_CAP)
    assert hunt087.remaining({"dailyDay":"2026-12-19","dailyUsed":hunt087.DAILY_CAP},"2026-12-19")==0
    assert hunt087.remaining({"dailyDay":"2026-12-19","dailyUsed":hunt087.DAILY_CAP},"2026-12-20")==hunt087.DAILY_CAP
    for approach,rule in hunt087.APPROACHES.items():
        for strong in (False,True):
            items=kit(strong)
            load=gear_062.build_loadout(items)
            load["hp"]=100
            style="quick" if load["damageType"]=="pierce" else "balanced"
            for adaptive in (False,True):
                total=Counter()
                min_hp=100
                sum_hp=0
                for foe in (*MIRE,*RIDGE):
                    engine=sandbox_061 if foe in MIRE else ridge_067
                    cases=Counter()
                    for roll in range(100):
                        result=hunt087.trail(approach,roll)
                        if result in ("lost","found"):
                            status=result
                            end_hp=100
                        else:
                            state=hunt087.combat_initial(foe,approach,result,hp=100,stamina=100-rule.stamina,
                                    max_hp=100,max_stamina=100,mire_loadout=load,style=style,
                                    condition=items[0].durability,seed=roll)
                            assert state["hp"]==(96 if result=="forced" else 100)
                            assert state["stamina"]==(load["stamina"] if foe in MIRE else 100)-rule.stamina
                            if result=="ambush":
                                assert (state.get("effect")=="covered" if foe in MIRE else state["opening"])
                            for _ in range(35):
                                if state["status"]!="active":
                                    break
                                state=engine.advance(state,decision(foe,state,engine.view(state),adaptive=adaptive))
                            status,end_hp=state["status"],state["hp"]
                            assert status!="active"
                            if status=="victory": min_hp=min(min_hp,end_hp)
                        loot=hunt087.cap_receipt(foe,status)
                        assert len(loot)==int(status in {"victory","found"})
                        assert not loot or loot[0]["quantity"]==1
                        cases[status]+=1
                        sum_hp+=end_hp
                    total.update(cases)
                    if cases["defeat"] or cases["retreated"]:
                        print(" ",foe,dict(cases))
                print(approach,"prepared" if strong else "starter","adaptive" if adaptive else "blind",
                      f"cost={rule.stamina}",dict(total),"win minHP",min_hp,"avg finalHP",round(sum_hp/900,1))


if __name__=="__main__":
    import sys
    if "--engines" in sys.argv:
        engine_probe()
    else:
        trail_grid()
        hunt_probe()
