"""Three exact neck appearances: no persisted changes or protective semantics."""
from copy import deepcopy
from types import SimpleNamespace
import pytest
from app.domains.world.visual182 import world_kit182
from app.domains.combat.appearance_120 import visual_accessories179d
from app.models.game import CharacterGender,ItemCategory
HERO=SimpleNamespace(appearance={'preset':'preset_m_hunter_0'},gender=CharacterGender.MALE)
SPECS=[('bark_sign','bark_sign','Берестяной знак',None),('bark_sign','160_bark_ward','Берестяной знак очага','UNCOMMON'),('amber_ward_talisman','160_frost_ward','Оберег последней оттепели','RELIC')]
def item(spec):
 base,code,name,r=spec
 return SimpleNamespace(template_code=base,equipped_slot='NECK',category=ItemCategory.ARMOR,quantity=1,durability=40,max_durability=50,genetics={'custom_name':name,**({'equipment160':code,'equipment160Meta':{'rarity':r}} if r else {})})
@pytest.mark.parametrize('spec',SPECS)
def test_exact_188(spec):
 x=item(spec);before=deepcopy(x);expected={'code':spec[1],'name':spec[2],'slot':'NECK','condition':80}
 assert visual_accessories179d([x])==[expected]
 assert world_kit182(HERO,[x])['visualAccessories']==[expected]
 assert world_kit182(HERO,[x],public=True)['visualAccessories']==[{**expected,'condition':1}]
 assert x==before
@pytest.mark.parametrize('spec',SPECS)
@pytest.mark.parametrize('bad',['bag','wrong_slot','broken','duplicate','wrong_name','category','quantity','unknown_variant'])
def test_invalid_188(spec,bad):
 x=item(spec);rows=[x]
 if bad=='bag':x.equipped_slot=None
 if bad=='wrong_slot':x.equipped_slot='MAIN_HAND'
 if bad=='broken':x.durability=0
 if bad=='duplicate':rows.append(deepcopy(x));rows[-1].durability=0
 if bad=='wrong_name':x.genetics['custom_name']='Чужое имя'
 if bad=='category':x.category=ItemCategory.TOOL
 if bad=='quantity':x.quantity=2
 if bad=='unknown_variant':x.genetics['equipment160']='other_variant'
 assert visual_accessories179d(rows)==[]
@pytest.mark.parametrize('spec',SPECS[1:])
@pytest.mark.parametrize('bad',['base','rarity','missing_meta','name_only'])
def test_wrong_variant(spec,bad):
 x=item(spec)
 if bad=='base':x.template_code='amber_ward_talisman' if x.template_code=='bark_sign' else 'bark_sign'
 if bad=='rarity':x.genetics['equipment160Meta']['rarity']='RARE'
 if bad=='missing_meta':del x.genetics['equipment160Meta']
 if bad=='name_only':del x.genetics['equipment160']
 assert visual_accessories179d([x])==[]
