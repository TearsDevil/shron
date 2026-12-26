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
            if foe in (battle.BOSS, battle.LESHY, battle.KEEPER, battle.SCRIBE):  # three-phase bosses have their own native tests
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

    def test_supply_budget_caps_and_can_be_rehydrated(self):
        for kit in ({"tonic": 4}, {"field_wrap": -1}, {"tonic": True}, {"other": 1}):
            with self.assertRaises(ValueError):
                battle.start(battle.BOSS, hp=68, supplies=kit)
        state = battle.start("slope_wolf", hp=68, seed=3, supplies={"field_wrap": 1, "tonic": 1})
        with self.assertRaises(ValueError):
            battle.advance(state, "field_wrap")
        state["hp"] = 30
        first = battle.advance(json.loads(json.dumps(state)), "field_wrap")
        self.assertEqual((first["hp"], first["supplies"]["field_wrap"]), (46, 0))
        self.assertEqual(state["supplies"]["field_wrap"], 1)
        with self.assertRaises(ValueError):
            battle.advance(first, "field_wrap")
        second = battle.advance(first, "tonic")
        self.assertEqual((second["hp"], second["supplies"]["tonic"]), (53, 0))
        dead = battle.advance(battle.start(battle.BOSS, hp=1, supplies={"tonic": 1}), "heavy")
        with self.assertRaises(ValueError):
            battle.advance(dead, "tonic")
        restart = battle.start(battle.BOSS, hp=68, supplies={})
        self.assertEqual((restart["revision"], restart["phase"]), (0, 1))
        self.assertNotIn("tonic", {a["id"] for a in battle.view(restart)["actions"]})

    def test_dodge_cost_and_no_area_attack_immunity(self):
        for style, cost in (("quick", 3), ("balanced", 5), ("heavy", 7)):
            state = battle.start("slope_wolf", hp=68, style=style)
            after = battle.advance(state, "dodge")
            self.assertEqual((after["hp"], after["stamina"], after["opening"]), (68, 40-cost, True))
        state = battle.start(battle.BOSS, hp=68)
        state["phase"] = 2
        self.assertEqual(battle.view(state)["enemy"]["intent"]["id"], "bell")
        self.assertEqual(battle.advance(state, "dodge")["hp"], 45)
        self.assertEqual(battle.advance(state, "cover")["hp"], 68)
        del state["supplies"]
        self.assertNotIn("field_wrap", {a["id"] for a in battle.view(state)["actions"]})

    def test_prepared_blind_cycle_regression_and_legacy_rules(self):
        wins = {True: 0, False: 0}
        cycle = ("heavy", "heavy", "tonic", "cover")
        for corrected in wins:
            for seed in range(12):
                state = battle.start(battle.BOSS, hp=100, seed=seed, route="shelter", style="heavy",
                                     supplies={"field_wrap": 1, "tonic": 2})
                if not corrected:
                    del state["readableGuard"]
                while state["status"] == "active":
                    enabled = {a["id"] for a in battle.view(state)["actions"] if a["enabled"]}
                    step = cycle[state["revision"] % len(cycle)]
                    state = battle.advance(state, step if step in enabled else "guard")
                wins[corrected] += state["status"] == "victory"
        self.assertEqual(wins[False], 12)
        self.assertLess(wins[True], 12)

    def test_weapon_break_and_charge_survive_serialization(self):
        state = battle.start("slope_wolf", hp=68, seed=3, style="heavy", weapon_condition=1)
        after = battle.advance(state, "heavy")
        self.assertEqual(state["weaponCondition"], 1)
        self.assertEqual(battle.view(after)["player"]["weaponCondition"], 0)
        restored = json.loads(json.dumps(after))
        unarmed = battle.advance(restored, "attack")
        self.assertEqual(unarmed["weaponCondition"], 0)
        self.assertEqual(restored["enemyHp"] - unarmed["enemyHp"], 12)
        with self.assertRaises(ValueError):
            battle.start("slope_wolf", hp=68, weapon_condition=-1)


if __name__ == "__main__":
    unittest.main()
