import json
from pathlib import Path

import pytest

from app.domains.combat import enemies_063, gear_062, sandbox_061 as battle


def start(enemy):
    return battle.advance(battle.initial(), "start", gear_062.build_loadout([]), enemy)


@pytest.mark.parametrize("key",enemies_063.PROFILES)
def test_ordinary_profile_reloads_and_does_not_consume_gatekeeper_reward(key):
    state = json.loads(json.dumps(start(key)))
    view = battle.view(state)
    assert view["enemy"]["id"] == key
    assert view["enemy"]["name"] == enemies_063.PROFILES[key]["name"]
    assert view["enemy"]["maxHp"] == enemies_063.PROFILES[key]["hp"]
    result = battle.advance({**state, "enemyHp":1,"intent":"strike"}, "attack")
    assert result["status"] == "victory" and result["reward"] is None and not result["rewardEarned"]
    gatekeeper = battle.advance(result, "start", gear_062.build_loadout([]))
    win = battle.advance({**gatekeeper, "enemyHp":1}, "attack")
    assert win["reward"] == battle.REWARD


def test_bolotnik_dodge_heavy_opens_only_one_turn():
    initial = start("bog_wraith")
    assert initial["intent"] == "brace"
    windup = battle.advance(initial, "guard")
    assert windup["intent"] == "heavy"
    opened = battle.advance(windup, "dodge")
    guarded = battle.advance(windup, "guard")
    assert opened["hp"] == windup["hp"] and opened["opening"] and not guarded["opening"]
    assert any(e["type"]=="opening" for e in opened["turnEvents"])
    attack = battle.advance(opened, "attack")
    assert attack["enemyHp"] == opened["enemyHp"]-20 and not attack["opening"]


def test_mavka_drain_can_be_avoided_or_mitigated():
    windup = battle.advance(start("mavka"), "guard")
    vulnerable = battle.advance(windup, "attack")
    guarded = battle.advance(windup, "guard")
    dodged = battle.advance(windup, "dodge")
    assert vulnerable["curse"] == 1 and not guarded.get("curse") and not dodged.get("curse")
    assert next(e for e in vulnerable["turnEvents"] if e.get("source")=="curse")["amount"] == 13
    assert next(e for e in guarded["turnEvents"] if e.get("source")=="curse")["amount"] == 4
    assert not any(e.get("source")=="curse" for e in dodged["turnEvents"])
    assert battle.advance(vulnerable,"guard")["curse"] == 0


def test_leech_warning_poison_and_existing_antivenom():
    windup = battle.advance(start("pilot_leech"), "guard")
    assert "ядовитый" in battle.view(windup)["enemy"]["intent"]["label"]
    assert not battle.advance(windup, "guard").get("poison")
    bitten = battle.advance(windup,"attack")
    assert bitten["poison"] == 2
    # Antivenom still uses the R1 item-debit and event pipeline.
    cure = battle.advance(bitten,"use",consumable="antivenom",debit={"before":1,"after":0})
    assert any(e["type"]=="item_debit" for e in cure["turnEvents"])
    assert cure["poison"] == 0
    assert not any(e.get("source")=="poison" and e["type"]=="damage" for e in cure["turnEvents"])


def test_hunter_waits_in_counter_stance_and_is_open_next_turn():
    stance = battle.advance(start("pilot_marsh_hunter"),"guard")
    assert stance["intent"] == "brace"
    jab = battle.advance(stance, "attack")
    assert jab["enemyHp"] == stance["enemyHp"]
    assert any(e["type"]=="dodge" and e["target"]=="enemy" for e in jab["turnEvents"])
    heavy = battle.advance(stance, "heavy")
    assert any(e.get("source")=="counter" and e["type"]=="damage" for e in heavy["turnEvents"])
    wait = battle.advance(stance, "guard")
    assert wait["hp"] == stance["hp"]
    assert battle.advance(wait,"attack")["enemyHp"] < wait["enemyHp"]


def test_e3_canonical_ids_and_private_asset_manifest():
    root = Path(__file__).resolve().parents[2]
    data = json.loads((root/"game_data/monsters_bosses.json").read_text())
    existing = data["monsters"]
    assert all(key in existing for key in ("bog_wraith","mavka"))
    art = root/"frontend/src/combat061/art/e3"
    manifest = json.loads((art/"manifest.json").read_text())
    assert set(manifest) == set(enemies_063.PROFILES)
    for key, config in manifest.items():
        assert set(config["poses"]) == {"idle","warning","attack","defeated"}
        assert len({tuple(p["ground"]) for p in config["poses"].values()}) == 4
        for name, pose in config["poses"].items():
            assert (art/f"{key}-{name}.webp").stat().st_size == pose["bytes"] < 100_000
