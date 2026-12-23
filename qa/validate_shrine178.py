"""Finite-state traversal of VII; hub visits are finite, not repeatable farming."""
import json
from collections import Counter
from functools import lru_cache
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
def main():
    g=json.loads((ROOT/"game_data/shrine_178.json").read_text())
    scenes={a["id"]:a for a in g["scenes"]}
    ends={a["id"]:a for a in g["endings"]}
    required=frozenset(g["required_flags"])
    clues=frozenset(g["required_clues"])
    assert len(scenes)==len(g["scenes"])>=18 and len(ends)==3
    assert len(g["sites"])==6 and {x["flag"] for x in g["sites"]}<=required
    assert len(g["clues"])>=10 and clues<=set(g["clues"])
    all_choices={(a["id"],c["id"]) for a in scenes.values() for c in a["choices"]}
    assert len(all_choices)==sum(len(a["choices"]) for a in scenes.values())
    needs=set(required)
    prior=set()
    caps=set()
    delayed={}
    for scene in scenes.values():
        assert scene["text"] and scene["objective"] and scene["location"] in {"izba","field"}
        if art:=scene.get("art"):
            assert art.startswith("/assets/") and (ROOT/"frontend/public"/art[1:]).is_file(), art
        for c in scene["choices"]:
            assert c["label"] and c["result_text"] and set(c["clues"])<=set(g["clues"])
            for f in c["requirements"]+c.get("exclude_flags",[]):
                if f.startswith("FLAG_178_PRIOR_"):prior.add(f)
                elif f.startswith(("EQUIP_","PROFESSION_")):caps.add(f)
                else:needs.add(f)
            if c.get("action")=="report":
                assert scene["location"]=="izba" and c["ending_id"] in ends
                assert not c.get("next_scene")
            else:
                nxt=scenes[c["next_scene"]]
                if scene["location"]!=nxt["location"]:
                    assert c.get("action")==("depart" if nxt["location"]=="field" else "home")
            for effect in c["effects"]:
                if effect["type"]=="delayed":
                    assert effect["id"] not in delayed and effect["at"] in scenes
                    delayed[effect["id"]]=effect
    assert len(delayed)>=3
    assert all(not e.get("reward") or not (e["reward"].get("spark") or e["reward"].get("recipe") or "rune_key" in e["reward"].get("materials",{})) for e in ends.values())
    touched=set(); known_clues=set(); found_ends=set(); resolve_delayed=set()
    profiles=[]
    for ending in ("GUARD","WITNESS","INQUIRY"):
        for specialized in (False,True):
            init={"FLAG_178_PRIOR_"+ending}
            if specialized:
                init|={k for k in prior if k not in {"FLAG_178_PRIOR_GUARD","FLAG_178_PRIOR_WITNESS","FLAG_178_PRIOR_INQUIRY"}}|caps
            states=set(); active=set(); finals=set()
            def walk(step,flags,learned,pending):
                key=step,flags,learned,pending
                assert key not in active,("unbounded cycle",step,flags)
                if key in states:return
                active.add(key)
                choices=[c for c in scenes[step]["choices"] if set(c["requirements"])<=flags and not set(c.get("exclude_flags",()))&flags]
                assert choices,("dead end",step,flags)
                for c in choices:
                    touched.add((step,c["id"])); known_clues.update(c["clues"])
                    learn=learned|(frozenset(c["clues"])&clues)
                    new=(flags|frozenset(c["set_flags"]))&(needs|prior|caps)
                    waiting=pending|frozenset(e["id"] for e in c["effects"] if e["type"]=="delayed")
                    if c.get("action")=="report":
                        assert required<=new and clues<=learn,("premature report",step,c["id"],required-new,clues-learn)
                        finals.add(c["ending_id"]);found_ends.add(c["ending_id"])
                        continue
                    nxt=c["next_scene"]
                    due={k for k in waiting if delayed[k]["at"]==nxt}
                    resolve_delayed.update(due)
                    new=(new|frozenset(delayed[k].get("flag") for k in due))&(needs|prior|caps)
                    walk(nxt,new,learn,waiting-frozenset(due))
                active.remove(key);states.add(key)
            walk(g["start_scene"],frozenset(init),frozenset(),frozenset())
            assert finals, ending
            profiles.append((ending,specialized,len(states),sorted(finals)))
    assert touched==all_choices, ("unreachable choices",all_choices-touched)
    assert known_clues==set(g["clues"]), ("unreachable clues",set(g["clues"])-known_clues)
    assert found_ends==set(ends) and resolve_delayed==set(delayed)
    print(f"Shrine VII: {len(scenes)} scenes, {len(all_choices)} choices, {len(g['clues'])} clues, {len(ends)} endings; {len(delayed)} delayed effects.")
    print("All reachable branches and terminal report conditions checked:",profiles)
if __name__=="__main__":main()
