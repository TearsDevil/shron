"""Pure authoritative regression for the eighth-chapter Leshy encounter."""
import json
from copy import deepcopy
from types import SimpleNamespace
import pytest
from app.domains.combat import gear_062 as gear, leshy179 as leshy, ridge_067 as ridge


def item(code, category, slot, durability, quality=80):
    return SimpleNamespace(id=code,template_code=code,category=category,
                           equipped_slot=slot,quantity=1,durability=durability,
                           max_durability=durability,quality_score=quality,
                           genetics={"stats": gear.BASE_STATS[code]})


def kit():
    rows = (item("polearm_pike","WEAPON","MAIN_HAND",65),
            item("hide_coat","ARMOR","BODY",50),
            item("marsh_boots","ARMOR","BOOTS",50),
            item("bark_buckler","ARMOR","OFF_HAND",50))
    return gear.build_loadout(rows,gear160=True,preparation166=True)


def state(*, clues=leshy.CLUES, phase=1, turn=0, seed=0, naked=False):
    s=ridge.start(leshy.ID,hp=100,stamina=100,route="main",seed=seed,
                  supplies={"field_wrap":2,"tonic":1},
                  gear_loadout=gear.build_loadout([],gear160=True,preparation166=True) if naked else kit(),
                  leshy_clues=clues)
    s.update(phase=phase,phaseTurn=turn,
             enemyHp=(leshy.HP,*leshy.BOUNDARIES)[phase-1])
    return s


def enabled(s):
    return {r["id"] for r in ridge.view(s)["actions"] if r["enabled"]}


def policy(s):
    v=ridge.view(s)
    intent=v["enemy"]["intent"]["id"]
    counters=leshy.INTENTS[intent][-1]
    actions=enabled(s)
    if s.get("rooted"):
        a = "flank" if "flank" in actions else "heavy"
    elif intent=="rest" and s["hp"]<55 and "field_wrap" in actions:
        a="field_wrap"
    elif intent=="rest" or (s["opening"] and intent not in leshy.HEAVY_TELLS and intent!="leshy_root_grab"):
        a="heavy" if "heavy" in actions else "attack"
    elif "guard" in counters:
        a="guard"
    elif "cover" in counters:
        a="cover"
    else:
        a=next((x for x in counters if x in actions),"guard")
    return a if a in actions else "guard"


def run(s, tactical):
    phases={1}
    while s["status"]=="active":
        a=policy(s) if tactical else ("attack" if "attack" in enabled(s) else "guard")
        orig=json.loads(json.dumps(s))
        n=ridge.advance(s,a)
        assert s==orig and n==ridge.advance(orig,a)
        s=n
        phases.add(s["phase"])
    return s,phases


def test_native_three_phases_and_real_tells():
    names=set()
    for phase in (1,2,3):
        for turn,expected in enumerate(leshy.PHASES[phase-1][1]):
            s=state(phase=phase,turn=turn)
            v=ridge.view(s)
            assert v["enemy"]["id"]==leshy.ID
            assert v["enemy"]["phase"]=={"number":phase,"label":leshy.PHASES[phase-1][0]}
            assert v["enemy"]["barkDamaged"]==(phase==3)
            t=v["enemy"]["intent"]
            assert t["id"]==expected and t["label"] and t["tip"]
            if expected!="rest":
                names.add(expected)
    assert len(names)>=7
    for phase,boundary in enumerate(leshy.BOUNDARIES,1):
        turn=leshy.PHASES[phase-1][1].index("rest")
        s=state(phase=phase,turn=turn);s.update(enemyHp=boundary+1,opening=True)
        n=ridge.advance(s,"heavy")
        assert (n["enemyHp"],n["phase"],n["phaseTurn"])==(boundary,phase+1,0)


def test_root_grab_escape_two_ways_and_reconnect():
    s=state(phase=2)
    assert ridge.view(s)["enemy"]["intent"]["id"]=="leshy_root_grab"
    caught=ridge.advance(s,"attack")
    assert caught["rooted"] and caught["hp"]<s["hp"]
    restored=json.loads(json.dumps(caught))
    v=ridge.view(restored)
    assert v["player"]["rooted"] and v["enemy"]["intent"]["id"]=="leshy_root_crush"
    assert {"dodge","cover","lure"}.isdisjoint(enabled(restored))
    for action in ("flank","heavy"):
        freed=ridge.advance(restored,action)
        assert not freed["rooted"] and freed["opening"]
        assert freed["enemyHp"]==restored["enemyHp"]
        assert freed["hp"]==restored["hp"]
        if action=="heavy":
            assert freed["weaponCondition"]<restored["weaponCondition"]
    with pytest.raises(ValueError):
        ridge.advance(caught,"dodge")
    assert ridge.advance(caught,"retreat")["status"]=="retreated"
    bound=deepcopy(restored);bound["stamina"]=0
    assert "retreat" in enabled(bound)
    moment=ridge.advance(bound,"guard")
    if moment["status"]=="active":
        assert not ridge.advance(moment,"guard")["rooted"]


