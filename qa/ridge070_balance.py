"""Recheck recorded SHR-069 winners only; no brute force and no saved game writes."""
from app.domains.combat import ridge_067 as fight
CYCLES = (
    ('lure', 'attack', 'tonic', 'attack', 'attack', 'attack'),
    ('flank', 'attack', 'cover', 'heavy', 'heavy', 'tonic'),
    ('flank', 'heavy', 'flank', 'attack', 'guard', 'tonic'),
    ('flank', 'heavy', 'flank', 'attack', 'tonic', 'cover'),
    ('field_wrap', 'heavy', 'flank', 'attack', 'heavy', 'tonic'),
    ('tonic', 'cover', 'guard', 'heavy', 'cover', 'attack'),
    ('tonic', 'flank', 'heavy', 'flank', 'attack', 'cover'),
    ('flank', 'attack', 'flank', 'cover', 'flank', 'attack'),
    ('flank', 'attack', 'flank', 'cover', 'flank', 'lure'),
    ('flank', 'attack', 'flank', 'lure', 'field_wrap', 'lure'),
)

def trial(cycle, seed, style, hp, condition, supplies, route):
    state = fight.start(fight.BOSS,hp=hp,stamina=40,route=route,seed=seed,style=style,
                        weapon_condition=condition,supplies=supplies)
    openings = healing = 0
    while state["status"] == "active":
        requested = cycle[state["revision"] % len(cycle)]
        action = requested if fight._enabled(state,requested) else "guard"
        state = fight.advance(state,action)
        openings += state["opening"]
        healing += action in ("tonic","field_wrap")
    return state["status"]=="victory",state["hp"],openings,healing

if __name__ == "__main__":
    for i,cycle in enumerate(CYCLES,1):
        prepared=[trial(cycle,s,"heavy",100,70,{"field_wrap":1,"tonic":2},"shelter") for s in range(12)]
        assert all(row[0] and row[2]>0 for row in prepared)
        assert all(row[3]<=3 for row in prepared)
        other=[sum(trial(cycle,s,style,100,70,{"field_wrap":1,"tonic":2},"shelter")[0]
                   for s in range(12)) for style in ("quick","balanced")]
        minimum=sum(trial(cycle,s,"quick",68,0,{},"main")[0] for s in range(12))
        print(i,"prepared=12/12",f"min_hp={min(row[1] for row in prepared)}",
              f"openings={min(row[2] for row in prepared)}..{max(row[2] for row in prepared)}",
              f"heal_uses={max(row[3] for row in prepared)}",f"quick/balanced={other}",f"minimum={minimum}")
