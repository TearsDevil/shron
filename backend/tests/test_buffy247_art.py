"""247 art is a read-only projection of the exact current authored stage."""
from copy import deepcopy
from types import SimpleNamespace
from app.domains.world import adventure164 as adv, buffy245_stories as b, buffy246_art as art, felix212


def test_247_exact_scene_mapping_and_dead_interruption():
    expected={b.COURT:{'N0':'COURT_SUMMONS','N1':'COURT_SUMMONS','N4':'COURT_BRIDGE_DRY','N5':'COURT_BRIDGE_DRY'},b.HOUSE:{'N7':'ROOT_BEAM'},b.TRADE:{f'N{i}':'FELIX_MARKET_NEUTRAL' for i in (23,24,25,26,29)}}
    alive={felix212.KEY:{'seen':['prior']}}
    dead={felix212.KEY:{'seen':['prior'],'dead':True}}
    for sid in b.IDS:
        for i in range(40):
            stage=f'N{i}';name=expected.get(sid,{}).get(stage)
            value='/assets/buffy246/BUFFY_245_'+name+'.webp' if name else None
            assert art.scene247(sid,stage,alive)==value
            assert art.scene247(sid,stage,dead)==(None if sid==b.TRADE else value)
            assert art.scene247(sid,stage,alive,interrupted=True) is None
            assert art.scene247(sid,f'E{i}',alive) is None
    assert art.scene247(b.TRADE,'N23',None) is None


def test_247_current_projection_retains_fallback_text_choices_and_is_read_only():
    graph=b.extend({});alive={felix212.KEY:{'seen':['prior']}};char=SimpleNamespace(narrative=alive)
    for sid in (b.HOUSE,b.COURT,b.TRADE):
        story=graph[sid]
        for scene in story['scenes']:
            saved={'stage':scene['id'],b.LOCAL:{}};edge={'stockBuffy245':10}
            prior=deepcopy((story,saved,scene,edge,alive))
            event,meta=adv.present(char,edge,(story,saved,scene))
            still=art.scene247(sid,scene['id'],alive)
            assert event['description']==b.description(story,saved,scene)
            assert event['art']==meta['art']==scene['art232']
            if still:assert meta['art165']=={'src':still,'effects':[],'roadScene':True}
            else:assert not meta.get('art165',{}).get('src','').startswith('/assets/buffy246/BUFFY_245_')
            assert (story,saved,scene,edge,alive)==prior
    story=graph[b.TRADE];saved={'stage':'N23'};dead={felix212.KEY:{'dead':True}}
    interruption=b.interruption(dead,story,saved)
    event,meta=adv.present(SimpleNamespace(narrative=dead),{},(story,saved,interruption))
    assert event['art']==meta['art']=='/assets/shron221-private/backgrounds/blackwoods.webp'
    assert 'FELIX_MARKET' not in str(meta)
    assert event['choices'][0]['label']=='Оставить пустой лоток'
