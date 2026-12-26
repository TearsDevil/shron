"""Targeted paid magic proof on actual Ridge and native Item shape (no live DB)."""
from copy import deepcopy
from types import SimpleNamespace as NS
import uuid, asyncio
import pytest
from app.core.game_data import game_data_manager
from app.domains.combat import fate201_magic as m, ridge_067 as ridge, gear_062 as gear
from app.domains.combat.service import _calc_character_combat_power
from app.domains.world import fate200 as f
SECRET=b'isolated-test-201-not-live-key-000000'
FAMILY={'short':'iron_cleaver','long':'hunter_spear','blunt':'knotted_cudgel','staff':'ember_brand'}
NOW=1750000000

@pytest.fixture(scope="module",autouse=True)
def native_game_data():
    asyncio.run(game_data_manager.reload("magic201"))

def row(char,code,cat='RESOURCE',qty=5,slot=None,gen=None,rarity='MYTHIC'):
 return NS(id=uuid.uuid4(),owner_char_id=char.id,hut_id=char.hut_id,template_code=code,category=cat,quantity=qty,
  equipped_slot=slot,durability=100,max_durability=100,quality_score=75,genetics=gen or {},rarity=rarity)
def setup(code, *, force=True):
 d=f.INCANTATIONS[code];c=NS(id=uuid.uuid4(),hut_id=uuid.uuid4(),hp=100,max_hp=100,stamina=100,max_stamina=100,skills={},traits={},narrative={})
 w=row(c,FAMILY[d['family'][0]],'WEAPON',1,'MAIN_HAND',{'active_skill':None,'stats':{'dmg_min':14,'dmg_max':20}})
 f.roll_incantation(w,SECRET,'birth',force=code if force else None); items=[w,*[row(c,k) for k in d['price']]]
 state={'now':NOW,'step':0,'curses':{},'cooldowns':{},'custody':{}}
 kind=d['benefit'];foe,seed=('frost_wanderer',0) if kind=='ward' else ('boundary_guard',1) if kind in ('guard','rally') else ('slope_wolf',1) if kind in ('quiet','escape') else ('slope_wolf',3)
 kit=gear.build_loadout(items,gear160=True,preparation166=True,trait169=True)
 b=ridge.start(foe,hp=c.hp,stamina=c.stamina,seed=seed,gear_loadout=kit,weapon_condition=w.durability)
 b['weaponItemId']=str(w.id)
 if kind=='break':b['opening']=True
 m.pin_battle(b,True);return c,state,items,b,w

@pytest.mark.parametrize('code',[k for k,v in f.INCANTATIONS.items() if not v.get("exclusive")])
def test_each_magic_native_turn_cost_and_instance(code):
 c,s,items,b,w=setup(code);d=f.INCANTATIONS[code]
 assert m.ready(c,s,items,b)==code and isinstance(w.genetics['active_skill'],dict)
 assert w.genetics['active_skill']['code']==code
 before=f.resources(c,s,items);du=w.durability; original=deepcopy(w.genetics)
 next_=m.cast_turn(c,s,items,b,SECRET,expected_revision=b['revision'])
 assert next_['revision']==b['revision']+1 and next_['incantationReceipt201']['code']==code
 assert all(f.resources(c,s,items)[k]==before[k]-n for k,n in d['price'].items())
 assert du-w.durability>=next_['incantationReceipt201']['extraWear']>=1
 assert next_['incantationReceipt201']['hpCost']==d['hp'] and next_['incantationReceipt201']['staminaCost']==d['stamina']
 assert c.hp==next_['hp'] and c.stamina==next_['stamina']
 assert m.ready(c,s,items,next_) is None # cooldown
 assert f.roll_incantation(w,SECRET,'repair/equip')==code and w.genetics==original
 if d.get('risk'):assert d['risk'] in f.active_curses(s)
 copied=deepcopy(w);copied.id=uuid.uuid4();assert f.incantation(copied) is None

