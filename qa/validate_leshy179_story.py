"""Finite authored graph validation; combat itself is covered in native tests."""
from collections import Counter
import itertools,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
g=json.loads((ROOT/"game_data/leshy_179.json").read_text())
legacy=json.loads((ROOT/"game_data/monsters_bosses.json").read_text())
stages={s["id"]:s for s in g["scenes"]}
endings={e["id"]:e for e in g["endings"]}
clues=set(g["clues"])
assert len(stages)==len(g["scenes"])==7
assert len(endings)==3
assert len(g["clues"])==7
for stage in stages.values():
    assert stage["location"] in {"izba","field"} and stage["text"] and stage["objective"] and stage["choices"]
    if art:=stage.get("art"):
        assert art.startswith("/assets/") and (ROOT/"frontend/public"/art[1:]).is_file()
    ids=[c["id"] for c in stage["choices"]]
    assert len(ids)==len(set(ids))
    for c in stage["choices"]:
        assert c["label"] and c["result_text"] and set(c["clues"])<=clues
        if stage["id"]=="challenge":
            assert c["action"]=="fight"
        if c.get("action")=="report":
            assert stage["id"]=="report" and c["ending_id"] in endings
        else:
            assert c["next_scene"] in stages
            d=stages[c["next_scene"]]
            if stage["location"]!=d["location"]:
                assert c["action"]==("depart" if d["location"]=="field" else "home")
assert all(not e["reward"] and not e["trust"] for e in endings.values())  # trophy is native transaction, no authored key or spark
r=next(x for x in legacy["raid_bosses"]["leshy_bonebreaker"]["guaranteed_loot"] if x["template_code"]=="ancient_heartwood")
assert r["category"]=="RESOURCE" and r["qty"]==[1,2]

all_clues={"tactic_trees","tactic_foot","tactic_pause"}
choices_seen=set()
totals=Counter()
deaths=0
for ending,ritual,bits in itertools.product(("CUSTODIAN","WITNESS","INQUIRY"),("CORRECT","PARTIAL","BROKEN","BYPASS",None),itertools.product((False,True),repeat=3)):
    flags={"FLAG_179_PRIOR_"+ending}
    if ritual:
        flags.add("FLAG_179_RITUAL_"+ritual)
    known={key for key,bit in zip(sorted(all_clues),bits) if bit}
    reached=set()
    def walk(id,flags,learned,stack):
        assert id not in stack,("cycle",stack,id)
        available=[c for c in stages[id]["choices"] if set(c["requirements"])<=flags]
        assert available,("dead-end",id,flags)
        for c in available:
            choices_seen.add((id,c["id"]))
            f=flags|set(c["set_flags"])
            k=learned|set(c["clues"])
            if c.get("action")=="report":
                # All successful paths must pass the real native combat, and
                # only a confirmed victory may learn bark_mark & victory flag.
                assert "challenge" in stack and "aftermath" in stack
                assert set(g["required_flags"])<=f and set(g["required_clues"])<=k
                reached.add(c["ending_id"])
                totals[c["ending_id"]]+=1
            else:
                walk(c["next_scene"],f,k,stack+(id,))
    walk("intro",flags,known,())
    assert reached==set(endings),(ending,ritual,bits,reached)
assert len(choices_seen)==sum(len(s["choices"]) for s in stages.values())
print(f"Leshy VII->VIII: {len(stages)} scenes, {len(choices_seen)} choices, {len(clues)} clues, {len(totals)} endings; {sum(totals.values())} authored victorious paths across 120 prior/evidence profiles (not battles).")
