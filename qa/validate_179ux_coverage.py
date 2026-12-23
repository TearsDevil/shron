"""Text coverage of the active travel catalogues; no game simulation or release flag changes."""
from pathlib import Path
import hashlib
import json
from copy import deepcopy
from validate_survival042_narratives import validate

ROOT=Path(__file__).resolve().parents[1]/'game_data'
def read(name):return json.loads((ROOT/name).read_text(encoding='utf-8'))
def seq(v):return list(v.values()) if isinstance(v,dict) else v
def check(name, values, fields):
    values=list(values)
    empty=[]
    for i, row in enumerate(values):
        for field in fields:
            text=row.get(field)
            if not isinstance(text,str) or not text.strip() or text.strip().lower() in {'todo','fixme','заглушка','решение принято.','результат действия'}:
                empty.append((i,field))
    assert values and not empty, (name, empty)
    print(f'{name}: {len(values)}/{len(values)} records')
    return len(values)

def main():
    short=read('survival_042.json');validate(deepcopy(short))
    for e in short['events']:
        for c in e['choices']:
            for o in c['possible_outcomes']:o.pop('narrative')
    assert hashlib.sha256(json.dumps(short,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()=='01022923dd11ed707f762112d3a924d15500d596ca0b09f3e543a9e0ef455280', '0.8.28 gameplay fields changed'
    print('survival_042.json: 153/153 unique, non-narrative fields unchanged')
    for f,k in [('expeditions_045.json','events'),('stories_047.json','scenes')]:
        check(f,(o for s in seq(read(f)[k]) for c in s['choices'] for o in c['outcomes']),('narrative',))
    check('mire146_events.json',(o for s in read('mire146_events.json') for o in s['options']),('result','followup'))
    q=read('mire146_quests.json')['quests']
    check('mire146_quests.json',(o for s in q for o in s['options']),('result','followup'))
    check('mire146_quests.json after',(s['after'] for s in q),('result',))
    check('road_choices_123.json',(o for s in read('road_choices_123.json') for p in s['scenes'] for o in p['choices']),('result',))
    check('road_weather_130.json',(o for s in read('road_weather_130.json') for o in s['choices']),('result',))
    check('road_secrets_131.json',(o for s in read('road_secrets_131.json') for o in s['stages']),('history',))
    trails=read('trails_042.json')
    check('trails_042.json delayed effects',trails['effects'],('description',))
    check('trails_042.json chain stages',(o for c in trails['chains'] for o in c['stages']),('summary',))
    stories=read('road_stories_164.json')['stories']
    check('road_stories_164.json choices',(o for s in stories for p in s['scenes'] for o in p['choices']),('result_text',))
    check('road_stories_164.json endings',(o for s in stories for o in s['endings']),('description',))
    for name in ['graveyard_173.json','memory_175.json','starosta_177.json','shrine_178.json']:
        d=read(name);check(name,(o for s in d['scenes'] for o in s['choices']),('result_text',));check(name+' endings',d['endings'],('description',))
    d=read('mire_story_063.json');check('mire_story_063.json',(o for s in d['episodes'].values() for o in s['choices'].values()),('note',))
    coop=[s for p in sorted((ROOT/'coop156').glob('*.json')) for s in json.loads(p.read_text())]
    stages=[p for s in coop for p in s['stages']];check('coop156 stages',stages,('text',))
    echoes=[o for p in stages for o in p.get('echoes',[])];check('coop156 conditional echoes',echoes,('text',));assert sum(bool(p.get('echoes')) for p in stages)==60
    endings=[e for s in coop for e in s['endings'].values()];check('coop156 endings',endings,('text','chronicle'));assert all(len(e['results'])==2 and all(r.strip() for r in e['results']) for e in endings)
    print('Dynamic receipts (hunt, camp, secret, return, injury, wear) covered by backend tests/test_outcome179ux.py and signed browser QA.')
if __name__=='__main__':main()
