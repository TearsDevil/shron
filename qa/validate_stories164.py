"""Publication gate for adapted solo adventure data; no DB, client or RNG.

Validate exact schema, native catalogue values and art, graph DAG and every
condition-reachable node/choice/ending. External capabilities are immutable
per traversal; all flag checks are evaluated on each actual path.
"""
from collections import defaultdict
from itertools import product
from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parents[1]
ASSET_ROOT = ROOT / "frontend/public"
DATA = ROOT / "game_data"
ID = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,63}\Z")
TEXT_BAD = re.compile(r"[{}<>\x00-\x08\x0b-\x1f\x7f]|\b(?:PROPOSED|FLAG_164_|END_164_|RWD_164_|HOOK_164_)\b")
CAPABILITIES = {
    "EQUIP_ARMOR", "EQUIP_LIGHT_SOURCE", "EQUIP_MEDICINE", "EQUIP_ANTIVENOM", "EQUIP_TOOL",
    "EQUIP_WARD", "EQUIP_WEAPON",
    "PROFESSION_CRAFTSMAN", "PROFESSION_HERBALIST", "PROFESSION_TRACKER",
}
OUTCOMES = {"fatal", "captured_fatal", "cursed_fatal", "costly", "bittersweet", "jackpot",
            "good", "costly_failure", "bad_delayed", "ambiguous", "jackpot_max",
            "delayed", "dark", "trade"}
SLOTS = {"MAIN_HAND", "OFF_HAND", "BODY", "BACK", "BOOTS", "BELT", "NECK", "CLOAK", "ANY"}
MATERIALS = set(json.loads((DATA / "materials_genes.json").read_text())["materials"])
GEAR = {item["id"] for item in json.loads((DATA / "equipment160.json").read_text())["items"]}
REGIONS = {row["id"] for row in json.loads((DATA / "expeditions_045.json").read_text())["regions"]}
NEW_195 = {"ADV_164_09_FLOUR", "ADV_164_10_REEDS", "ADV_164_11_AXE", "ADV_164_12_ECHO", "ADV_164_13_THAW"}
WOUNDS = set(json.loads((DATA / "expeditions_045.json").read_text())["wounds"])

def check(test, why):
    if not test:
        raise ValueError(why)

def fields(row, required, optional=()):
    check(isinstance(row, dict), "expected mapping")
    keys = set(row)
    check(set(required) <= keys <= set(required) | set(optional),
          f"unexpected keys {keys ^ set(required)}")

def ident(value):
    check(isinstance(value, str) and ID.fullmatch(value), f"invalid id {value!r}")

def literal(value, max_length=1200):
    check(isinstance(value, str) and 0 < len(value.strip()) <= max_length and not TEXT_BAD.search(value),
          f"nonliteral/oversized text {value!r}")

def int_range(value, low, high):
    check(type(value) is int and low <= value <= high, f"invalid amount {value!r}")

def material_bundle(value, cap):
    check(isinstance(value, dict) and value, "empty material bundle")
    for code, count in value.items():
        check(code in MATERIALS, f"unknown/protected resource {code}")
        int_range(count, 1, cap)
    check(sum(value.values()) <= cap, f"excess material bundle {value}")

def effect(row):
    check(isinstance(row, dict), "invalid effect")
    kind = row.get("type")
    if kind == "injury":
        fields(row, {"type", "severity"})
        check(row["severity"] in WOUNDS, "unknown wound")
    elif kind in {"poison", "bleed", "curse", "clear_story_poison"}:
        fields(row, {"type"})
    elif kind in {"stamina", "hp"}:
        fields(row, {"type", "delta"})
        int_range(row["delta"], -12 if kind == "stamina" else 1, 12 if kind == "stamina" else 15)
    elif kind == "medicine":
        fields(row, {"type", "code"})
        check(row["code"] in {"antivenom", "any"}, "unknown medicine")
    elif kind == "supply_loss":
        fields(row, {"type", "quantity"})
        int_range(row["quantity"], 1, 3)
    elif kind == "supply_gain":
        fields(row, {"type", "materials"})
        material_bundle(row["materials"], 2)
    elif kind == "gear_damage":
        fields(row, {"type", "slot", "amount"})
        check(row["slot"] in SLOTS, "unknown equip slot")
        int_range(row["amount"], 1, 8)
    elif kind == "delayed":
        fields(row, {"type", "id", "text"})
        ident(row["id"])
        literal(row["text"])
    elif kind == "delayed_poison":
        fields(row, {"type", "onset"})
        int_range(row["onset"], 1, 1)
    else:
        raise ValueError(f"unknown effect {kind}")

