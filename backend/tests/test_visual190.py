"""Existing uncommon variants get exact fitted art only, never gameplay changes."""
from copy import deepcopy
from types import SimpleNamespace
import pytest
from app.domains.world.visual182 import world_kit182, rare_overlay_armor187
from app.models.game import CharacterGender, ItemCategory
from .test_visual187 import HERO
SPECS=[
    ("hide_coat","160_road_coat","Дорожный кожаный поддоспешник","BODY"),
    ("bast_lapti","160_firm_lapti","Двойные ходовые лапти","BOOTS"),
]
def item(spec):
    base,variant,name,slot=spec
    return SimpleNamespace(template_code=base, equipped_slot=slot, quantity=1,category=ItemCategory.ARMOR,
        durability=30,max_durability=50,genetics={"equipment160":variant,
            "equipment160Meta":{"rarity":"UNCOMMON"},"custom_name":name})
@pytest.mark.parametrize("spec",SPECS)
def test_exact_projection_and_peer_redaction(spec):
    x=item(spec); original=deepcopy(x)
    legacy=[{"code":spec[0],"name":spec[2],"slot":spec[3],"condition":42}]
    assert world_kit182(HERO,[x])["armor"]==[{"code":spec[1],"condition":60,"name":spec[2],"slot":spec[3]}]
    peer=world_kit182(HERO,[x],public=True)["armor"][0]
    assert peer=={"code":spec[1],"condition":1,"name":spec[2],"slot":spec[3]}
    assert rare_overlay_armor187(legacy,[x])==[{**legacy[0],"code":spec[1]}]
    assert x==original and legacy[0]["code"]==spec[0]
@pytest.mark.parametrize("spec",SPECS)
@pytest.mark.parametrize("bad",["broken","bag","wrong_category","wrong_slot","wrong_rarity","wrong_base","name_only","wrong_name","missing_meta","duplicate"])
def test_invalid_uncommon_variant_not_promoted(spec,bad):
    x=item(spec); rows=[x]
    if bad=="broken":x.durability=0
    if bad=="bag":x.equipped_slot=None
    if bad=="wrong_category":x.category=ItemCategory.TOOL
    if bad=="wrong_slot":x.equipped_slot="MAIN_HAND"
    if bad=="wrong_rarity":x.genetics["equipment160Meta"]["rarity"]="RARE"
    if bad=="wrong_base":x.template_code="marsh_boots"
    if bad=="name_only":del x.genetics["equipment160"]
    if bad=="wrong_name":x.genetics["custom_name"]="Подделка"
    if bad=="missing_meta":del x.genetics["equipment160Meta"]
    if bad=="duplicate":rows.append(deepcopy(x));rows[-1].durability=0
    assert spec[1] not in [r["code"] for r in world_kit182(HERO,rows)["armor"]]
    legacy=[{"code":spec[0],"name":spec[2],"slot":spec[3],"condition":42}]
    assert rare_overlay_armor187(legacy,rows)==legacy
def test_old_feet_alias_and_mixed_equipment():
    coat,shoe=map(item,SPECS);shoe.equipped_slot="FEET"
    armor=world_kit182(HERO,[coat,shoe])["armor"]
    assert {row["code"] for row in armor}=={spec[1] for spec in SPECS}
    assert [row["slot"] for row in armor]==["BODY","FEET"]
