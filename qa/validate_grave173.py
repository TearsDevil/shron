"""Static validation of all authored 173 routes, not a combat simulation."""
import itertools
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
def data(file):
    return json.loads((ROOT / "game_data" / file).read_text(encoding="utf-8"))

def main():
    graph = data("graveyard_173.json")
    catalog = data("materials_genes.json")["materials"]
    recipes = data("recipes_riddles.json")["recipes"]
    scenes = {s["id"]: s for s in graph["scenes"]}
    endings = {e["id"]: e for e in graph["endings"]}
    clues = set(graph["clues"])
    assert len(scenes) == len(graph["scenes"]) == 12
    assert len(endings) == len(graph["endings"]) == 3
    assert len(clues) >= 5
    assert graph["start_scene"] in scenes
    assert graph["hidden_clue"] in clues
    assert len([c for s in scenes.values() for c in s["choices"] if c.get("hidden")]) == 1
    choices = {(s["id"], c["id"]) for s in scenes.values() for c in s["choices"]}
    assert len(choices) == sum(len(s["choices"]) for s in scenes.values())
    assert len({c["id"] for s in scenes.values() for c in s["choices"]}) == len(choices)
    delayed_ids = set()
    for scene in scenes.values():
        for choice in scene["choices"]:
            assert set(choice["clues"]) <= clues
            assert choice["label"] and choice["result_text"]
            if choice.get("hidden"):
                assert choice["requirements"] and graph["hidden_clue"] in choice["clues"]
            elif graph["hidden_clue"] in choice["clues"]:
                raise AssertionError("Hidden clue exposed by a visible action.")
            for effect in choice["effects"]:
                if effect["type"] == "supply_gain":
                    assert all(code in catalog and 0 < qty <= 3 for code, qty in effect["materials"].items())
                if effect["type"] == "delayed":
                    assert effect["id"] not in delayed_ids
                    delayed_ids.add(effect["id"])
                    assert effect["at"] in scenes and effect["at"] > scene["id"]
                    assert effect["flag"].startswith("FLAG_173_")
                    assert effect["text"]
    assert len(delayed_ids) >= 2
    for ending in endings.values():
        reward = ending["reward"]
        assert reward["recipe"] in recipes
        assert all(code in catalog and 0 < qty <= 3 for code, qty in reward["materials"].items())
        assert 0 <= ending["trust"] <= 2
        assert ending["chronicle_text"] and ending["description"]
    seen = set()
    reached = set()
    found = set()
    paths = []
    profiles = []
    capabilities = ["PROFESSION_CRAFTSMAN", "PROFESSION_TRACKER", "EQUIP_LIGHT_SOURCE"]
    assert all(c.startswith("FLAG_173_") or c in capabilities
               for s in scenes.values() for choice in s["choices"] for c in choice["requirements"])

    def walk(scene, flags, delayed, held, visited, gear, fight, reported, counter):
        assert scene not in visited, ("cycle", visited, scene)
        flags = flags | {e["flag"] for e in delayed if e.get("at") == scene}
        spec = scenes[scene]
        allowed = [c for c in spec["choices"] if set(c["requirements"]) <= flags | gear]
        assert allowed, ("dead end", scene, flags, gear)
        for choice in allowed:
            seen.add((scene, choice["id"]))
            cl = held | set(choice["clues"])
            cf = flags | set(choice["set_flags"])
            new_fight = fight or choice.get("action") == "fight"
            new_report = reported or choice.get("action") == "report"
            if end := choice.get("ending_id"):
                assert end in endings and choice["next_scene"] is None
                assert len(visited) + 1 == len(scenes)
                assert new_fight and new_report and "smeltery" in cl
                assert "signature" in cl and "grave" in cl and "forge_stamp" in cl
                assert len(cl) >= 5
                reached.add(end)
                counter[end] = counter.get(end, 0) + 1
                found.update(cl)
                paths.append(len(visited) + 1)
                continue
            next_scene = choice["next_scene"]
            assert next_scene in scenes
            if spec["location"] != scenes[next_scene]["location"]:
                action = "depart" if spec["location"] == "home" else "home"
                assert choice.get("action") == action
            walk(next_scene, cf, [*delayed, *[e for e in choice["effects"] if e["type"] == "delayed"]],
                 cl, visited + [scene], gear, new_fight, new_report, counter)

    for mask in itertools.product((False, True), repeat=len(capabilities)):
        gear = {name for name, enabled in zip(capabilities, mask) if enabled}
        outcomes = {}
        walk(graph["start_scene"], set(), [], set(), [], gear, False, False, outcomes)
        assert set(outcomes) == set(endings), (gear, outcomes)
        profiles.append((sorted(gear), sum(outcomes.values())))
    assert seen == choices, ("unreachable actions", choices - seen)
    assert reached == set(endings)
    assert found == clues
    assert all(n == 12 for n in paths)
    print(f"{len(scenes)} stages / {len(choices)} choices / {len(clues)} clues / {len(endings)} endings.")
    print(f"{len(paths)} complete paths over {len(profiles)} capability profiles; no cycle, dead end or unreachable action; all paths reach battle and report.")
    for gear, count in profiles:
        print(f"  {', '.join(gear) if gear else 'No special capabilities'}: {count} paths, all endings.")

if __name__ == "__main__":
    main()
