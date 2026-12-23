"""Static check of all authored Chapter V paths, including ordinary no-kit routes.

No claim of a successful server combat round: that is tested in the signed API/UI tests.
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
    g = data("memory_175.json")
    scenes = {s["id"]: s for s in g["scenes"]}
    endings = {e["id"]: e for e in g["endings"]}
    clues = set(g["clues"])
    required = frozenset(g["required_clues"])
    caps = {"PROFESSION_CRAFTSMAN", "PROFESSION_TRACKER", "EQUIP_LIGHT_SOURCE"}
    floor_flags = {"FLAG_175_FLOOR_KEEP", "FLAG_175_FLOOR_SHARE", "FLAG_175_FLOOR_QUESTION"}
    assert g["region"] in {r["id"] for r in data("expeditions_045.json")["regions"]}
    # All historical outcome-specific lines are attached to a valid source
    # ending, not an assumed or reconstructed old choice.
    old_chains={"CHN_045_04_FALSE_MEMORIES","CHN_045_07_MISSING_FAMILY",
                "CHN_045_10_WARDEN_VOWS","CHN_045_11_ANCIENT_PACT"}
    old_ids={"FLAG_175_OLD_"+e["id"].removeprefix("END_045_")
             for e in data("stories_047.json")["finals"] if e["chain_id"] in old_chains}
    side=next(s for s in data("road_stories_164.json")["stories"] if s["id"]=="ADV_164_07_DEAD_DOUBLE")
    side_ids={"FLAG_175_OLD_"+e["id"].removeprefix("END_") for e in side["endings"]}
    variants={v["flag"] for s in scenes.values() for v in s.get("variants",[]) if v["flag"].startswith("FLAG_175_OLD_")}
    assert variants==old_ids|side_ids, (variants-(old_ids|side_ids),(old_ids|side_ids)-variants)
    assert len(old_ids)==13 and len(side_ids)==7
    assert len(scenes) == len(g["scenes"]) == 15
    assert len(endings) == len(g["endings"]) == 3
    assert len(required) >= 8 and required <= clues
    assert {v["kind"] for v in g["clues"].values()} == {"fact","memory","hypothesis"}
    for id_, row in g["clues"].items():
        assert row["text"] and row["title"]
        if row.get("refuted_by"):
            assert row["kind"] == "hypothesis" and g["clues"][row["refuted_by"]]["kind"] == "fact"
    choices = {(s["id"],c["id"]) for s in scenes.values() for c in s["choices"]}
    assert len(choices) == sum(len(s["choices"]) for s in scenes.values())
    assert len(choices) == len({c[1] for c in choices})
    assert len([c for s in scenes.values() for c in s["choices"] if c.get("hidden")]) == 1
    assert any(c.get("action")=="fight" for c in scenes[g["encounter_scene"]]["choices"])
    assert any(c.get("action")=="avoid" for c in scenes[g["encounter_scene"]]["choices"])
    delayed_ids = set()
    for scene in scenes.values():
        for c in scene["choices"]:
            assert c["label"] and c["result_text"] and set(c["clues"]) <= clues
            assert set(c["requirements"]) <= caps | {req for req in c["requirements"] if req.startswith("FLAG_175_")}
            assert bool(g["hidden_clue"] in c["clues"]) == bool(c.get("hidden"))
            if c.get("hidden"): assert c["requirements"]
            if c.get("action")=="avoid":
                assert g["quiet_flag"] in c["requirements"]
            for effect in c["effects"]:
                assert effect["type"]=="delayed"
                id_=effect["id"]
                assert id_ not in delayed_ids and effect["at"] in scenes and effect["at"] > scene["id"]
                assert effect["flag"].startswith("FLAG_175_") and effect["text"]
                delayed_ids.add(id_)
            if c.get("ending_id"):
                assert c["next_scene"] is None and c["action"]=="report"
                assert c["ending_id"] in endings
            else:
                nxt=c["next_scene"]
                assert nxt in scenes and nxt > scene["id"]
                if scene["location"]!="field" and scenes[nxt]["location"]=="field": assert c["action"]=="depart"
                if scene["location"]=="field" and scenes[nxt]["location"]!="field": assert c["action"]=="home"
    assert len(delayed_ids)>=3
    for ending in endings.values():
        assert not ending["reward"] and not ending["trust"] and ending["chronicle_text"] and ending["description"]

    seen=set()
    found=set()
    resolved=set()
    branch_modes=set()
    delayed_seen=set()
    count_profiles=[]
    # Only flags actually consumed as requirements participate in state;
    # all other flags remain recorded by the real engine.
    relevant={r for scene in scenes.values() for c in scene["choices"] for r in c["requirements"] if r.startswith("FLAG_")}
    for mask in itertools.product((False,True),repeat=len(caps)):
        gear=frozenset(k for k,enabled in zip(sorted(caps),mask) if enabled)
        for floor in sorted(floor_flags):
            @lru_cache(None)
            def walk(id_,flags,pending,held,modes,depth):
                spec=scenes[id_]
                flags=flags|frozenset(flag for at,flag,_ in pending if at==id_)
                delayed_seen.update(eid for at,_,eid in pending if at==id_)
                pending=tuple(x for x in pending if x[0]!=id_)
                enabled=[c for c in spec["choices"] if set(c["requirements"])<=flags|gear]
                assert enabled, (id_, flags, gear)
                counts=Counter()
                for c in enabled:
                    seen.add((id_,c["id"]))
                    cl=held|frozenset(c["clues"])
                    fl=flags|frozenset(c["set_flags"]) & relevant
                    new_modes=modes
                    if c.get("action") in ("avoid","fight"):
                        new_modes=modes|frozenset({c["action"]})
                    if ending:=c.get("ending_id"):
                        assert depth==15 and required<=cl
                        assert new_modes and "name_not_person" in cl
                        assert all(v.get("refuted_by") in cl for k,v in g["clues"].items() if k in cl and v.get("refuted_by"))
                        branch_modes.update(new_modes)
                        resolved.add(ending)
                        found.update(cl)
                        for m in new_modes: counts[(ending,m)]+=1
                    else:
                        q=tuple(sorted([*pending,*[(e["at"],e["flag"],e["id"]) for e in c["effects"] if e["type"]=="delayed"]]))
                        counts.update(walk(c["next_scene"],frozenset(f for f in fl if f in relevant),q,cl,new_modes,depth+1))
                return counts
            out=walk(g["start_scene"],frozenset({floor}),(),frozenset(),frozenset(),1)
            assert set(out)==set(itertools.product(endings,["avoid","fight"])),(gear,floor,out)
            count_profiles.append((floor,sorted(gear),sum(out.values())))
    assert seen==choices, ("unreachable choices", choices-seen)
    assert found==clues and resolved==set(endings)
    assert delayed_seen==delayed_ids and branch_modes=={"fight","avoid"}
    print(f"{len(scenes)} stages / {len(choices)} choices / {len(clues)} categorized clues / {len(endings)} endings; {len(delayed_ids)} delayed consequences.")
    print(f"{sum(n for _,_,n in count_profiles)} complete authored paths across {len(count_profiles)} origin/kit/prior-floor profiles. Every action, clue, delayed effect and ending reachable; both encounter paths and all endings available without specialist gear.")
    for floor,gear,n in count_profiles:
        if not gear: print(f"  {floor}: {n} paths without special capabilities.")

if __name__=="__main__":
    main()
