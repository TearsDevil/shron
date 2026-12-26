"""Only actual canonical variant metadata changes presentation, never game stats."""
from types import SimpleNamespace
from copy import deepcopy
from uuid import uuid4
import pytest
from app.models.game import CharacterGender, ItemCategory
from app.domains.world.visual189 import PROPS189, project_prop189
from app.domains.world.visual182 import world_kit182
from app.domains.combat.visual186 import combat_kit186

HERO=SimpleNamespace(gender=CharacterGender.MALE,appearance={"preset":"preset_m_wanderer_0"})
def row(code):
 base,name,rarity,slot,cat=PROPS189[code]
 ident=uuid4()
 genetics={"equipment160":code,"custom_name":name,"equipment160Meta":{"rarity":rarity}}
 if code=="209_last_bank_oar":genetics["relic209Binding"]=str(ident)
 return SimpleNamespace(id=ident,template_code=base,equipped_slot=slot,category=cat,quantity=1,durability=50,max_durability=60,genetics=genetics)
@pytest.mark.parametrize("code",PROPS189)
def test_projection(code):
 x=row(code);before=deepcopy(x);which="weapon" if x.category==ItemCategory.WEAPON else "shield"
 visual=world_kit182(HERO,[x])[which]
 assert visual=={"code":x.template_code,"condition":83,"visualVariant189":code}
 assert world_kit182(HERO,[x],public=True)[which]=={**visual,"condition":1}
 if which=="weapon":
  assert combat_kit186(HERO,[x],str(x.id),40)[which]=={**visual,"condition":66}
 assert x==before
@pytest.mark.parametrize("code",PROPS189)
@pytest.mark.parametrize("bad",["name","rarity","slot","category","quantity","broken","base","metadata","duplicate","snapshot_name"])
def test_fail_closed(code,bad):
 x=row(code);slot=x.equipped_slot;spec=PROPS189[code];piece={"code":x.template_code,"condition":80,"name":spec[1]};rows=[x]
 if bad=="name":x.genetics["custom_name"]="fake"
 if bad=="rarity":x.genetics["equipment160Meta"]["rarity"]="COMMON"
 if bad=="slot":x.equipped_slot="TRAP"
 if bad=="category":x.category=ItemCategory.TOOL
 if bad=="quantity":x.quantity=2
 if bad=="broken":x.durability=0
 if bad=="base":x.template_code="other"
 if bad=="metadata":x.genetics["equipment160Meta"]="RARE"
 if bad=="duplicate":rows.append(deepcopy(x))
 if bad=="snapshot_name":piece["name"]="other"
 assert project_prop189(piece,rows,slot,require_name=True)==piece


def test_oar_forged_binding_is_not_projected():
 x=row("209_last_bank_oar");x.id=uuid4()
 visual=world_kit182(HERO,[x])["weapon"]
 assert "visualVariant189" not in visual


@pytest.mark.parametrize("metadata", [None, "RARE", [], True, 1])
def test_oar_malformed_metadata_is_not_projected(metadata):
 x=row("209_last_bank_oar");x.genetics["equipment160Meta"]=metadata
 assert "visualVariant189" not in world_kit182(HERO,[x])["weapon"]
