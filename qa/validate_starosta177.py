"""Static checks for chapter VI's authored graph (signed combat is separate QA).

Counts complete paths via memoized graph traversal, checks all 36 combinations
of admitted predecessor outcomes with and without older evidence or special
capabilities; no random decision is needed for either puzzle or bypass.
"""
import itertools
import json
from collections import Counter
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
def data(file):
    return json.loads((ROOT / "game_data" / file).read_text(encoding="utf-8"))

def main():
    g = data("starosta_177.json")
    stages = {s["id"]: s for s in g["scenes"]}
    ends = {e["id"]: e for e in g["endings"]}
    clues = set(g["clues"])
    required = frozenset(g["required_clues"])
    assert len(stages) == len(g["scenes"]) == 17
    assert len(ends) == len(g["endings"]) == 3 and required <= clues and len(required) >= 10
    assert g["region"] in {r["id"] for r in data("expeditions_045.json")["regions"]}
    assert g["foe"] == "boundary_guard"
    assert {v["kind"] for v in g["clues"].values()} == {"fact", "hypothesis"}
    for row in g["clues"].values():
        assert row["text"] and row["title"]
        if row.get("refuted_by"):
            assert row["kind"] == "hypothesis" and row["refuted_by"] in required
            assert g["clues"][row["refuted_by"]]["kind"] == "fact"

    choices = {(s["id"], c["id"]) for s in stages.values() for c in s["choices"]}
    assert len(choices) == sum(len(s["choices"]) for s in stages.values())
    assert len(choices) == len({c[1] for c in choices})
    hidden = set(g["hidden_clues"])
    assert len(hidden) >= 2 and hidden <= clues
    assert any(c.get("action") == "fight" for c in stages[g["encounter_scene"]]["choices"])
    assert any(c.get("action") == "avoid" for c in stages[g["encounter_scene"]]["choices"])
    puzzle = stages["s11"]["choices"]
    assert len(puzzle) == 3 and len({c.get("warning") for c in puzzle}) == 1
    assert sum("FLAG_177_PUZZLE_SOLVED" in c["set_flags"] for c in puzzle) == 1
    assert sum("FLAG_177_PUZZLE_WRONG" in c["set_flags"] for c in puzzle) == 2

    caps = {"PROFESSION_CRAFTSMAN", "PROFESSION_TRACKER"}
    old_evidence = {"FLAG_177_PRIOR_ROSTER", "FLAG_177_PRIOR_LEDGER", "FLAG_177_PRIOR_BLADE",
                    "FLAG_177_PRIOR_CROSSING", "FLAG_177_PRIOR_HERBALIST"}
    floor = {"FLAG_177_FLOOR_" + x for x in ("TRUST", "QUESTION", "HIDE", "INVESTIGATE")}
    memory = {"FLAG_177_MEMORY_" + x for x in ("KEEP", "SHARE", "QUESTION")}
    grave = {"FLAG_177_GRAVE_" + x for x in ("OPEN", "SEALED", "RELEASE")}
    prereq = caps | old_evidence | floor | memory | grave
    delayed = set()
    provided = set(prereq)
    flagged_requirements = set()
    for scene in stages.values():
        for c in scene["choices"]:
            assert c["label"] and c["result_text"] and set(c["clues"]) <= clues
            assert set(c["requirements"]) <= caps | {r for r in c["requirements"] if r.startswith("FLAG_177_")}
            flagged_requirements.update(c["requirements"])
            provided.update(c["set_flags"])
            assert bool(hidden & set(c["clues"])) == bool(c.get("hidden"))
            if c.get("hidden"):
                assert c["requirements"]
            if c.get("action") == "avoid":
                assert g["quiet_flag"] in c["requirements"]
            for effect in c["effects"]:
                assert effect["type"] == "delayed"
                assert effect["id"] not in delayed and effect["at"] in stages and effect["at"] > scene["id"]
                assert effect["flag"].startswith("FLAG_177_") and effect["text"]
                delayed.add(effect["id"])
                provided.add(effect["flag"])
            if c.get("ending_id"):
                assert c["next_scene"] is None and c["action"] == "report" and c["ending_id"] in ends
            else:
                nxt = c["next_scene"]
                assert nxt in stages and int(nxt[1:]) == int(scene["id"][1:]) + 1
                if scene["location"] != "field" and stages[nxt]["location"] == "field":
                    assert c["action"] == "depart"
                if scene["location"] == "field" and stages[nxt]["location"] != "field":
                    assert c["action"] == "home"
    assert flagged_requirements <= provided, flagged_requirements - provided
    assert len(delayed) >= 3
    assert all(not e["reward"] and not e["trust"] and e["chronicle_text"] and e["description"] for e in ends.values())

    # Ignore previously applied flags after the last stage using them. Only
    # required clues matter to the remaining path; optional discoveries and
    # refutations are tracked globally and guaranteed by required evidence.
    future_reqs = {k: frozenset(r for a in stages.values() if a["id"] >= k
                                for c in a["choices"] for r in c["requirements"]) for k in stages}
    seen, found, delayed_seen, branches = set(), set(), set(), set()
    total = 0
    profiles = 0
    minimum_paths = None
    for pf, pm, pg, has_old, has_caps in itertools.product(sorted(floor), sorted(memory), sorted(grave), (False, True), (False, True)):
        initial = frozenset({pf, pm, pg} | (old_evidence if has_old else set()) | (caps if has_caps else set()))

        @lru_cache(None)
        def walk(id_, flags, pending, held, mode, puzzle_mode, route):
            stage = stages[id_]
            flags |= frozenset(flag for at, flag, _ in pending if at == id_)
            delayed_seen.update(eid for at, _, eid in pending if at == id_)
            pending = tuple(x for x in pending if x[0] != id_)
            enabled = [c for c in stage["choices"] if set(c["requirements"]) <= flags]
            assert enabled, (id_, flags, initial)
            out = Counter()
            for c in enabled:
                seen.add((id_, c["id"]))
                found.update(c["clues"])
                cl = held | (frozenset(c["clues"]) & required)
                fl = flags | frozenset(c["set_flags"])
                m = c.get("action") if c.get("action") in ("avoid", "fight") else mode
                z = ("correct" if "FLAG_177_PUZZLE_SOLVED" in c["set_flags"] else "wrong") if id_ == "s11" else puzzle_mode
                r = next((f.removeprefix("FLAG_177_TRACK_") for f in c["set_flags"] if f in
                          {"FLAG_177_TRACK_RECORDS", "FLAG_177_TRACK_LOCKS", "FLAG_177_TRACK_WITNESS"}), route)
                if ending := c.get("ending_id"):
                    assert required <= cl, (cl, required - cl)
                    assert m in {"avoid", "fight"} and z in {"correct", "wrong"} and r in {"RECORDS", "LOCKS", "WITNESS"}
                    out[(ending, m, z, r)] += 1
                    branches.add(r)
                else:
                    nxt = c["next_scene"]
                    q = tuple(sorted([*pending, *((e["at"], e["flag"], e["id"]) for e in c["effects"])]))
                    out.update(walk(nxt, fl & future_reqs[nxt], q, cl, m, z, r))
            return out
        counts = walk(g["start_scene"], initial & future_reqs[g["start_scene"]], (), frozenset(), "", "", "")
        # Every combination of prior decisions permits every ending, all
        # three lines of inquiry, both encounter routes and both puzzle outcomes.
        assert set(counts) == set(itertools.product(ends, ("avoid", "fight"), ("correct", "wrong"), ("RECORDS", "LOCKS", "WITNESS"))), (pf, pm, pg, counts)
        n = sum(counts.values())
        total += n
        profiles += 1
        if not has_old and not has_caps:
            minimum_paths = n if minimum_paths is None else min(minimum_paths, n)
        walk.cache_clear()
    assert seen == choices, ("unreachable choices", choices - seen)
    assert found == clues and delayed_seen == delayed
    assert branches == {"RECORDS", "LOCKS", "WITNESS"}
    print(f"{len(stages)} stages / {len(choices)} choices / {len(clues)} evidence and hypotheses ({len(required)} required) / {len(ends)} endings; {len(hidden)} hidden clues, {len(delayed)} delayed consequences.")
    print(f"{total} complete authored paths across {profiles} previous-outcome/evidence/kit profiles; at least {minimum_paths} paths per ordinary no-specialist/no-prior-evidence profile. Every action, evidence, hidden clue, delayed effect and ending reachable. Correct, wrong-but-recovered, fight, avoid and all three investigation directions reach each of three endings in every profile.")

if __name__ == "__main__":
    main()
