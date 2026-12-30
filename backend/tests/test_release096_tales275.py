"""Directed native admission for both short tales, no global difficulty pilot."""
import pytest
from copy import deepcopy
from app.core.config import settings
from app.models.game import Character
from app.domains.world import adventure164 as adv
from .test_adventure164 import _enabled,make,saved,possible_paths,follow
from .test_package5_integration import test_client,fresh_hut_per_test
from .test_mire060 import game_view

@pytest.mark.parametrize('name,end',[('GOOSE','FARE'),('GOOSE','FREE'),('GOOSE','COLD'),('GOOSE','DEBT'),('BATH','NAME'),('BATH','SCRUB'),('BATH','DRAFT'),('BATH','RING')])
@pytest.mark.asyncio
async def test_proposed_tale_real_end(test_client,fresh_hut_per_test,monkeypatch,name,end):
 for k in ('enable_tales275','enable_context279','enable_wisdom266','enable_cudgel266','enable_depth284'):monkeypatch.setattr(settings,k,True)
 for k in ('enable_difficulty260','enable_balance275','enable_balance278'):monkeypatch.setattr(settings,k,False)
 c,s=test_client;story=adv.catalogue({})['ADV_275_'+name];cid,h,_=await make(c,s,story,open_scene=False)
 async with s() as db:
  ch=await db.get(Character,cid);raw=deepcopy(ch.narrative);adv.start_scene(ch,raw,raw['edge'],story);ch.narrative=raw;await db.commit()
 v=await game_view(c,h);goal='END_275_'+name+'_'+end
 paths=list(possible_paths(story,lambda _,o:o.get('ending_id')==goal))
 path=min(paths,key=lambda p:(sum(len(o.get("effects",())) for _,o in p),len(p)))
 monkeypatch.setattr(settings,'enable_tales275',False)
 await follow(c,h,v,story,path,concur_last=True)
 r=(await saved(s,cid))[adv.STATE][story['id']];assert goal in r['endings']
