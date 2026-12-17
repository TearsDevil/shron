"""Phase and turn contracts for the solo expedition, no DB required."""
import json
import unittest

from app.domains.combat import enemies_063, gatekeeper_063 as boss, gear_062, sandbox_061 as combat


def start():
    return combat.advance(combat.initial(), "start", gear_062.build_loadout([]), boss.ID)


class GatekeeperPhases(unittest.TestCase):
    def test_story_only_profile_and_real_telegraph(self):
        state = start()
        visible = combat.view(state)
        self.assertEqual(visible["enemy"]["id"], "gatekeeper")
        self.assertEqual(visible["enemy"]["phase"], {"number": 1, "label": "Страж переправы"})
        self.assertEqual(visible["enemy"]["intent"]["id"], "strike")
        self.assertEqual(visible["enemyProfiles"], [])
        self.assertNotIn(boss.ID, {x["id"] for x in gear_062.doctrines() + enemies_063.choices()})
        self.assertEqual(combat.initial(enemy_profile=boss.ID)["enemyProfile"], "pressure")
        training = combat.advance(combat.initial(),"start",gear_062.build_loadout([]),"bulwark")
        self.assertNotIn("phase", combat.view(training)["enemy"])
        self.assertEqual(combat.view(training)["enemy"]["intent"]["id"], "brace")

    def test_transitions_begin_from_announced_pattern_and_survive_reload(self):
        state = start()
        state["enemyHp"] = 96
        shield = combat.advance(state, "attack")
        projection = combat.view(shield)
        self.assertEqual(projection["enemy"]["phase"]["number"], 2)
        self.assertEqual(shield["phaseStep"], 0)
        self.assertIn("вызовет ответ", projection["enemy"]["tacticHint"])
        self.assertEqual(combat.view(json.loads(json.dumps(shield))), projection)
        self.assertEqual(combat.advance(shield,"guard")["intent"], "strike")
        shield["enemyHp"] = 46
        rage = combat.advance(shield, "attack")
        self.assertEqual(combat.view(rage)["enemy"]["phase"]["number"], 3)
        self.assertEqual(rage["intent"], "heavy")
        self.assertIn("потеряет опору", combat.view(rage)["enemy"]["tacticHint"])

    def test_shield_retaliates_on_heavy_not_guard(self):
        state = {**start(), "enemyHp": 90, "intent":"brace", "phaseStep": 0}
        hit = combat.advance(state, "heavy")
        self.assertLess(hit["hp"], state["hp"])
        self.assertTrue(any(e["source"] == "recoil" for e in hit["turnEvents"] if "source" in e))
        guarded = combat.advance(state, "guard")
        self.assertEqual(guarded["hp"], state["hp"])
        self.assertEqual(combat.view(guarded)["enemy"]["intent"]["id"], "strike")

    def test_rage_heavy_is_avoidable_and_frees_one_turn(self):
        state = {**start(), "enemyHp": 43, "intent": "heavy", "phaseStep": 0}
        dodged = combat.advance(state, "dodge")
        self.assertEqual(dodged["hp"], state["hp"])
        self.assertTrue(any(e["type"] == "opening" for e in dodged["turnEvents"]))
        self.assertTrue(combat.view(dodged)["enemy"]["opening"])
        self.assertEqual(combat.view(dodged)["enemy"]["intent"]["label"], "Теряет опору")
        hit = combat.advance(dodged, "attack")
        self.assertEqual(hit["hp"], dodged["hp"])
        self.assertGreater(dodged["enemyHp"]-hit["enemyHp"], 11)
        self.assertFalse(combat.view(hit)["enemy"]["opening"])
        self.assertEqual(hit["intent"], "strike")

    def test_story_outcomes_never_mint_training_mark(self):
        state = {**start(), "enemyHp":1, "intent":"brace", "phaseStep":1}
        win = combat.advance(state, "attack")
        self.assertEqual(win["status"], "victory")
        self.assertIsNone(win["reward"])
        self.assertFalse(win["rewardEarned"])
        self.assertEqual(combat.view(win)["enemy"]["pose"], "defeated")
        lose = combat.advance({**start(),"round":2, "hp":1}, "attack")
        self.assertEqual(lose["status"],"defeat")
        self.assertIn("улики сохранены", lose["lastEvent"])
        limit = combat.advance({**start(),"round":boss.TURN_LIMIT}, "guard")
        self.assertEqual(limit["status"], "retreated")
        self.assertNotIn("Учебный", limit["lastEvent"])
        off = combat.advance(start(), "retreat")
        self.assertEqual(off["status"], "retreated")
        self.assertIsNone(off["reward"])


if __name__ == "__main__":
    unittest.main()
