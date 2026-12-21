"""Regression coverage for new story fights vs serialized legacy/other modes."""
import json
import unittest

from app.domains.combat import ridge_067 as fight


class StoryBalanceTest(unittest.TestCase):
    def states(self, foe, intent):
        legacy = next(fight.start(foe, hp=80, seed=seed, weapon_condition=28)
                      for seed in range(12)
                      if fight.view(fight.start(foe, hp=80, seed=seed))["enemy"]["intent"]["id"] == intent)
        current = fight.start(foe, hp=80, seed=legacy["seed"], weapon_condition=28, combat_balance=153)
        return json.loads(json.dumps(legacy)), json.loads(json.dumps(current))

    def test_tell_penalizes_blind_hit_but_does_not_change_raw_incoming_or_earned_opening(self):
        for foe, intent, counter in (("slope_wolf", "pounce", "cover"), ("bell_raven", "dive", "guard"),
                                     ("frost_wanderer", "freeze", "cover"), ("lost_watchman", "feint", "flank")):
            with self.subTest(foe=foe):
                old, new = self.states(foe, intent)
                self.assertEqual(old["enemyHp"], new["enemyHp"])
                self.assertNotEqual(fight.view(old)["enemy"]["intent"]["tip"], fight.view(new)["enemy"]["intent"]["tip"])
                for action in ("attack", "heavy"):
                    passive_old, passive_new = fight.advance(old, action), fight.advance(new, action)
                    damage_before = old["enemyHp"] - passive_old["enemyHp"]
                    self.assertEqual(new["enemyHp"] - passive_new["enemyHp"], damage_before // 2)
                    self.assertEqual(passive_new["hp"], passive_old["hp"])
                    self.assertEqual(passive_new["weaponCondition"], passive_old["weaponCondition"])
                defended = fight.advance(new, counter)
                self.assertTrue(defended["opening"])
                self.assertEqual(defended["hp"], new["hp"])
                for state in (old, new):
                    state["opening"] = True
                self.assertEqual(fight.advance(old, "heavy")["enemyHp"], fight.advance(new, "heavy")["enemyHp"])

    def test_no_boss_or_braced_guard_change_and_escape_available_with_no_stamina(self):
        for foe, intent in ((fight.BOSS, "listen"), ("boundary_guard", "brace")):
            old, new = self.states(foe, intent)
            for action in ("attack", "heavy", "guard"):
                actual = fight.advance(new, action)
                actual.pop("combatBalance")
                self.assertEqual(actual, fight.advance(old,action))
            new["stamina"] = 0
            self.assertEqual(fight.advance(new, "retreat")["status"], "retreated")
