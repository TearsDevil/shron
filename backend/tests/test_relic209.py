from copy import deepcopy
from types import SimpleNamespace
import uuid, asyncio
import pytest
from app.domains.world import relic209 as r, fate200 as f
from app.domains.crafting import equipment160
from app.domains.world.visual189 import prop_variant189

@pytest.fixture(scope="module",autouse=True)
def native_game_data():
 from app.core.game_data import game_data_manager
 asyncio.run(game_data_manager.reload("relic209"))

def character():
 return SimpleNamespace(id=uuid.uuid4(),hut_id=uuid.uuid4(),narrative={},hp=100,stamina=100,skills={},traits={})

class DB:
 def __init__(self):self.items=[]
 def add(self,item):self.items.append(item)

@pytest.mark.asyncio
async def test_unique_terminal_ledger_survives_lost_item():
 db=DB();c=character();run={'story':r.STORY};rows=[]
 assert await r.settle(db,c,run,{'id':'END_209_16','relic209':True},rows) is None
 assert await r.settle(db,c,{'story':'other'},{'id':r.ENDING,'relic209':True},rows) is None
 item=await r.settle(db,c,run,{'id':r.ENDING,'relic209':True},rows)
 assert item is rows[0] and r.authentic(item) and f.incantation(item)==r.SPELL
 assert c.narrative[r.DEBT]['itemId']==str(item.id)
 item.quantity=0
 assert await r.settle(db,c,run,{'id':r.ENDING,'relic209':True},rows) is None
 assert len(db.items)==len(rows)==1 and not c.skills
 rows.clear(); assert await r.settle(db,c,run,{"id":r.ENDING,"relic209":True},rows) is None

def test_paid_bound_magic_no_spark_or_free_death_override():
 c=character();item=r.new_item(c);item.equipped_slot='MAIN_HAND'
 run={'step':0,'now':1,'curses':{},'cooldowns':{},'custody':{}}
 spec=f.INCANTATIONS[r.SPELL]
 assert f.ready_magic(c,run,[item]) is None
 materials=[SimpleNamespace(id=uuid.uuid4(),owner_char_id=c.id,template_code=k,category='RESOURCE',
                    quantity=n,genetics={},equipped_slot=None) for k,n in spec['price'].items()]
 items=[item,*materials]; observed=[]
 assert f.ready_magic(c,run,items)==r.SPELL
 f.apply_magic(c,run,items,r.SPELL,observed)
 assert c.hp==100-spec['hp'] and c.stamina==100-spec['stamina']
 assert item.durability==90-spec['wear'] and all(i.quantity==0 for i in materials)
 assert 'oath_bind' in run['curses'] and run['magic_guard']
 assert f.ready_magic(c,run,items) is None and not c.narrative
 copied=deepcopy(item);copied.id=uuid.uuid4();assert f.incantation(copied) is None
 ordinary=deepcopy(item);ordinary.genetics={};ordinary.id=uuid.uuid4()
 with pytest.raises(f.RuleError):f.roll_incantation(ordinary,b'secret','birth',force=r.SPELL)

def test_custody_and_two_hands():
 c=character();item=r.new_item(c);item.equipped_slot='MAIN_HAND'
 shield=SimpleNamespace(id=uuid.uuid4(),quantity=1,equipped_slot='OFF_HAND')
 from fastapi import HTTPException
 with pytest.raises(HTTPException):r.enforce_equip(item,[item,shield],'MAIN_HAND')
 with pytest.raises(HTTPException):r.enforce_equip(shield,[item,shield],'OFF_HAND')
 run={'step':0,'custody':{}}
 assert f.capture_items(c,run,[item])==1
 assert f.actual_weapon(c,run,[item]) is None and not item.equipped_slot
 assert f.return_items(c,run,[item])==1 and item.equipped_slot=='MAIN_HAND'
 assert prop_variant189(item,'MAIN_HAND')==r.CODE and equipment160.metadata(item)['id']==r.CODE
 assert f.incantation(item)==r.SPELL

def test_native_ridge_paid_turn(monkeypatch):
 from app.domains.combat import fate201_magic as m, ridge_067 as ridge, gear_062 as gear
 from app.core.config import settings
 c=character();c.max_hp=c.max_stamina=100
 item=r.new_item(c);item.equipped_slot='MAIN_HAND';spec=f.INCANTATIONS[r.SPELL]
 materials=[SimpleNamespace(id=uuid.uuid4(),owner_char_id=c.id,template_code=k,category='RESOURCE',
                    quantity=n,genetics={},equipped_slot=None,durability=50,max_durability=50) for k,n in spec['price'].items()]
 items=[item,*materials];state={'now':1,'step':0,'curses':{},'cooldowns':{},'custody':{}}
 kit=gear.build_loadout(items,gear160=True,preparation166=True,trait169=True)
 battle=ridge.start('boundary_guard',hp=100,stamina=100,seed=1,gear_loadout=kit,weapon_condition=90)
 battle['weaponItemId']=str(item.id);m.pin_battle(battle,True)
 assert m.ready(c,state,items,battle)==r.SPELL
 nxt=m.cast_turn(c,state,items,battle,b'private-test',expected_revision=0)
 assert nxt['revision']==1 and nxt['incantationReceipt201']['code']==r.SPELL
 assert nxt['incantationReceipt201']['hpCost']==spec['hp'] and all(i.quantity==0 for i in materials)
 assert m.ready(c,state,items,nxt) is None
