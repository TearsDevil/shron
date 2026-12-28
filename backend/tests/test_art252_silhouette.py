"""Known variant silhouette, not fabricated fitted art, no item or state mutation."""
from copy import deepcopy
from types import SimpleNamespace
import pytest
from app.domains.combat.appearance_120 import BASE_SILHOUETTES252, visual_accessories179d
from app.domains.world.visual182 import world_kit182, rare_overlay_armor187, RIGS
from app.models.game import CharacterGender, ItemCategory

@pytest.fixture(autouse=True)
def active_authored_relic_preview(monkeypatch):
    from app.core.config import settings
    monkeypatch.setattr(settings, "enable_relic252", True)

CANONICAL = {
    "bast_lapti": ("Крепкие онучи и лапти", "BOOTS"),
    "marsh_boots": ("Болотные сапоги", "BOOTS"),
    "hide_coat": ("Куртка ходока", "BODY"),
    "bark_sign": ("Берестяной знак", "NECK"),
    "amber_ward_talisman": ("Янтарный оберег межи", "NECK"),
    "whetstone_strap": ("Точильный ремень с костью", "BELT"),
    "spiked_club": (None, "MAIN_HAND"),
    "iron_cleaver": (None, "MAIN_HAND"),
    "bark_buckler": (None, "OFF_HAND"),
}

def row(code):
    base,name,rarity=BASE_SILHOUETTES252[code]
    _,slot=CANONICAL[base]
    return SimpleNamespace(template_code=base, equipped_slot=slot,
        category=ItemCategory.WEAPON if slot=="MAIN_HAND" else ItemCategory.ARMOR,
        quantity=1,durability=40,max_durability=80,
        genetics={"equipment160":code,"custom_name":name,"equipment160Meta":{"rarity":rarity}})

def hero(preset):
    return SimpleNamespace(appearance={"preset":preset},gender=CharacterGender.MALE if preset.startswith("preset_m_") else CharacterGender.FEMALE)

def visible(kit,base):
    pieces=[kit["weapon"],kit["shield"],*kit["armor"],*kit["visualAccessories"]]
    return [p for p in pieces if p and p["code"]==base]

@pytest.mark.parametrize("code",BASE_SILHOUETTES252)
def test_exact_base_for_every_hero(code):
    x=row(code);before=deepcopy(x);base=x.template_code
    name,slot=CANONICAL[base]
    for preset in sorted(RIGS):
        h=hero(preset)
        show=visible(world_kit182(h,[x]),base)
        assert len(show)==1 and show[0]["condition"]==50
        if name: assert show[0]["name"]==name and show[0]["slot"]==slot
        public=visible(world_kit182(h,[x],public=True),base)
        assert len(public)==1 and public[0]["condition"]==1
    if slot in ("BOOTS","BODY"):
        old=[{"code":base,"name":x.genetics["custom_name"],"slot":slot,"condition":15}]
        assert rare_overlay_armor187(old,[x])==[{**old[0],"name":name}]
    if slot in ("NECK","BELT"):
        assert visual_accessories179d([x])==[{"code":base,"name":name,"slot":slot,"condition":50}]
    assert x==before

@pytest.mark.parametrize("code",[c for c,(b,*_) in BASE_SILHOUETTES252.items() if CANONICAL[b][0]])
@pytest.mark.parametrize("problem",["bad_name","bad_rarity","unknown_variant","broken","duplicate","unequipped"])
def test_no_fictitious_overlay(code,problem):
    x=row(code);rows=[x]
    if problem=="bad_name":x.genetics["custom_name"]="Подделка"
    elif problem=="bad_rarity":x.genetics["equipment160Meta"]["rarity"]="COMMON"
    elif problem=="unknown_variant":x.genetics["equipment160"]="bogus"
    elif problem=="broken":x.durability=0
    elif problem=="duplicate":rows.append(deepcopy(x))
    elif problem=="unequipped":x.equipped_slot=None
    assert not visible(world_kit182(hero("preset_m_wanderer_0"),rows),x.template_code)

@pytest.mark.parametrize("code",["250_boots","250_ward"])
def test_full_relic_binding_before_base_art(code):
    # This assertion runs without a skip on the integrated 250B candidate;
    # our independent 250A+251 worktree cannot import the unpublished module.
    relic252=pytest.importorskip("app.domains.world.relic252")
    from uuid import uuid4
    from app.domains.combat.appearance_120 import base_silhouette252
    h=SimpleNamespace(id=uuid4(),hut_id=uuid4())
    base=SimpleNamespace(category="ARMOR",repair_cost={"bast":1})
    item=relic252.new_item(h,code,base)
    assert base_silhouette252(item)
    # A full item has owner/UUID, unlike the bounded public rig projection.
    item.genetics={**item.genetics,relic252.META:{**item.genetics[relic252.META],"binding":"another"}}
    assert not base_silhouette252(item)

def test_disabled_relic_not_projected(monkeypatch):
    from app.core.config import settings
    monkeypatch.setattr(settings,"enable_relic252",False)
    item=row("250_boots")
    assert not visible(world_kit182(hero("preset_m_wanderer_0"),[item]),item.template_code)
