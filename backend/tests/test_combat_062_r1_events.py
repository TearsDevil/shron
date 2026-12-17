from app.domains.combat import gear_062 as gear, sandbox_061 as combat
from .test_combat_062 import profile_item


def start(doctrine="pressure", items=()):
    return combat.advance(combat.initial(), "start", gear.build_loadout(items), enemy_profile=doctrine)


def test_event_order_stamina_block_and_dodge_fit_exact_values():
    start_state = start()
    assert combat.view(start_state)["turnEvents"] == []
    guard = combat.advance(start_state, "guard")
    assert [(e["type"],e["amount"]) for e in guard["turnEvents"]] == [("block",10),("damage",5)]
    assert guard["turnEvents"][1]["before"] == 90 and guard["turnEvents"][1]["after"] == 85
    dodge = combat.advance(guard,"dodge")
    assert [(e["type"],e["amount"]) for e in dodge["turnEvents"]] == [("stamina",12),("dodge",25),("stamina",5)]
    assert dodge["hp"] == guard["hp"] and dodge["stamina"] == 53
    assert [e["id"] for e in dodge["turnEvents"]] == ["3:0","3:1","3:2"]


def test_actual_recoil_poison_per_element_wear_and_terminal_frames():
    coat = profile_item("hide_coat", "ARMOR", "BODY")
    buckler = profile_item("bark_buckler", "ARMOR", "OFF_HAND", durability=1)
    braced = start("bulwark", [coat,buckler])
    hit = combat.advance(braced,"heavy")
    assert any(e["type"]=="damage" and e["target"]=="player" and e["source"]=="recoil" for e in hit["turnEvents"])
    wear = [e for e in hit["turnEvents"] if e["type"]=="wear"]
    assert {e["slot"]:(e["before"],e["after"]) for e in wear} == {"BODY":(100,91),"OFF_HAND":(2,0)}
    assert gear.effective(hit["loadout"], hit["condition"])[1]>0
    poison = combat.advance({**braced,"intent":"heavy"}, "attack")
    assert any(e["type"]=="poison" and e["after"]==2 for e in poison["turnEvents"])
    cure = combat.advance(poison,"use",consumable="antivenom")
    assert not any(e["type"]=="damage" and e["source"]=="poison" for e in cure["turnEvents"])
    assert cure["turnEvents"][0]["type"]=="poison" and cure["turnEvents"][0]["after"]==0

    victory = combat.advance({**start(), "enemyHp":1}, "attack")
    assert victory["turnEvents"][-1]["type"]=="victory"
    assert [e["amount"] for e in victory["turnEvents"] if e["type"]=="damage"]==[1]
    defeat = combat.advance({**start(), "hp":1}, "guard")
    assert defeat["turnEvents"][-1]["type"]=="defeat"
    assert [e["amount"] for e in defeat["turnEvents"] if e["type"]=="damage"]==[1]


def test_bulwark_two_turn_setup_opens_one_safe_heavy():
    from app.domains.combat import gear_062, sandbox_061 as battle
    base = battle.advance(battle.initial(), "start", gear_062.build_loadout([]), enemy_profile="bulwark")
    # Brace, strike, brace; no flask or rare gear.
    for move in ("guard", "guard", "guard"):
        base = battle.advance(base, move)
    assert base["intent"] == "heavy" and base["flankPrepared"]
    opened = battle.advance(base, "dodge")
    assert battle.view(opened)["enemy"]["opening"]
    assert any(event["type"] == "opening" for event in opened["turnEvents"])
    hit = battle.advance(opened, "heavy")
    assert not battle.view(hit)["enemy"]["opening"]
    assert hit["enemyHp"] < opened["enemyHp"]
    assert all(event.get("source") != "recoil" for event in hit["turnEvents"])