def test_tactical_clues_change_windows_not_damage_stats():
    base=state(clues=())
    researched=state(clues=(*leshy.CLUES,"unknown"))
    assert researched["leshyClues"]==sorted(leshy.CLUES)
    assert ridge.view(base)["enemy"]["intent"]["tip"]!=ridge.view(researched)["enemy"]["intent"]["tip"]
    # Both can read and counter support; only prior observation gives the
    # one extra breath. The normal planned cycle is not consumed by it.
    a,b=(ridge.advance(s,"lure") for s in (base,researched))
    assert a["opening"] and b["opening"] and a["enemyHp"]==b["enemyHp"]
    assert ridge.view(a)["enemy"]["intent"]["id"]=="leshy_cleave"
    assert ridge.view(b)["enemy"]["intent"]["id"]=="rest"
    assert b["supportInsightSpent"] and b["forcedBreath"]
    b=ridge.advance(json.loads(json.dumps(b)),"guard")
    assert ridge.view(b)["enemy"]["intent"]["id"]=="leshy_cleave"
    assert b["phaseTurn"]==a["phaseTurn"] and not b.get("forcedBreath")
    assert b["opening"]  # remembered pause gives the next window, not raw damage
    plain,paused=(ridge.advance(state(clues=c,turn=3),"guard") for c in ((),("tactic_pause",)))
    assert not plain["opening"] and paused["opening"]
    for s in (base,researched):
        s.update(phaseTurn=2,opening=True,openingFrom="leshy_support")
    a,b=(ridge.advance(s,"attack") for s in (base,researched))
    assert b["enemyHp"]==a["enemyHp"]  # identical weapon/actual window => equal hit
    base.update(phaseTurn=1,opening=False)
    researched.update(phaseTurn=1,opening=False)
    assert ridge.view(base)["enemy"]["intent"]["id"]=="leshy_cleave"
    def action_cost(s):return next(r["cost"] for r in ridge.view(s)["actions"] if r["id"]=="flank")
    assert action_cost(researched)<action_cost(base)
    assert ridge.advance(base,"attack")["enemyHp"]==base["enemyHp"]
    defended=ridge.advance(researched,"flank")
    assert defended["hp"]==researched["hp"] and defended["opening"]
    assert not ridge.advance(base,"guard")["opening"]
    assert ridge.advance(researched,"guard")["opening"]  # timed block with real shield
    assert not ridge.advance(state(naked=True,turn=1),"guard")["opening"]


def test_pattern_blocks_readable_but_not_only_four_rotations():
    sequences=set()
    for seed in range(12):
        whole=[]
        for phase in (1,2,3):
            for block in range(3):
                cycle=[leshy.pattern_intent(seed,phase,t+4*block) for t in range(4)]
                assert set(cycle)==set(leshy.PHASES[phase-1][1])
                whole.extend(cycle)
        sequences.add(tuple(whole))
    assert len(sequences)==12


def test_actual_gear_supply_break_and_shield():
    s=state()
    s.update(phaseTurn=2,opening=False,hp=50)
    guarded=ridge.advance(s,"guard")
    bare=ridge.advance(state(naked=True,turn=2),"guard")
    assert s["hp"]-guarded["hp"] < 100-bare["hp"] and guarded["opening"]
    assert guarded["gearCondition"]!=s["gearCondition"]  # actual blocked hit still wears armor
    s.update(phaseTurn=3,weaponCondition=1);s["gearCondition"]["weapon"]=1
    broken=ridge.advance(s,"heavy")
    assert broken["weaponCondition"]==0 and broken["gearCondition"]["weapon"]==0
    healed=ridge.advance(s,"tonic")
    assert healed["hp"]==74 and healed["supplies"]["tonic"]==0
    with pytest.raises(ValueError):ridge.advance(healed,"tonic")
    assert s["supplies"]["tonic"]==1


