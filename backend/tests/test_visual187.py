"""Exact rare wearable DTOs: no crafting, stats or persistence changes."""
from copy import deepcopy
from types import SimpleNamespace
import pytest
from app.domains.world.visual182 import world_kit182, rare_overlay_armor187
from app.models.game import CharacterGender, ItemCategory

HERO = SimpleNamespace(appearance={"preset":"preset_m_hunter_0"},gender=CharacterGender.MALE)
COAT = ("hide_coat","160_wolf_coat","Куртка волчьей тропы","BODY")
BOOT = ("marsh_boots","160_raven_boots","Сапоги обходчика колоколов","BOOTS")
def item(spec):
    base,variant,name,slot=spec
    return SimpleNamespace(template_code=base, equipped_slot=slot, quantity=1, category=ItemCategory.ARMOR,
                           durability=20, max_durability=50, genetics={"equipment160":variant,
                           "equipment160Meta":{"rarity":"RARE"}, "custom_name":name})

@pytest.mark.parametrize("spec",[COAT,BOOT])
def test_exact_rare_visual_and_legacy_projection(spec):
    x=item(spec); original=deepcopy(x)
    kit=world_kit182(HERO,[x])
    assert kit["armor"]==[{"code":spec[1],"condition":40,"name":spec[2],"slot":spec[3]}]
    assert world_kit182(HERO,[x],public=True)["armor"][0]["condition"]==1
    old=[{"code":spec[0],"name":spec[2],"slot":spec[3],"condition":17}]
    prior=deepcopy(old)
    assert rare_overlay_armor187(old,[x])==[{**old[0],"code":spec[1]}]
    assert rare_overlay_armor187(old,[])==old
    assert old==prior and x==original

@pytest.mark.parametrize("spec",[COAT,BOOT])
@pytest.mark.parametrize("bad",["broken","bag","wrong","fake","no_meta","wrong_rarity","name_only","duplicate"])
def test_invalid_rare_never_promoted(spec,bad):
    x=item(spec); rows=[x]
    if bad=="broken":x.durability=0
    if bad=="bag":x.equipped_slot=None
    if bad=="wrong":x.template_code="bast_lapti"
    if bad=="fake":x.genetics["equipment160"]="160_road_coat"
    if bad=="no_meta":del x.genetics["equipment160Meta"]
    if bad=="wrong_rarity":x.genetics["equipment160Meta"]["rarity"]="UNCOMMON"
    if bad=="name_only":del x.genetics["equipment160"]
    if bad=="duplicate":rows.append(deepcopy(x));rows[-1].durability=0
    assert spec[1] not in [r["code"] for r in world_kit182(HERO,rows)["armor"]]
    old=[{"code":spec[0],"name":spec[2],"slot":spec[3],"condition":17}]
    assert rare_overlay_armor187(old,rows)==old

def test_legacy_foot_alias():
    x=item(BOOT);x.equipped_slot="FEET"
    assert world_kit182(HERO,[x])["armor"][0]["code"]==BOOT[1]
    y=deepcopy(x);y.equipped_slot="BOOTS";y.durability=0
    assert not world_kit182(HERO,[x,y])["armor"]

@pytest.mark.asyncio
async def test_resident_narrow_rarity_projection_not_raw_genetics():
    from app.domains.hut.service import equipped_resident_items
    from uuid import uuid4
    cid=uuid4()
    fake_row=(cid, COAT[3], COAT[0], ItemCategory.ARMOR, 1, 21, 60,
              "object", COAT[2], None, COAT[1], "object", "RARE", False)
    class Response:
        def all(self):return [fake_row]
    class DB:
        async def execute(self, query):
            # No entire Item/JSONB or inventory IDs; only bounded fields.
            assert len(query.selected_columns)==14  # extra boolean checks relic binding without exposing UUID or whole genetics
            return Response()
    row=(await equipped_resident_items(DB(),[cid]))[cid]
    assert row.public==[{"slot":COAT[3],"template_code":COAT[0]}]
    dto=world_kit182(HERO,row.visual_rows,public=True)
    assert dto["armor"]==[{"code":COAT[1],"condition":1,"name":COAT[2],"slot":COAT[3]}]
