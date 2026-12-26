"""Directed legacy appearance repair regressions (test DB only)."""
from copy import deepcopy
from types import SimpleNamespace
import uuid
import asyncio
import pytest
from sqlalchemy import select
from app.core.config import settings
from app.domains.combat.appearance_120 import appearance_view211a, combat_appearance
from app.domains.world.visual182 import world_kit182
from app.models.game import Character, CharacterGender, Item, ItemCategory
from tests.test_package5_integration import _build_signed_init_data, test_client, fresh_hut_per_test
from ._home_clock229 import fixed_home_clock229,initialized_legacy_home229


@pytest.mark.parametrize("gender,wrong,preset", [
    (CharacterGender.MALE,None,"preset_m_hunter_0"),
    (CharacterGender.FEMALE,"preset_m_wanderer_0","preset_f_herbalist_0"),
    (CharacterGender.MALE,"unsupported_legacy","preset_m_fisherman_0"),
])
@pytest.mark.asyncio
async def test_explicit_reselection_preserves_character(test_client,monkeypatch,gender,wrong,preset,fresh_hut_per_test,fixed_home_clock229):
    client,sessions=test_client
    token="211001:TEST_BOT_TOKEN"
    monkeypatch.setattr(settings,"bot_token",token)
    monkeypatch.setattr(settings,"app_env","production")
    auth=await client.post("/auth/telegram",json={"init_data":_build_signed_init_data(uuid.uuid4().int%2**50,"QA",token)})
    assert auth.status_code==200
    payload=auth.json()
    cid=uuid.UUID(payload["snapshot"]["me"]["id"])
    headers={"Authorization":"Bearer "+payload["access_token"]}
    # A true new player must still go through existing onboarding.
    new=await client.post("/hut/appearance/resolve",headers=headers,json={"preset":"preset_m_hunter_0"})
    assert new.status_code==409
    # Owner-authorized read-only diagnosis: pre-customization resident may
    # already have completed onboarding without any selected preset.
    old=({"customized":False,"hairstyle":"cropped","clothing":"peasant_linen","headgear":"none"}
         if wrong is None else {"customized":True,"origin":"hunter","hairstyle":"cropped","preset":wrong})
    async with sessions() as db:
        char=await db.get(Character,cid)
        char.gender=gender
        char.appearance=old
        char.customization_completed=wrong is not None
        char.avatar_variant=0
        char.onboarding_step=5
        char.narrative={"resident":True,"room":"izba","position":[185,765],"revision":9}
        char.hp=70
        char.stamina=25
        char.skills={"crafting":{"level":2,"xp":12}}
        char.traits={"DARING":3}
        char.unlocked_recipes=["old_recipe"]
        item=Item(owner_char_id=cid,hut_id=char.hut_id,template_code="knotted_cudgel",
                  category=ItemCategory.WEAPON,quantity=1,durability=22,max_durability=27,
                  equipped_slot="MAIN_HAND",genetics={"name":"Суковатая дубина"})
        db.add(item)
        await db.commit()
        original=(char.gender,char.narrative,char.hp,char.stamina,char.skills,char.traits,char.unlocked_recipes,
                  char.onboarding_step,char.customization_completed,char.name,char.id,char.hut_id,char.avatar_variant)
        item_id=item.id
    before=await client.get("/hut/snapshot",headers=headers)
    assert before.status_code==200,before.text
    me=before.json()["me"]
    assert me["legacyAppearance211a"] and "preset" not in me["appearance"]
    story=await client.get("/v030/snapshot",headers=headers)
    assert story.status_code==200,story.text
    assert story.json()["preset"] is None
    invalid=await client.post("/hut/appearance/resolve",headers=headers,json={"preset":"preset_m_wanderer_0" if gender==CharacterGender.FEMALE else "preset_f_scout_0"})
    assert invalid.status_code==400
    # Two concurrent identical requests must not double-write anything.
    res,duplicate=await asyncio.gather(*[client.post("/hut/appearance/resolve",headers=headers,json={"preset":preset}) for _ in range(2)])
    assert res.status_code==duplicate.status_code==200,(res.text,duplicate.text)
    repaired=res.json()["snapshot"]["me"]
    assert repaired["appearance"]=={**old,"preset":preset}
    assert not repaired["legacyAppearance211a"]
    assert repaired["inventory"]==me["inventory"]
    again=await client.get("/v030/snapshot",headers=headers)
    assert again.json()["preset"]==preset
    repeat=await client.post("/hut/appearance/resolve",headers=headers,json={"preset":preset})
    assert repeat.status_code==200
    different="preset_m_guardsman_0" if gender==CharacterGender.MALE else "preset_f_scout_0"
    assert (await client.post("/hut/appearance/resolve",headers=headers,json={"preset":different})).status_code==409
    async with sessions() as db:
        char=await db.get(Character,cid)
        after=(char.gender,char.narrative,char.hp,char.stamina,char.skills,char.traits,char.unlocked_recipes,
                  char.onboarding_step,char.customization_completed,char.name,char.id,char.hut_id,char.avatar_variant)
        # QA045's canonical first recovery anchor is expected on initial
        # snapshot, never an appearance mutation or an economy/story change.
        expected=(original[0],initialized_legacy_home229(original[1],fixed_home_clock229),*original[2:])
        assert expected==after
        item=await db.get(Item,item_id)
        assert item.durability==22 and item.max_durability==27 and item.equipped_slot=="MAIN_HAND"
        kit=world_kit182(char,[item])
        assert kit["weapon"]["code"]=="knotted_cudgel"


@pytest.mark.parametrize("raw", [None,[],["preset_f_scout_0"],"bad",{"preset":"preset_m_hunter_0"},{"preset":"invalid"}])
def test_unresolved_dto_does_not_invent_nor_mutate(raw):
    char=SimpleNamespace(gender=CharacterGender.FEMALE,appearance=deepcopy(raw))
    assert "preset" not in appearance_view211a(char)
    assert "preset" not in appearance_view211a(char,private=True)
    assert combat_appearance(char)=={"model":"female"}
    assert char.appearance==raw


@pytest.mark.parametrize("gender,preset", [
    ("MALE","preset_m_"+p+"_0") for p in ("hunter","wanderer","guardsman","fisherman")
]+[("FEMALE","preset_f_"+p+"_0") for p in ("herbalist","craftsman","fisher","scout","leatherworker")])
def test_all_exact_identities_unchanged(gender,preset):
    char=SimpleNamespace(gender=CharacterGender(gender),appearance={"preset":preset,"origin":"private"})
    assert appearance_view211a(char)=={"preset":preset}
    assert appearance_view211a(char,private=True)==char.appearance
