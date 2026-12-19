import json
import unittest
from itertools import product

from app.domains.world.ridge_weather067 import initial_weather, step_weather, weather_choices, weather_hud


def ids(state, **flags):
    return {item["id"] for item in weather_choices(state, **flags)}


class WeatherTests(unittest.TestCase):
    def test_routes_deterministic_and_immutable_across_json_reload(self):
        start = initial_weather()
        high = step_weather(start, "ridge_high")
        low = step_weather(start, "ridge_low")
        self.assertEqual(start, initial_weather())
        self.assertEqual(high, step_weather(json.loads(json.dumps(start)), "ridge_high"))
        self.assertEqual((high["heat"], high["pace"], high["visibility"], high["noise"]),
                         (2, 2, "clear", "loud"))
        self.assertEqual((low["heat"], low["pace"], low["visibility"], low["noise"]),
                         (4, 1, "concealed", "quiet"))
        self.assertEqual(weather_hud(high)["wind"], "gust")

    def test_gust_changes_tradeoff_and_windproof_does_not_erase_risk(self):
        gust = step_weather(initial_weather(), "ridge_low")
        exposed = step_weather(gust, "ridge_high")
        heavy = step_weather(gust, "ridge_high", burdened=True)
        protected = step_weather(gust, "ridge_high", windproof=True)
        self.assertEqual((exposed["heat"], heavy["heat"], protected["heat"]), (1, 0, 2))
        self.assertEqual((exposed["visibility"], exposed["noise"]), ("limited", "audible"))
        self.assertEqual(step_weather(gust, "ridge_low", burdened=True)["heat"], 3)
        self.assertEqual(step_weather(gust, "ridge_low", burdened=True, windproof=True)["heat"], 4)

    def test_shelter_is_finite_per_leg_and_does_not_reroll_weather(self):
        gust = step_weather(initial_weather(), "ridge_high")
        self.assertNotIn("ridge_high", ids(gust))
        self.assertIn("ridge_shelter", ids(gust))
        restored = step_weather(gust, "ridge_shelter")
        self.assertEqual((restored["heat"], restored["pace"], restored["windIndex"]), (4, 2, 1))
        self.assertTrue(restored["sheltered"])
        with self.assertRaisesRegex(ValueError, "ridge_weather_action_unavailable"):
            step_weather(restored, "ridge_shelter")
        self.assertIn("ridge_high", ids(restored))
        self.assertIn("ridge_shelter", ids(step_weather(restored, "ridge_high")))

    def test_invalid_and_exhausted_do_not_write_but_escape_always_works(self):
        for heat, wind_index, sheltered, burdened, windproof in product(
                range(5), range(6), (False, True), (False, True), (False, True)):
            state = {**initial_weather(), "heat": heat, "windIndex": wind_index, "sheltered": sheltered}
            flags = {"burdened": burdened, "windproof": windproof}
            self.assertTrue({"ridge_low", "home"} <= ids(state, **flags))
            if heat == 0:
                self.assertNotIn("ridge_high", ids(state, **flags))
                with self.assertRaises(ValueError):
                    step_weather(state, "ridge_high", **flags)
            with self.assertRaises(ValueError):
                step_weather(state, "invalid", **flags)
            arrived = step_weather(state, "home", **flags)
            self.assertTrue(arrived["returned"])
            self.assertEqual(arrived["pace"], state["pace"])
            self.assertEqual(step_weather(arrived, "home"), arrived)
            self.assertEqual(state["heat"], heat)

    def test_hp_inventory_and_clues_are_outside_weather_state(self):
        protected_fields = {"hp", "clues", "supplies", "coins", "loot", "inventory"}
        step = step_weather(initial_weather(), "ridge_low")
        self.assertFalse(protected_fields & step.keys())


if __name__ == "__main__":
    unittest.main()


def test_detour_shows_real_warmth_cost_and_quiets_path():
    from app.domains.world.ridge_weather067 import detour
    state=step_weather(initial_weather(),"ridge_high")
    result=detour(state)
    assert result["heat"]==state["heat"]-1
    assert result["noise"]=="quiet" and result["visibility"]=="concealed" and result["sheltered"]
    assert detour(state,windproof=True)["heat"]==state["heat"]
    assert detour(result)==result
    assert step_weather(result,"home")["returned"]
