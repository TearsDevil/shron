"""Private 233 projection, no new mechanics, directed native BOG routes."""
import json
from copy import deepcopy
from pathlib import Path
import pytest
from app.domains.world import adventure164 as adv, content232 as c, adventure_art239
from app.core.config import settings
from .test_content232 import (test_client,fresh_hut_per_test,direct_fixture,PROFILES,
                               enable,catalog,game_view,ok,command)

def test_scene_projection_and_safe_motifs():
    rows=catalog()
    changed=[]; unique=set(); count=0
    for story in rows.values():
        for scene in story['scenes']:
            saved={'firstSeenAt':1,'stage':scene['id'],'flags':[],'decisions':[]}
            before=deepcopy(saved)
            # Use a profile with real available checks, but do not execute decisions.
            from .test_content232 import projection_profile
            char,edge=projection_profile(PROFILES[-1],story['id'].removeprefix(c.PREFIX))
            row,meta=adv.present(char,edge,(story,saved,scene))
            assert saved==before
            assert meta['art165']['src']==(adventure_art239.scene(story['id'],scene['id']) or scene['art232'])
            assert meta['art165']['roadScene'] is True
            assert set(meta['art165'])=={'src','effects','roadScene'}
            assert meta['art']==row['art']==(scene.get('artFallback233') or scene['art232'])
            assert (Path(__file__).resolve().parents[2]/'frontend/public'/scene['art232'].lstrip('/')).is_file()
            count+=1
            if scene['art232'].startswith('/assets/road233/'):
                assert scene.get('artFallback233')
                changed.append((story['id'],scene['id']))
                unique.add(scene['art232'])
            assert all(set(x)=={'id','label','stamina_cost'} for x in row['choices'])
    assert count==126 and len(changed)==39 and len(unique)==28
    assert c.known_motifs233(c.key('BOG'),{})==[]
    def names(story,**kw):
        row={'firstSeenAt':1,**kw};original=deepcopy(row)
        names={x['src'].split('/')[-1] for x in c.known_motifs233(c.key(story),row)}
        assert row==original
        return names
    assert not names('KNOCK',stage='1')
    assert names('KNOCK',lastDecisions=[{'choiceId':'KNOCK_1_1','stageId':'1'}])=={'motif_cup.webp'}
    assert not names('FLOAT',stage='1',endings=['E2'])
    assert names('FLOAT',endings=['E1'])=={'motif_boot.webp'}
    assert names('STOVE',stage='1')=={'motif_cloth.webp'}
    assert names('STOVE',stage='2')=={'motif_cloth.webp','motif_spoon.webp'}
    assert not names('BROOD',stage='1')
    assert names('BROOD',stage='2',decisions=[{'stageId':'1'}])=={'motif_key.webp'}
    assert names('WAKE',stage='1')=={'motif_hoop.webp'}

@pytest.mark.asyncio
async def test_bog_three_real_ingresses(test_client,fresh_hut_per_test):
    client,sessions=test_client
    story=catalog()[c.key('BOG')]
    # All three routes from actual initial stage; synthetic directed starting profile.
    for path in ((('1',1),('2',1),('4',2),('7',3)),
                 (('1',2),('3',1),('5',1),('6',1),('8',1)),
                 (('1',1),('2',1),('4',2),('7',1),('9',1))):
        hero,h,state=await direct_fixture(client,sessions,story,PROFILES[-1])
        for stage,choice in path:
            meta=state['edge']['adventure164'];assert meta['stage']==stage
            assert meta.get('art165',{}).get('src')!='/assets/road233/bog_10.webp'
            action=f'side164:{story["id"]}:{stage}:BOG_{stage}_{choice}'
            assert action in {x['id'] for x in state['edge']['event']['choices']}
            state=await ok(client,h,state,action)
            receipt=state['edge']['decisionResult163']
            assert receipt['text'] and all(d['delta']==d['after']-d['before'] for d in receipt['changes'])
        meta=state['edge']['adventure164'];assert meta['stage']=='10'
        assert meta['art165']['src']=='/assets/road233/bog_10.webp'
        assert meta['art'].endswith('rotten_mire.webp')
        again=await game_view(client,h);assert again['edge']['adventure164']==meta
        assert again['edge']['decisionResult163']==state['edge']['decisionResult163']
        state=await ok(client,h,state,f'side164:{story["id"]}:10:BOG_10_1')
        assert state['edge']['decisionResult163']['endingId']=='E6'

def test_233b_exact_seven_pairs_and_sun():
    rows=catalog()
    expected={('STOVE','9'):'stove_09',('LIPA','7'):'lipa_07',('PAY','1'):'pay_01',
              ('BROOD','1'):'brood_01',('WAKE','1'):'wake_01',('FLOAT','1'):'float_01',('KNOCK','1'):'knock_01'}
    for (short,node),path in expected.items():
        s=next(s for s in rows[c.key(short)]['scenes'] if s['id']==node)
        assert s['art232']==f'/assets/road233/{path}.webp' and s['artFallback233']
    salt=next(s for s in rows[c.key('SALT')]['scenes'] if s['id']=='5')
    assert salt['artFallback233'].endswith('205_BG_03_FARMSTEAD.webp') and salt['art232']=='/assets/road233/salt_05.webp'
    for short in ('CUCKOO','HAY','ROOF','MILK'):
        scene=next(s for s in rows[c.key(short)]['scenes'] if s['id']=='1')
        assert scene['art232']==f'/assets/road233/{short.lower()}_01.webp' and scene['artFallback233']
    sun=next(s for s in rows[c.key('SUN')]['scenes'] if s['id']=='1')['text']
    for text in ('Две старухи несут','Третья шагает следом','Четвёртая идёт за ними и плачет. Иногда подсаливает.','придержи усопшего. Он по краям сворачивается.'):
        assert text in sun

def test_234r_only_same_scene_reuses_and_rising_stream_once():
    rows=catalog()
    reuse={'CUCKOO':{'1','2','3','4','5','6'},'HAY':{'1','2','3'},
           'ROOF':{'1','2','3'},'MILK':{'1','2','3'}}
    from .test_content232 import projection_profile
    for short,stages in reuse.items():
        story=rows[c.key(short)]
        char,edge=projection_profile(PROFILES[-1],short)
        for scene in story['scenes']:
            saved={'stage':scene['id'],'flags':[],'decisions':[]}
            _,meta=adv.present(char,edge,(story,saved,scene))
            if scene['id'] in stages:
                assert meta['art165']['src']==(adventure_art239.scene(story['id'],scene['id']) or f'/assets/road233/{short.lower()}_01.webp')
                assert scene['artFallback233']==story['art']
            else:
                assert meta['art165']['src']==story['art']
            assert meta['art165']['effects']==(['rise234'] if short in {'ROOF','MILK'} and scene['id']=='1' else [])