def test_tactical_win_prepared_blind_and_naked_do_not_win():
    for seed in range(12):
        win,phases=run(state(seed=seed),True)
        assert win["status"]=="victory" and phases=={1,2,3}
        blind,_=run(state(seed=seed),False)
        assert blind["status"]!="victory"
        bare,_=run(state(seed=seed,naked=True),True)
        assert bare["status"]!="victory"
    # Without every optional clue good preparation still has an honest path.
    win,_=run(state(clues=()),True)
    assert win["status"]=="victory"


def test_retreated_and_defeated_are_terminal():
    s=state(phase=3)
    s["hp"]=1
    n=ridge.advance(s,"attack")
    assert n["status"]=="defeat"
    for terminal in (n,ridge.advance(s,"retreat")):
        assert not enabled(terminal)
        with pytest.raises(ValueError):
            ridge.advance(terminal,"attack")

@pytest.mark.asyncio
async def test_existing_rare_trait_trigger_once_with_actual_catalogue():
    from app.core.game_data import game_data_manager
    from app.domains.combat import traits169
    from app.domains.crafting import equipment160 as eq
    cfg=await game_data_manager.reload("leshy179-test")
    v=eq.rows(cfg)["160_boundary_pike"]; r=cfg.recipes_riddles.recipes[v.base]
    row=SimpleNamespace(id="pike",template_code=v.base,category=r.category,
                        equipped_slot=r.equipped_slot,quantity=1,durability=v.durability,
                        max_durability=v.durability,quality_score=80,genetics=eq._genetics(v,r))
    prepared=gear.build_loadout([row],gear160=True,preparation166=True,trait169=True)
    control=gear.build_loadout([row],gear160=True,preparation166=True,trait169=False)
    a,b=[ridge.start(leshy.ID,hp=100,stamina=100,gear_loadout=k) for k in (control,prepared)]
    for s in (a,b):
        s.update(phaseTurn=2,opening=True)
    off,on=[ridge.advance(s,"attack") for s in (a,b)]
    assert off["enemyHp"]-on["enemyHp"]==2
    assert on[traits169.USED]==["160_boundary_pike"]
    assert on[traits169.NOTICE] in on["lastEvent"]
    on.update(phaseTurn=2,opening=True); next_=ridge.advance(on,"attack")
    assert next_[traits169.USED]==on[traits169.USED]


def test_179r1_current_coat_projection_is_exact_read_only_and_removes_unequipped():
    """Only canonical equipped BODY coat is eligible for the new visual fit."""
    from app.domains.combat.appearance_120 import ridge_render_kit

    hero = SimpleNamespace(gender=SimpleNamespace(value="MALE"), appearance={"preset": "preset_m_wanderer_0"})
    coat = item("hide_coat", "ARMOR", "BODY", 50)
    state = {"weaponCondition": 0}
    tracked = lambda items, slot: None
    before = deepcopy(coat)
    shown = ridge_render_kit(hero, [coat], state, tracked, bell_model=True)
    assert [(p["code"], p["slot"], p["condition"]) for p in shown["armor"]] == [("hide_coat", "BODY", 100)]
    assert coat == before and state == {"weaponCondition": 0}
    # 160 variants are stored with the same canonical template. Their
    # custom names do not authorize a separately invented fitted silhouette.
    coat.genetics = {**coat.genetics, "equipment160": "160_road_coat", "custom_name": "Дорожная куртка"}
    shown = ridge_render_kit(hero, [coat], state, tracked, bell_model=True)
    assert shown["armor"][0]["code"] == "hide_coat"
    assert shown["armor"][0]["name"] == "Дорожная куртка"
    coat.durability = 0
    shown = ridge_render_kit(hero, [coat], state, tracked, bell_model=True)
    assert shown["armor"][0]["condition"] == 0
    coat.equipped_slot = None
    assert ridge_render_kit(hero, [coat], state, tracked, bell_model=True)["armor"] == []