@pytest.mark.parametrize('failure',['stale','dead_grip','held','no_material','low_hp','low_stamina','broken','wrong_uuid','old_battle'])
def test_no_partial_debit_on_unavailable(failure):
 c,s,i,b,w=setup('nameless_flame');revision=b['revision']
 if failure=='stale':revision+=1
 if failure=='dead_grip':f.inflict(s,'dead_grip')
 if failure=='held':s['custody'][str(w.id)]={'state':'held'}
 if failure=='no_material':i[1].quantity=0
 if failure=='low_hp':c.hp=b['hp']=7
 if failure=='low_stamina':c.stamina=b['stamina']=10
 if failure=='broken':w.durability=b['weaponCondition']=1
 if failure=='wrong_uuid':b['weaponItemId']=str(uuid.uuid4())
 if failure=='old_battle':b.pop(m.FLAG)
 previous=(c.hp,c.stamina,deepcopy(s),[(x.quantity,x.durability) for x in i]);before=deepcopy(b)
 with pytest.raises(f.RuleError):m.cast_turn(c,s,i,b,SECRET,expected_revision=revision)
 assert previous==(c.hp,c.stamina,s,[(x.quantity,x.durability) for x in i]) and b==before

@pytest.mark.parametrize('code,action',[('knot_guard','guard'),('silence_step','flank'),('ember_mark','cover')])
def test_passive_exact_native_action(code,action):
 c,s,i,b,w=setup(code);assert m.passive_trigger(c,s,i,b,action)
 q=f.resources(c,s,i);nc=m.cast_turn(c,s,i,b,SECRET,expected_revision=0,normal_action=action,passive=True)
 assert nc['revision']==1 and all(f.resources(c,s,i)[k]==q[k]-n for k,n in f.INCANTATIONS[code]['price'].items())


def test_neutral_legacy_and_null_creation():
 c,s,i,b,w=setup('ash_edge');w2=deepcopy(w);w2.id=uuid.uuid4();w2.genetics={'active_skill':None};
 # Native crafting row has present null key, not a preexisting legacy skill.
 assert f.roll_incantation(w2,SECRET,'birth',force='ash_edge')=='ash_edge'
 assert w2.genetics['active_skill']['code']=='ash_edge'
 legacy=deepcopy(w);legacy.id=uuid.uuid4();legacy.genetics={'active_skill':{'code':'heavy_slam','name':'old'}};orig=deepcopy(legacy.genetics)
 assert f.roll_incantation(legacy,SECRET,'birth',force='ash_edge') is None and legacy.genetics==orig
 assert _calc_character_combat_power(c,[legacy])[1]=='heavy_slam'
 assert _calc_character_combat_power(c,[w])[1] is None
 no=deepcopy(w);no.id=uuid.uuid4();no.rarity='TRASH';no.genetics={'active_skill':None};assert f.roll_incantation(no,SECRET,'birth') is None
 assert no.genetics['incantation090']['definition_id'] is None;assert f.roll_incantation(no,SECRET,'re-equip',force='ash_edge') is None


def test_native_optional_effect_baseline_identical_and_blocked_strike():
 c,s,i,b,w=setup('ash_edge');b0=deepcopy(b);assert ridge.advance(b,'heavy')==ridge.advance(b,'heavy',incantation_effect=None) and b==b0
 # Leshy hard wind-up deliberately zeroes hit. Optional effect cannot create a phantom hit.
 kit=b['gearKit'];test=ridge.start(ridge.LESHY,hp=100,stamina=100,seed=0,gear_loadout=kit,weapon_condition=100)
 for seed in range(12):
  test['seed']=seed
  if ridge._intent(test) in ridge.leshy179.HEAVY_TELLS:break
 a=ridge.advance(test,'heavy');magic=ridge.advance(test,'heavy',incantation_effect='force')
 assert a['enemyHp']==test['enemyHp']==magic['enemyHp']
