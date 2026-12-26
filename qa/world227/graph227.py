"""Audit closed authored extension against original graph and enumerate directed paths.
No RNG or DB. Native HTTP verification is in test_world_stories227.py.
"""
from functools import lru_cache
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
BASE=json.loads((ROOT/'game_data/road_stories_164.json').read_text())['stories']
EXT=json.loads((ROOT/'game_data/road_stories_227.json').read_text())['extensions']
ENTRY='STORY_227_ENTRY'
SPECIAL={'STAT227_strength','STAT227_dexterity','STAT227_intellect','STAT227_charisma',
'EQUIP_LIGHT_SOURCE','EQUIP_TOOL','EQUIP_MEDICINE','EQUIP_WEAPON','HISTORY227_WELL_WITNESS','HISTORY227_MERCHANT_WITNESS'}
def paths(ext,caps):
    start=ext['entry']['choice']['next_scene']
    nodes={s['id']:s for s in ext['scenes']}
    endings={e['id'] for e in ext['endings']}
    reached=set()
    @lru_cache(maxsize=None)
    def walk(scene,flags):
        ret={}
        for choice in nodes[scene]['choices']:
            if not set(choice['requirements']) <= set(flags)|caps:continue
            reached.add(choice['id'])
            if choice['ending_id'] is not None:
                options={choice['ending_id']:[]}
            else:
                nxt=choice['next_scene']
                # Forward-only references, no fake length from loops.
                assert nxt in nodes and int(nxt[-2:])>int(scene[-2:])
                options=walk(nxt,frozenset(flags)|frozenset(choice['set_flags']))
            for end,seq in options.items():
                path=[(scene,choice['id']),*seq]
                if len(path)>len(ret.get(end,())):ret[end]=path
        assert ret and any(not e.endswith("_D") for e in ret), (scene,flags,caps)
        return ret
    found=walk(start,frozenset())
    return {k:[(ext['entry']['scene'],ext['entry']['choice']['id']),*v] for k,v in found.items()},reached

def audit():
    rows=[]
    for ext in EXT:
        orig=next(s for s in BASE if s['id']==ext['story'])
        assert ext['entry']['scene']==orig['start_scene']
        original_choices={c['id'] for s in orig['scenes'] for c in s['choices']}
        choices=[ext['entry']['choice'],*(c for s in ext['scenes'] for c in s['choices'])]
        ids={c['id'] for c in choices}
        assert len(ids)==len(choices) and not ids&original_choices
        assert not {s['id'] for s in orig['scenes']}&{s['id'] for s in ext['scenes']}
        assert not {e['id'] for e in orig['endings']}&{e['id'] for e in ext['endings']}
        declared={k for c in choices for k in c['set_flags']}
        assert {k for c in choices for k in c['requirements']}<=declared|SPECIAL|{ENTRY}
        assert all(r['id'].startswith('END_164_') and '_L227_' in r['id'] for r in ext['endings'])
        full, reached=paths(ext,SPECIAL)
        naked,_=paths(ext,set())
        all_ends={e['id'] for e in ext['endings']}
        assert set(full)==set(naked)==all_ends,(ext['story'],all_ends-set(naked))
        assert reached|{ext['entry']['choice']['id']}==ids,(ext['story'],ids-reached)
        # Each accessible profile, including characters with no gear, must
        # have a finite nonfatal continuation at every reachable flag state.
        from itertools import combinations
        for n in range(len(SPECIAL)+1):
            for subset in combinations(SPECIAL,n):
                profile,_=paths(ext,set(subset))
                assert set(profile)==all_ends
        assert 15<=max(map(len,naked.values()))<=25
        row=dict(story=ext['story'],region=orig['region'],new_scenes=len(ext['scenes']),new_actions=len(ids),longest_no_gear=max(map(len,naked.values())),new_endings=len(all_ends),
            ending_paths=naked)
        rows.append(row)
    return rows
if __name__=='__main__':
    rows=audit()
    (ROOT/'qa/world227/routes.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps([{k:v for k,v in x.items() if k!='ending_paths'} for x in rows],ensure_ascii=False,indent=2))
