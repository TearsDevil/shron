import json
import unittest

from app.domains.combat import ridge_067 as battle


def adaptive(route, plan, seed):
    state = battle.start(battle.BOSS, hp=76, route=route, style="quick", seed=seed)
    reached = {1}
    while state["status"] == "active":
        shown = battle.view(state)
        intent = shown["enemy"]["intent"]["id"]
        enabled = {a["id"] for a in shown["actions"] if a["enabled"]}
        action = "heavy" if (shown["opening"] or intent == "rest") and "heavy" in enabled else plan.get(intent, "attack")
        state = battle.advance(json.loads(json.dumps(state)), action if action in enabled else "guard")
        reached.add(state["phase"])
    return state, reached


class DryRidgeBattleTests(unittest.TestCase):
    def test_two_distinct_weapon_free_plans_all_seeds(self):
        plans = [
            ("ledge", {"listen": "lure", "swing": "guard", "bell": "lure", "rampage": "flank"}),
            ("shelter", {"listen": "flank", "swing": "flank", "bell": "cover", "rampage": "cover"}),
        ]
        for route, plan in plans:
            for seed in range(12):
                with self.subTest(route=route, seed=seed):
                    state, reached = adaptive(route, plan, seed)
                    self.assertEqual(state["status"], "victory")
                    self.assertEqual(reached, {1, 2, 3})
                    self.assertGreaterEqual(state["hp"], 30)
                    self.assertLessEqual(state["revision"], 13)

    def test_distinct_mob_intent_sequences_and_individual_opening(self):
        sequence = set()
        for foe, (_, _, intents) in battle.PROFILES.items():
            if foe == battle.BOSS:
                continue
            state = battle.start(foe, hp=90)
            self.assertGreaterEqual(len(set(intents)), 3)
            self.assertNotIn(intents, sequence)
            sequence.add(intents)
            intent = battle.view(state)["enemy"]["intent"]
            correct_counter = {"pounce": "cover", "screech": "cover", "brace": "flank", "freeze": "cover", "thrust": "guard"}
            self.assertTrue(intent["label"] and intent["tip"])
            countered = battle.advance(state, correct_counter[intent["id"]])
            self.assertTrue(countered["opening"])
            self.assertEqual(countered["hp"], 90)
        self.assertEqual(len(sequence), 5)

    def test_blind_guard_or_attack_not_universal(self):
        for strategy in ("guard", "cover", "attack", "heavy"):
            wins = 0
            for seed in range(12):
                state = battle.start(battle.BOSS, hp=76, seed=seed)
                while state["status"] == "active":
                    valid = {a["id"] for a in battle.view(state)["actions"] if a["enabled"]}
                    state = battle.advance(state, strategy if strategy in valid else "guard")
                self.assertLessEqual(state["revision"], 30)
                wins += state["status"] == "victory"
            self.assertLess(wins, 12)

    def test_serialization_and_retreated_state_are_isolated(self):
        state = battle.start(battle.BOSS, hp=76)
        retry = json.loads(json.dumps(state))
        next_ = battle.advance(state, "lure")
        self.assertEqual(state, retry)
        self.assertEqual(next_, battle.advance(retry, "lure"))
        self.assertEqual(next_["revision"], 1)
        retreated = battle.advance(next_, "retreat")
        self.assertEqual(retreated["status"], "retreated")
        with self.assertRaises(ValueError):
            battle.advance(retreated, "attack")
        self.assertTrue(all(not a["enabled"] for a in battle.view(retreated)["actions"]))

    def test_protect_phase_boundaries_and_simultaneous_defeat(self):
        state = battle.start(battle.BOSS, hp=76)
        state.update(enemyHp=85, opening=True)
        next_ = battle.advance(state, "heavy")
        self.assertEqual((next_["enemyHp"], next_["phase"], next_["phaseTurn"]), (84, 2, 0))
        state.update(enemyHp=1, phase=3, hp=1)
        next_ = battle.advance(state, "attack")
        self.assertEqual(next_["status"], "defeat")


if __name__ == "__main__":
    unittest.main()
