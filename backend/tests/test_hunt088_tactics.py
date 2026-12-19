"""Pure behavior regression, with no database or network."""
import json
import unittest

from app.domains.combat import hunt_tactics_088 as hunt, ridge_067 as ridge
from app.domains.world import hunt087


class HuntTacticsTests(unittest.TestCase):
    def test_exact_roster_without_bosses_and_rest_is_open(self):
        self.assertEqual(hunt.PROFILES.keys(), hunt087.REGIONS.keys())
        self.assertEqual(len(hunt.PROFILES), 9)
        for foe in hunt.PROFILES:
            self.assertEqual(hunt.rule(foe,"rest","attack",False,12,"blunt"),(12,False,0))
            self.assertFalse(hunt.live({},foe))

    def test_each_counter_opens_exactly_the_next_turn(self):
        for foe,(intent,action,hint) in hunt.PROFILES.items():
            with self.subTest(foe=foe):
                self.assertIn(hint,hunt.hint(foe,intent,False))
                self.assertTrue(hunt.rule(foe,intent,action,False,0,"blunt")[1])
                self.assertEqual(hunt.rule(foe,intent,"attack",True,12,"blunt"),(17,False,0))

    def test_guard_piercing_and_heavy_counter(self):
        light=hunt.rule("boundary_guard","brace","attack",False,12,"blunt")
        pierce=hunt.rule("boundary_guard","brace","attack",False,12,"pierce")
        self.assertGreater(pierce[0],light[0])
        self.assertGreater(hunt.rule("lost_watchman","feint","heavy",False,21,"blunt")[2],0)

    def test_only_new_hunts_activate_profile_and_serialize(self):
        prior=ridge.start("slope_wolf",hp=100)
        fresh=hunt087.combat_initial("slope_wolf","cautious","contact",hp=100,stamina=93,
                                     max_hp=100,max_stamina=100)
        self.assertNotIn(hunt.KEY,prior)
        self.assertEqual(fresh["enemyHp"],prior["enemyHp"])
        self.assertNotEqual(ridge.view(fresh)["enemy"]["intent"]["tip"],ridge.view(prior)["enemy"]["intent"]["tip"])
        self.assertEqual(ridge.advance(fresh,"dodge"),ridge.advance(json.loads(json.dumps(fresh)),"dodge"))
        self.assertTrue(ridge.advance(fresh,"dodge")["opening"])


if __name__=="__main__":
    unittest.main()
