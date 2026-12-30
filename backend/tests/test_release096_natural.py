"""One real fresh campaign route into a 284 extension; no direct game-state writes.
Clock advances only for native sleep; seeded ordinary RNG, no selected outcome override.
"""
import json,uuid,time,random
from pathlib import Path
import pytest
from app.core.config import settings
from app.domains.world import adventure164 as adv,progression222 as p
from .test_package5_integration import test_client,fresh_hut_per_test
from .test_prologue217 import BOT

@pytest.fixture
def play_profile(monkeypatch):
 root=Path(__file__).resolve().parents[2]
 release=json.loads((root/"qa/release239/release-flags.json").read_text())
 for val,group in ((True,"required_true"),(False,"required_false")):
  for k in release[group]:
   if hasattr(settings,k.lower()):monkeypatch.setattr(settings,k.lower(),val)
 for k,v in {"app_env":"development","bot_token":BOT,"mire063_mode":"on","ridge067_mode":"on","fate201_secret":"synthetic-096-private-only-key","enable_relic252":True}.items():monkeypatch.setattr(settings,k,v)
 old=time.time;elapsed=[0];monkeypatch.setattr(time,"time",lambda:old()+elapsed[0]);rng=random.getstate();random.seed(322)
 try:yield elapsed
 finally:random.setstate(rng)
from .test_first_evening224 import to_bench
from .test_play254 import Journey,public_record
from .test_adventure164 import possible_paths,action_for
from .test_fate203_recovery_transport import state

@pytest.mark.asyncio
async def test_real_new_extension_and_drain(test_client,fresh_hut_per_test,play_profile,monkeypatch):
 for k in ('enable_wisdom266','enable_cudgel266','enable_context279','enable_depth284','enable_tales275'):monkeypatch.setattr(settings,k,True)
 c,s=test_client;uid,h,me,v=await to_bench(c,monkeypatch,s,preset='preset_f_herbalist_0',origin='herbalist',warm=False)
 w=(await c.get('/v030/wisdom266',headers=h)).json();assert w['version']=='update096' and 'дубина' in w['changes']['changed']
 ack=await c.post('/v030/wisdom266',headers=h,json={'id':'update096','disposition':'skipped'});assert ack.status_code==200 and ack.json()['versionStatus']=='skipped'
 cid=uuid.UUID(me['id']);trace=[{'checkpoint':'native registration and bench',**public_record(v)}];j=Journey(c,s,h,uid,'Испытатель',trace,play_profile);target='ADV_164_05_LAST_FIRE';ending=None
 try:
  for a in ('first_weapon_crafted','first_weapon_equipped','ready_night','upstairs','door_exited','depart','fallen_birch','pry_bark_with_tool_or_hand','home','first_expedition_resolved','door_entered','loot_deposited_to_chest'):v=await j.step(v,a)
  while not v['done']:v=await j.step(v,v['dialogue']['choices'][0]['id'] if v.get('dialogue') else v['action'])
  for n in range(12):
   if v['selfVitals']['hp']<65 or v['selfVitals']['stamina']<65:v=await j.sleep(v)
   v=await j.step(v,'depart:road:0:0')
   for _ in range(45):
    e=v.get('edge') or {}
    if not e:break
    if (e.get('adventureOffer164') or {}).get('id')==adv.OPEN+target:
     v=await j.step(v,adv.OPEN+target);story=adv.catalogue()[target]
     finals={x['id'] for x in story['endings'] if x['id'].startswith('X284_') and x['outcome_type']=='good'}
     if not finals:finals={x['id'] for x in story['endings'] if x['id'].startswith('X284_') and x['outcome_type'] not in adv.FATAL}
     paths=[path for path in possible_paths(story,lambda _,o:o.get('ending_id') in finals,external=frozenset({'STORY_284_ENTRY'})) if path[0][1]['id']=='X284_FIRE_ENTRY']
     path=min(paths,key=lambda v:(sum(len(o.get('effects',())) for _,o in v),len(v)))
     for i,(stage,choice) in enumerate(path):
      visible=next(x for x in v['edge']['event']['choices'] if x['id']==action_for(story,stage,choice))
      assert not visible.get('unavailable'),visible
      v=await j.step(v,visible['id'])
      if i==0:
       monkeypatch.setattr(settings,'enable_depth284',False);v,_=await j.reload(v)
     ending=path[-1][1]['ending_id'];break
    if e.get('complete'):break
    if e.get('enemy'):action='strike' if v['selfVitals']['hp']>=30 and v['selfVitals']['stamina']>=5 else 'retreat'
    elif e.get('event'):
     legal=[x for x in e['event']['choices'] if not x.get('unavailable') and x.get('stamina_cost',0)<=v['selfVitals']['stamina'] and all(e.get('stock',{}).get(k,0)>=q for k,q in x.get('supplies',{}).items())]
     action=min(legal,key=lambda x:(x.get('stamina_cost',0),len(x.get('supplies',{}))))['id'] if legal else 'retreat'
    else:action='path:0' if v['selfVitals']['stamina']>=8 else 'home'
    v=await j.step(v,action)
   if v.get('edge'):v=await j.step(v,'home')
   v,_=await j.reload(v)
   if ending:break
  assert ending
  raw=(await state(s,cid))['raw'];assert ending in raw[adv.STATE][target]['endings'];assert raw[adv.STATE][target]['lastEnding']==ending
 finally:
  out=Path(__file__).resolve().parents[2]/'qa/release096/evidence/natural-extension.json';out.parent.mkdir(parents=True,exist_ok=True)
  out.write_text(json.dumps({'ending':ending,'scope':__doc__,'trace':trace},ensure_ascii=False,indent=2,default=str))
