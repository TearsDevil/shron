"""P0 old persisted solo battle; synthetic, local PG only. No live player access."""
from copy import deepcopy
import pytest
from sqlalchemy import select
from app.core.config import settings
from app.models.game import Character, Item, User
from app.api import mire_063
from app.domains.world import mire063
from app.domains.combat import sandbox_061 as combat
from .test_mire063 import isolated,player,get,post
from .test_package5_integration import fresh_hut_per_test,test_client,_build_signed_init_data

@pytest.mark.parametrize('stamina,action',[(0,'guard'),(6,'guard'),(6,'retreat')])
@pytest.mark.asyncio
async def test_old_gatekeeper_save_can_read_guard_and_retreat(isolated,fresh_hut_per_test,monkeypatch,stamina,action):
 c,s=isolated;cid,h=await player(c,s)
 async with s() as db:
  char=await db.get(Character,cid);items=list((await db.scalars(select(Item).where(Item.owner_char_id==cid))).all());char.hp=51;char.stamina=stamina
  kit=mire_063.story_loadout(char,items);kit={**kit,'costs':{'attack':8,'heavy':25,'dodge':17}}
  b=combat.advance(combat.initial(),'start',kit,mire063.BOSS,enemy_seed=123);b.update(round=9,hp=51,stamina=stamina,enemyHp=79,intent='brace',lastEvent='Новая фаза. '+('Долгое усилие быстрее иссушает силы. '*8))
  old=mire063.initial();old.update(status='combat',episode='sluice',atHut=False,activeEnemy=mire063.BOSS,bossDiscovered=True,revision=79,battle=b,gearRows=mire_063.gear_rows(items));char.narrative={**char.narrative,mire063.KEY:old};tg=(await db.get(User,char.user_id)).tg_id;await db.commit()
 monkeypatch.setattr(settings,"bot_token","123456:SYNTHETIC_0961")
 signed=await c.post("/auth/telegram",json={"init_data":_build_signed_init_data(tg,"QA","123456:SYNTHETIC_0961")});assert signed.status_code==200
 assert signed.json()["snapshot"]["me"]["id"]==str(cid);h={"Authorization":"Bearer "+signed.json()["access_token"]}
 async def snapshot():
  async with s() as db:
   ch=await db.get(Character,cid);items=list((await db.scalars(select(Item).where(Item.owner_char_id==cid).order_by(Item.id))).all());return deepcopy(ch.narrative),ch.hp,ch.stamina,[(i.id,i.durability,i.quantity) for i in items]
 before=await snapshot();first=await get(c,h);second=await get(c,h);assert first['revision']==second['revision']==79 and first['combat']['round']==9
 assert first['combat']['player']['stamina']==stamina
 acts={a['id']:a for a in first['combat']['actions']};assert all(acts[k]['enabled'] and acts[k]['cost']==0 for k in ('guard','retreat'))
 assert not acts['attack']['enabled'] and not acts['dodge']['enabled'];assert await snapshot()==before
 bad=await post(c,h,first,'attack');assert bad.status_code==409;assert await snapshot()==before
 r=await post(c,h,first,action);assert r.status_code==200,r.text;assert r.json()['revision']==80
 replay=await post(c,h,first,action);assert replay.status_code==200;assert replay.json()['revision']==80