def validate_effects(effects):
    check(isinstance(effects, list) and len(effects) <= 6, "invalid effects list")
    for row in effects:
        effect(row)

def validate_reward(row, sid):
    fields(row, set(), {"materials", "gear", "spark", "fallback_materials", "recipe"})
    check(row, "empty reward")
    for key in ("materials", "fallback_materials"):
        if key in row:
            material_bundle(row[key], 10)
    if "recipe" in row:
        check(row["recipe"]=="antivenom" and sid=="ADV_164_01_EXTRA_SEAT" and
              row["recipe"] in json.loads((DATA/"recipes_riddles.json").read_text())["recipes"],
              "recipe must be an existing learned recipe in story 01")
    if "gear" in row:
        check(row["gear"] in GEAR, "unknown gear")
        check("spark" not in row, "gear/spark exclusive")
        check(row.get("materials") or row.get("fallback_materials"), "gear reward needs valid substitutes")
    if "spark" in row:
        check(row["spark"] is True and sid in {"ADV_164_05_LAST_FIRE", "ADV_164_13_THAW"} and "fallback_materials" in row
              and "materials" not in row, "spark can only substitute a capped reward in 05 or 13")
    check(("spark" in row or "gear" in row or "fallback_materials" not in row),
          "orphan fallback reward")