@pytest.mark.parametrize(("code","name","variant","variant_name"), [
    ("bast_lapti", "Крепкие онучи и лапти", "160_firm_lapti", "Двойные ходовые лапти"),
    ("marsh_boots", "Болотные сапоги", "160_raven_boots", "Сапоги обходчика колоколов"),
])
@pytest.mark.parametrize("slot", ["BOOTS", "FEET"])
def test_179r1_current_footwear_projection_is_canonical_and_read_only(code, name, variant, variant_name, slot):
    """The fitted footwear is based on the actual equipped canonical name."""
    from app.domains.combat.appearance_120 import ridge_render_kit

    hero = SimpleNamespace(gender=SimpleNamespace(value="MALE"), appearance={"preset": "preset_m_wanderer_0"})
    shoes = item(code, "ARMOR", slot, 50)
    state = {"weaponCondition": 0}
    tracked = lambda items, saved_slot: None
    before = deepcopy(shoes)
    shown = ridge_render_kit(hero, [shoes], state, tracked, bell_model=True)
    assert [(p["code"], p["name"], p["slot"], p["condition"]) for p in shown["armor"]] == [(code, name, slot, 100)]
    assert shoes == before and state == {"weaponCondition": 0}
    shoes.genetics = {**shoes.genetics, "equipment160": variant, "custom_name": variant_name}
    shown = ridge_render_kit(hero, [shoes], state, tracked, bell_model=True)
    assert shown["armor"][0]["code"] == code
    assert shown["armor"][0]["name"] == variant_name
    shoes.durability = 0
    shown = ridge_render_kit(hero, [shoes], state, tracked, bell_model=True)
    assert shown["armor"][0]["condition"] == 0
    shoes.equipped_slot = None
    assert ridge_render_kit(hero, [shoes], state, tracked, bell_model=True)["armor"] == []


def accessory_row179d(code, slot, *, name=None, category="ARMOR", quantity=1, durability=80):
    return SimpleNamespace(id=code+":"+str(slot), template_code=code, category=category,
                           equipped_slot=slot, quantity=quantity, durability=durability,
                           max_durability=100, quality_score=80,
                           genetics={"custom_name": name} if name is not None else {})


def test_179r1_visual_accessories_are_exact_current_equipment_read_only():
    from app.domains.combat.appearance_120 import VISUAL_ACCESSORIES179D, visual_accessories179d, ridge_render_kit

    hero = SimpleNamespace(gender=SimpleNamespace(value="MALE"), appearance={"preset": "preset_m_wanderer_0"})
    items = [accessory_row179d(code, slot, name=name) for slot,(code,name) in VISUAL_ACCESSORIES179D.items()]
    before = deepcopy(items)
    loadout = gear.build_loadout(items, gear160=True, preparation166=True)
    expected = [{"code":code,"name":name,"slot":slot,"condition":80} for slot,(code,name) in VISUAL_ACCESSORIES179D.items()]
    assert visual_accessories179d(items) == expected
    state = {"weaponCondition": 0}
    tracked = lambda rows, slot: None
    ordinary = ridge_render_kit(hero, items, state, tracked, bell_model=True)
    visual = ridge_render_kit(hero, items, state, tracked, bell_model=True, visual_accessories=True)
    assert visual == ordinary | {"visualAccessories":expected}
    assert "visualAccessories" not in ordinary
    assert not any(p["code"]=="ridge_wind_cloak" for p in loadout["armor"])
    assert {p["code"] for p in loadout["armor"]} == {"whetstone_strap","rawhide_satchel"}
    assert loadout == gear.build_loadout(items, gear160=True, preparation166=True)
    assert items == before and state == {"weaponCondition":0}


@pytest.mark.parametrize(("slot","code","name"), [
    ("CLOAK","ridge_wind_cloak","Ветровая накидка"),
    ("BELT","whetstone_strap","Точильный ремень с костью"),
    ("BACK","rawhide_satchel","Укреплённая перемётная сума"),
])
def test_179r1_visual_accessory_rejects_bag_broken_alias_and_duplicate(slot,code,name):
    from app.domains.combat.appearance_120 import visual_accessories179d

    for row in [
        accessory_row179d(code,None,name=name),
        accessory_row179d(code,"MAIN_HAND",name=name),
        accessory_row179d(code,slot,name=name,category="TOOL"),
        accessory_row179d(code,slot,name=name,durability=0),
        accessory_row179d(code,slot,name=name,quantity=0),
        accessory_row179d(code,slot,name=name,quantity=2),
        accessory_row179d(code,slot,name=name+" (вариант)"),
    ]:
        before=deepcopy(row)
        assert visual_accessories179d([row]) == []
        assert row==before
    canonical = accessory_row179d(code,slot,name=name)
    variant=deepcopy(canonical);variant.genetics["equipment160"]="other_variant"
    invalid=deepcopy(canonical);invalid.max_durability=0
    conflict=accessory_row179d("unknown_accessory",slot)
    assert visual_accessories179d([variant]) == []
    assert visual_accessories179d([invalid]) == []
    assert visual_accessories179d([canonical,conflict]) == []
    assert visual_accessories179d([canonical,deepcopy(canonical)]) == []
    # Wrong slot zero-quantity row cannot block the valid actual item.
    conflict.quantity=0
    assert visual_accessories179d([canonical,conflict])[0]["code"]==code
