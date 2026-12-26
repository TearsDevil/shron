"""Felix integration contracts; database/concurrency assertions are native QA."""
from copy import deepcopy
from types import SimpleNamespace
import uuid
import pytest
from app.core.config import settings
from app.domains.world import fate201 as f,fate200 as r,custody201 as custody,felix212

def test_roster_disabled_and_saved_projection(monkeypatch):
    monkeypatch.setattr(settings,'enable_fate201',True)
    monkeypatch.setattr(settings,'enable_fate212',False)
    assert not f.new_tales_enabled(f.FUNERAL)
    assert not f.new_tales_enabled(f.FELIX_MAP)
    run={'story':f.FUNERAL,'stage':None,'ending':'END_COLLAPSE'}
    state={'revision':11,'run':run,'archives':{f.FERRY:{'story':f.FERRY,'stage':None}}}
    selected,target=f.select_story(state,f.FERRY)
    assert target==f.FERRY and selected['archives'][f.FUNERAL]==run
    assert f.saved_tale({f.PRESENCE:{'story':f.FUNERAL}})
    assert state['run']==run
    with pytest.raises(Exception):f.select_story({'run':{**run,'stage':'S01'}},f.STORY)

def item(char,code):
    return SimpleNamespace(id=uuid.uuid4(),owner_char_id=char.id,hut_id=char.hut_id,template_code=code,category='RESOURCE',equipped_slot=None,quantity=1,durability=1,max_durability=1,genetics={})
def test_distinct_custody_holders_and_exact_return():
    char=SimpleNamespace(id=uuid.uuid4(),hut_id=uuid.uuid4())
    a,b=item(char,'ash_dust'),item(char,'bast')
    run={'story':f.FUNERAL,'step':1,'custody':{}}
    assert r.capture_items(char,run,[a])==1
    assert r.leave_items(run)==1
    assert custody._payload(run['custody'][str(a.id)])['holder']=='felix_funeral'
    run['story']=f.FELIX_MAP;run['step']=2
    assert r.capture_items(char,run,[a,b])==1
    assert r.return_items(char,run,[a,b],recover=True)==0
    assert r.return_items(char,run,[a,b])==1
    assert run['custody'][str(a.id)]['state']=='left'
    run['story']=f.FUNERAL;run['step']=3
    assert r.return_items(char,run,[a,b],recover=True)==1
    assert run['custody'][str(a.id)]['state']=='returned'
    assert len({str(a.id),str(b.id)})==2

def test_committed_relation_markers_are_idempotent_and_death_irreversible():
    char=SimpleNamespace(narrative={})
    marker='felix_saved:'+f.FUNERAL+':O1'
    felix212.apply_flags(char,[marker]); before=deepcopy(char.narrative)
    felix212.apply_flags(char,[marker]);assert char.narrative==before
    assert felix212.read(char.narrative)['rescues']==1
    felix212.apply_flags(char,['felix_dead:'+f.FUNERAL+':O2'])
    felix212.apply_flags(char,['felix_trusted:'+f.FELIX_MAP+':O3'])
    assert felix212.read(char.narrative)['dead'] is True

@pytest.mark.parametrize('story',f.FELIX_STORIES)
def test_catalogue_contract_and_no_preview_spoilers(story):
    cat=f.catalogue(story)
    assert cat['region']==f.region_id(story)
    assert len(cat['scenes'])>=18
    assert len(cat['endings'])>= (12 if story==f.FUNERAL else 15)
    assert len(set(e['id'] for e in cat['endings']))==len(cat['endings'])
    assert all(c.get('label') and not any(x in c['label'].lower() for x in ('%','вероятность','гарантированно','проверка силы','проверка ловкости')) for s in cat['scenes'] for c in s['choices'])

def test_dead_felix_memorial_once_and_exact_recovery(monkeypatch):
    monkeypatch.setattr(settings,'enable_fate201',True);monkeypatch.setattr(settings,'enable_fate212',True)
    monkeypatch.setattr(settings,'enable_fate201_new_tales',True)
    char=SimpleNamespace(narrative={})
    felix212.apply_flags(char,['felix_dead:road:scene'])
    assert f.can_memorial_felix(char,None,f.FUNERAL)
    assert not f.can_memorial_felix(char,{'felixMemorial212':True},f.FUNERAL)
    assert not f.can_memorial_felix(char,None,f.FELIX_MAP)
    prior={'ending':'END_DEATH','custody':{'x':{'state':'left','holder':'felix_funeral'}}}
    assert f.can_recover_felix(char,prior,f.FUNERAL)
    assert not f.can_recover_felix(char,prior,f.FELIX_MAP)
    monkeypatch.setattr(settings,'enable_fate212',False)
    assert not f.can_memorial_felix(char,None,f.FUNERAL)
    assert f.can_recover_felix(char,prior,f.FUNERAL)

def test_art_scene_sources_exist_and_burial_no_spoiler():
    from pathlib import Path
    root=Path(__file__).resolve().parents[2]/'frontend/public/assets'
    for story in f.FELIX_STORIES:
        for scene in f.catalogue(story)['scenes']:
            key=scene.get('art')
            if not key:continue
            if key.startswith('bg_'):assert (root/'042'/key).is_file()
            else:assert (root/'fate201-private'/key.replace('.jpg','.webp')).is_file()
    assert next(s for s in f.catalogue(f.FUNERAL)['scenes'] if s['id']=='F26').get('art') is None
