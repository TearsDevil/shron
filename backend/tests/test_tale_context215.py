import json
from pathlib import Path

import pytest
from app.domains.world.tale_context215 import resume_context

ROOT = Path(__file__).resolve().parents[2]

@pytest.mark.parametrize('name', ['wolfskins_201', 'ferryman_209', 'felix_funeral_212', 'felix_map_212'])
def test_actual_catalogue_prose_resume_only_committed(name):
    cat=json.loads((ROOT/'game_data'/'pilots'/f'{name}.json').read_text())
    first=cat['scenes'][0]
    actual=first['choices'][0]['outcomes'][0]
    stage=next(s for s in cat['scenes'] if s['id']==actual['next_scene'])
    run={'stage':stage['id'],'decisions':[{'result':actual['result_text']}],
         'receipt':{'text':actual['result_text']},'flags':['SECRET_FUTURE'],
         'ending':'UNOBSERVED_END','hidden':'NEVER SHOW'}
    from copy import deepcopy
    saved=deepcopy(run)
    got=resume_context(run,{'description':stage['text'],'choices':[{'label':'НЕИЗВЕСТНЫЙ ИСХОД'}]})
    assert 1 <= len(got) <= 3
    assert got[0] in actual['result_text']
    assert max(map(len,got)) <=128
    assert all(x in actual['result_text'] or x in stage['text'] for x in got)
    assert all('SECRET' not in x and 'UNOBSERVED' not in x and 'НЕИЗВЕСТНЫЙ ИСХОД' not in x for x in got)
    assert run == saved
    assert resume_context({'stage':stage['id']}, {'description':stage['text']}) == []
    assert resume_context({'ending':'END','decisions':run['decisions']},None)==[]


def test_no_invented_history_or_unobserved_state_and_no_duplicate():
    row={'result':'Ты нашёл след за оградой. Твой следующий шаг не известен.'}
    run={'stage':'S17','decisions':[None,row,row], 'receipt':{'text':row['result']},
         'conditionPreview':'Будущая смерть.', 'other':{'decisions':[{'result':'Чужой герой погиб.'}]}}
    assert resume_context(run,{'description':'Ты нашёл след за оградой. Неизвестный ответ.'})==['Ты нашёл след за оградой.']
    assert resume_context({'stage':'S18','decisions':[{'result':'Слишком длинная '+ 'непрочитанная '*40 +'.'}]}, {'description':'Новый текст.'})==[]
    assert resume_context({'stage':'S18','decisions':[{'result':'Технический итог END_213_19.'}]}, None)==[]
    assert resume_context({'stage':'S18','decisions':[{'result':'Феликс сказал: «Договорились. Следом он замолчал.'}]}, None)==[]


def test_real_captive_resume_and_latest_native_receipt():
    run={'captivity':'held','decisions':[{'result':'Ты услышал шаги.'},{'result':'Караул ушёл.'}],
         'receipt':{'text':'Дверь снова захлопнулась.'}}
    assert resume_context(run,None)==['Караул ушёл.','Дверь снова захлопнулась.']


def test_catalogue_active_outcomes_have_usable_short_reminder():
    # Static projection of already authored prose, not a simulator or traversal.
    checked=0
    for name in ['wolfskins_201', 'ferryman_209', 'felix_funeral_212', 'felix_map_212']:
        cat=json.loads((ROOT/'game_data'/'pilots'/f'{name}.json').read_text())
        scenes={s['id']:s for s in cat['scenes']}
        for scene in scenes.values():
            for choice in scene['choices']:
                for outcome in choice['outcomes']:
                    dest=scenes.get(outcome.get('next_scene'))
                    if not dest:
                        continue
                    decision={'result':outcome['result_text'],'choice':choice['label']}
                    result=resume_context({'stage':dest['id'],'decisions':[decision],'receipt':{'text':decision['result'],'choice':decision['choice']}}, {'description':dest['text']})
                    assert result, (name,outcome['id'])
                    assert len(result)<=3 and max(map(len,result))<=128
                    checked+=1
    assert checked > 400