def validate_story(story):
    fields(story, {"id", "title", "description", "region", "art", "start_scene", "scenes", "endings"})
    sid = story["id"]
    ident(sid)
    literal(story["title"], 120)
    literal(story["description"], 280)
    check(story["region"] in REGIONS, f"unknown region {story['region']}")
    art = story["art"]
    check(isinstance(art, str) and art.startswith("/assets/") and ".." not in art
          and art.lower().endswith((".webp", ".png", ".jpg", ".jpeg")) and (ASSET_ROOT / art[1:]).is_file(),
          f"missing actual art {art}")
    scenes, ends = story["scenes"], story["endings"]
    check(isinstance(scenes, list) and 1 <= len(scenes) <= 12, "invalid scenes")
    check(isinstance(ends, list) and 2 <= len(ends) <= 16, "invalid endings")
    sids, eids = (set(row["id"] for row in values) for values in (scenes, ends))
    check(len(sids) == len(scenes) and len(eids) == len(ends), "duplicate identifiers")
    check(story["start_scene"] in sids, "entry absent")
    seen_choices, set_flags, required_flags = set(), set(), set()
    edges, all_caps, endings = defaultdict(set), set(), {e["id"]: e for e in ends}
    for ending in ends:
        fields(ending, {"id", "title", "description", "chronicle_text", "outcome_type", "effects"}, {"reward"})
        ident(ending["id"])
        for attr in ("title", "description", "chronicle_text"):
            literal(ending[attr])
        check(ending["outcome_type"] in OUTCOMES, "invalid outcome type")
        validate_effects(ending["effects"])
        if "reward" in ending:
            validate_reward(ending["reward"], sid)
            check("fatal" not in ending["outcome_type"], "fatal reward")
    for scene in scenes:
        fields(scene, {"id", "title", "text", "choices"})
        ident(scene["id"])
        literal(scene["title"], 120)
        literal(scene["text"])
        check(isinstance(scene["choices"], list) and (2 <= len(scene["choices"]) <= 4 if sid in NEW_195 else len(scene["choices"]) == 4), "invalid choice count")
        for choice in scene["choices"]:
            fields(choice, {"id", "label", "result_text", "requirements", "effects", "set_flags",
                            "next_scene", "ending_id"}, {"warning"})
            ident(choice["id"])
            check(choice["id"] not in seen_choices, "duplicate choice")
            seen_choices.add(choice["id"])
            literal(choice["label"], 180)
            literal(choice["result_text"])
            reqs, flags = choice["requirements"], choice["set_flags"]
            check(isinstance(reqs, list) and isinstance(flags, list) and len(reqs) <= 8 and len(flags) <= 8,
                  "rules must be bounded")
            for r in reqs + flags:
                ident(r)
            check(len(set(reqs)) == len(reqs) and len(set(flags)) == len(flags), "duplicate flag")
            check(all(r in CAPABILITIES or r.startswith("FLAG_164_") for r in reqs), "unknown requirement")
            check(all(f.startswith("FLAG_164_") for f in flags), "unknown flag")
            required_flags.update(r for r in reqs if r.startswith("FLAG_"))
            all_caps |= set(reqs) & CAPABILITIES
            set_flags.update(flags)
            validate_effects(choice["effects"])
            for medicine in (m for m in choice["effects"] if m["type"] == "medicine"):
                check(("EQUIP_ANTIVENOM" if medicine["code"] == "antivenom" else "EQUIP_MEDICINE") in reqs,
                      "consumable use without requirement")
            nxt, ending = choice["next_scene"], choice["ending_id"]
            check((nxt in sids and ending is None) or (nxt is None and ending in eids), "bad destination")
            if nxt:
                edges[scene["id"]].add(nxt)
            needs_warning = ending is not None and "fatal" in endings[ending]["outcome_type"]
            needs_warning |= any(f["type"] in {"injury", "poison", "delayed_poison", "curse", "bleed"} for f in choice["effects"])
            if "warning" in choice:
                literal(choice["warning"], 180)
            check(not needs_warning or "warning" in choice, f"missing danger warning {choice['id']}")
    check(required_flags <= set_flags, "requirement references unassigned flag")
    # Structural DAG rejects even unreachable cycles; never hide a bad transition by pruning it.
    visiting, done = set(), set()
    def dfs(node):
        check(node not in visiting, f"cycle through {node}")
        if node in done:
            return
        visiting.add(node)
        for dest in edges[node]:
            dfs(dest)
        visiting.remove(node)
        done.add(node)
    for node in sids:
        dfs(node)
    # Exhaustive profiles: the same available gear/professions must suffice for
    # every requirement along any given path; the player cannot gain capabilities
    # from pure flag mutation. Include the empty (unprepared) profile.
    scene_map = {s["id"]: s for s in scenes}
    caps = sorted(all_caps)
    reached_scene, reached_choice, reached_end = set(), set(), set()
    visited_total, path_total, max_length = 0, 0, 0
    for bits in product((False, True), repeat=len(caps)):
        external = frozenset(cap for cap, present in zip(caps, bits) if present)
        if "EQUIP_ANTIVENOM" in external and "EQUIP_MEDICINE" in caps and "EQUIP_MEDICINE" not in external:
            continue
        seen = set()
        def visit(node, flags, depth):
            nonlocal visited_total, path_total, max_length
            key = (node, flags)
            if key in seen:
                return
            seen.add(key)
            visited_total += 1
            max_length = max(depth, max_length)
            reached_scene.add(node)
            admissible = [c for c in scene_map[node]["choices"] if set(c["requirements"]) <= flags | external]
            check(admissible, f"dead end at {node} for {sorted(external)} and {sorted(flags)}")
            check(any(c["next_scene"] or "fatal" not in endings[c["ending_id"]]["outcome_type"] for c in admissible),
                  f"forced fatal decision at {sid} {node} {sorted(flags)} {sorted(external)}")
            for choice in admissible:
                reached_choice.add(choice["id"])
                newflags = flags | frozenset(choice["set_flags"])
                if choice["next_scene"]:
                    visit(choice["next_scene"], newflags, depth + 1)
                else:
                    reached_end.add(choice["ending_id"])
                    path_total += 1
        visit(story["start_scene"], frozenset(), 1)
    check(reached_scene == sids, f"unreachable scenes: {sids - reached_scene}")
    check(reached_choice == seen_choices, f"unreachable choices: {seen_choices - reached_choice}")
    check(reached_end == eids, f"unreachable endings: {eids - reached_end}")
    # Re-check all choices/endings with a living 100-HP hero, no armor
    # reduction, and every legitimate capability; injury-only early death
    # must not render an otherwise graph-reachable ending inaccessible.
    wounds = json.loads((DATA / "expeditions_045.json").read_text())["wounds"]
    living_choices, living_endings = set(), set()
    maximum_materials=0
    def living(node, flags, hp, gained):
        nonlocal maximum_materials
        for c in scene_map[node]["choices"]:
            if not set(c["requirements"]) <= flags | all_caps:
                continue
            living_choices.add(c["id"])
            health, loot=hp,gained
            for effect in c["effects"]:
                if effect["type"]=="injury":
                    health -= wounds[effect["severity"]]
                if effect["type"]=="hp":
                    health=min(100,health+effect["delta"])
                if effect["type"]=="supply_gain":
                    loot+=sum(effect["materials"].values())
            if c["ending_id"]:
                living_endings.add(c["ending_id"])
                reward=endings[c["ending_id"]].get("reward",{})
                loot+=sum(reward.get("materials",{}).values())+sum(reward.get("fallback_materials",{}).values())
                maximum_materials=max(maximum_materials,loot)
            elif health>0:
                living(c["next_scene"],flags|set(c["set_flags"]),health,loot)
    living(story["start_scene"],set(),100,0)
    check(living_choices==seen_choices and living_endings==eids,"unreachable given native injury costs")
    check(maximum_materials <= 10,"material jackpot exceeds agreed economy bound")
    # Count distinct choice sequences for the authored flag-only 195 chains.
    # The earlier state-based traversal intentionally merges equivalent flag
    # states, so its terminal_transitions are not a full route count.
    complete_paths = defaultdict(int)
    if sid in NEW_195:
        check(not all_caps, "unexpected external capability in SHR-195")
        def enumerate_paths(node, flags):
            for choice in scene_map[node]["choices"]:
                if not set(choice["requirements"]) <= flags:
                    continue
                if choice["ending_id"]:
                    complete_paths[choice["ending_id"]] += 1
                else:
                    enumerate_paths(choice["next_scene"], flags | set(choice["set_flags"]))
        enumerate_paths(story["start_scene"], set())
        check(sum(complete_paths.values()) == 46 and set(complete_paths) == eids, "SHR-195 route count or ending changed")
    return {"id": sid, "scenes": len(sids), "choices": len(seen_choices), "endings": len(eids),
            "capability_profiles": 2 ** len(caps), "reachable_profile_states": visited_total,
            "terminal_transitions": path_total, "complete_paths195": dict(complete_paths), "max_scenes": max_length, "max_total_materials": maximum_materials}

def validate(pack):
    fields(pack, {"schema", "stories"})
    check(type(pack["schema"]) is int and pack["schema"] == 1, "invalid schema")
    check(isinstance(pack["stories"], list), "stories array")
    result = [validate_story(s) for s in pack["stories"]]
    check(len({r["id"] for r in result}) == len(result) == 13, "13 distinct stories required")
    for subset, counts in (([r for r in result if r["id"] not in NEW_195], (8,84,336,53)),
                           ([r for r in result if r["id"] in NEW_195], (5,40,95,25))):
        check((len(subset), *(sum(r[key] for r in subset) for key in ("scenes","choices","endings"))) == counts, "missing story material")
    return result

if __name__ == "__main__":
    pack = json.loads((DATA / "road_stories_164.json").read_text())
    rows = validate(pack)
    for row in rows:
        print(json.dumps(row, ensure_ascii=False))
    print("SHR-DEV-164: all 124 scenes, 431 actions and 78 endings are reachable; no cycles or dead-end profiles")
