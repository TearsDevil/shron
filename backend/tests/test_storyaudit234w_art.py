"""Four exact current-stage stills through the existing server projection."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import json
import hashlib
import pytest
from app.core.config import settings
from app.domains.world import adventure164 as adv
from app.domains.world import adventure_art165 as art

@pytest.mark.parametrize('story_id,stage',list(art.STILLS234W))
def test_234w_private_still_matches_admitted_stage_only(monkeypatch,story_id,stage):
    monkeypatch.setattr(settings,'enable_world_stories227',True)
    story=adv.catalogue()[story_id]
    scene=next(s for s in story['scenes'] if s['id']==stage)
    char=SimpleNamespace(appearance={},narrative={})
    saved={'stage':stage,'flags':[],'decisions':[]}
    edge={adv.SCENE:{'story':story_id,'stage':stage}}
    before=deepcopy((story,saved,scene,edge))
    event,meta=adv.present(char,edge,(story,saved,scene))
    assert event['description']==scene['text'] and meta['stage']==stage
    a=meta['art165']
    assert a['src'].endswith('/storyaudit234w-private/'+stage+'.webp') and not a['effects']
    assert art.scene(story_id,story['start_scene'])!=a
    assert art.scene('unrelated',stage) is None
    assert not art.result_key(story_id,stage,'stale-choice',None,{})
    base=Path(__file__).resolve().parents[2]
    p=base/'frontend/public'/a['src'].lstrip('/')
    m=next(r for r in json.loads((base/'qa/storyaudit234w/private-art.json').read_text())['files'] if r['file']==p.name)
    assert hashlib.sha256(p.read_bytes()).hexdigest()==m['sha256']
    assert before==(story,saved,scene,edge)
