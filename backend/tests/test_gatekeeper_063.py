"""Phase and turn contracts for the solo expedition, no DB required."""
import json
import unittest
from types import SimpleNamespace

from app.domains.combat import enemies_063, gatekeeper_063 as boss, gear_062, sandbox_061 as combat


def start(seed=None, kit=()):
    state = combat.advance(combat.initial(), "start", gear_062.build_loadout(kit), boss.ID, enemy_seed=seed or 0)
    if seed is None:  # Existing in-flight save, before the tagged AI was added.
        state.pop(boss.AI_KEY)
        state.update(intent="strike", pose="idle")
    return state


class GatekeeperPhases(unittest.TestCase):
    def test_story_only_profile_and_real_telegraph(self):
        state = start()
        visible = combat.view(state)
        self.assertEqual(visible["enemy"]["id"], "gatekeeper")
        self.assertEqual(visible["enemy"]["phase"], {"number": 1, "label": "Страж переправы"})
        self.assertEqual(visible["enemy"]["intent"]["id"], "strike")
        self.assertIn("палицей", visible["enemy"]["intent"]["label"])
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

    def test_brace_retaliates_on_heavy_not_guard(self):
        state = {**start(), "enemyHp": 90, "intent":"brace", "phaseStep": 0}
        hit = combat.advance(state, "heavy")
        self.assertLess(hit["hp"], state["hp"])
        self.assertIn("корневой палицей", hit["lastEvent"])
        self.assertNotIn("щит", hit["lastEvent"])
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


class GatekeeperR1(unittest.TestCase):
    def test_seeded_intent_persists_and_is_not_a_counterpick(self):
        state = start(7)
        saved = json.loads(json.dumps(state))
        shown = combat.view(state)
        self.assertEqual(combat.view(saved), shown)
        self.assertNotIn(boss.AI_KEY, shown)  # Internal RNG state is never sent to client.
        attacked = combat.advance(state, "attack")
        guarded = combat.advance(saved, "guard")
        self.assertEqual(state, saved)  # pure computation, immutable input
        self.assertEqual(attacked[boss.AI_KEY], guarded[boss.AI_KEY])
        self.assertEqual(combat.view(attacked)["enemy"]["intent"], combat.view(guarded)["enemy"]["intent"])

    def test_all_phrases_have_a_window_and_no_double_heavy_even_across_phases(self):
        starts = set()
        for seed in range(24):
            for phase in boss.PHRASES:
                state = start(seed)
                state[boss.AI_KEY].update(phase=0, step=-1)
                previous = "heavy"  # Transition after a just-resolved heavy.
                seen = []
                for _ in range(16):
                    intent = boss.next_intent(state, phase, previous=previous)
                    self.assertFalse(intent == previous == "heavy")
                    self.assertTrue(phase != 3 or previous != "heavy" or not seen or intent == "brace")
                    previous = intent
                    seen.append(intent)
                self.assertTrue(all("brace" in seen[i:i+7] for i in range(len(seen)-6)))
                starts.add(tuple(seen[:4]))
        self.assertGreater(len(starts), 4)

    def test_reported_universal_blind_cycle_loses(self):
        def weapon(code, category, slot):
            return SimpleNamespace(id=code, template_code=code, category=category, equipped_slot=slot,
                                   durability=100, max_durability=100, quantity=1, quality_score=65, genetics={})
        loadouts = [
            [weapon("iron_cleaver","WEAPON","MAIN_HAND")],
            [weapon("hunter_spear","WEAPON","MAIN_HAND"),weapon("hide_coat","ARMOR","BODY")],
            [weapon("marsh_crusher","WEAPON","MAIN_HAND"),weapon("bark_buckler","ARMOR","OFF_HAND")],
            [weapon("knotted_cudgel","WEAPON","MAIN_HAND"),weapon("bast_lapti","ARMOR","FEET")],
        ]
        moves = ("heavy", "guard", "attack", "guard", "attack", "dodge")

        def loop(state):
            for n in range(boss.TURN_LIMIT):
                if state["status"] != "active":
                    break
                command = moves[n % len(moves)]
                if combat.reason(state, command):
                    return "unaffordable"
                state = combat.advance(state,command)
            return state["status"]

        self.assertEqual([loop(start(None,k)) for k in loadouts], ["victory"]*4)
        for seed in (0, 1, 7, 17, 42, 123, 271, 901):
            self.assertNotEqual([loop(start(seed,k)) for k in loadouts], ["victory"]*4)


if __name__ == "__main__":
    unittest.main()
