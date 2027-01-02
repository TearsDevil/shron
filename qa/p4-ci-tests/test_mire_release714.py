"""Independent P4 release-fence unit checks. Not a substitute for real PG/API."""
from copy import deepcopy
from types import SimpleNamespace
from uuid import uuid4
import pytest
from sqlalchemy.engine import make_url
from fastapi import HTTPException
from app.core.config import settings
from app.core.game_data import game_data_manager
from app.models.game import Item, ItemCategory, ItemRarity
from app.domains.combat import mire_release714 as release, mire_card714 as core, gear_062, gear663, wear222

URL = make_url("postgresql+asyncpg://p4writer@127.0.0.1:55464/shron_mire063_p4_recovery")


@pytest.fixture
def production(monkeypatch):
    # If this policy is checked before the native branch is combined, use a
    # version stand-in for the policy unit only; process acceptance always
    # exercises the actual final P4 contract from its immutable runtime.
    if not hasattr(core,"VERSION4"):
        monkeypatch.setattr(core,"VERSION4","714-mire-bog-wraith-local-p4-v1:unit-only",raising=False)
    for k,v in {
        "app_env":"production","secret_key":"synthetic-release-policy-secret-not-production",
        "bot_token":"123456:POLICY_TEST_ONLY","enable_mire063_live":True,"mire063_mode":"on",
        "enable_card714_mire_v4_live":True,"enable_card702_retained":True,
        "enable_card663_release":True,"enable_gear160":True,"enable_combat_062_inventory":True,
        "enable_wear222":True,"five_sparks153_enabled":True,"enable_fate201":True,
        "enable_decision_memory196":True,"enable_wisdom266":True,
    }.items():monkeypatch.setattr(settings,k,v)
    return monkeypatch


@pytest.fixture
async def actor(production):
    await game_data_manager.reload(trigger="test_mire_release714")
    c=SimpleNamespace(id=uuid4(),hut_id=uuid4(),narrative={},hp=90,stamina=60)
    c._relic252_items=[]
    cfg=game_data_manager.current;rec=cfg.recipes_riddles.recipes["knotted_cudgel"]
    w=Item(id=uuid4(),owner_char_id=c.id,hut_id=c.hut_id,category=ItemCategory.WEAPON,
           template_code="knotted_cudgel",equipped_slot="MAIN_HAND",quantity=1,
           quality_score=cfg.balance.crafting.rarity_tiers["COMMON"].min_q,
           rarity=ItemRarity.COMMON,durability=rec.base_durability,max_durability=rec.base_durability,
           genetics={"stats":dict(rec.base_stats)})
    wrap=Item(id=uuid4(),owner_char_id=c.id,hut_id=c.hut_id,category=ItemCategory.CONSUMABLE,
              template_code="field_wrap",quantity=1,rarity=ItemRarity.COMMON,genetics={})
    s={"status":"combat","atHut":False,"episode":"backwater","activeEnemy":"bog_wraith","defeated":[],
       "attempt":1,"revision":6,"gearRows":{"weapon":str(w.id)},
       "battle":{"status":"active","round":1,"revision":1,"enemyProfile":"bog_wraith","rules":62,
                 "loadout":{"gearRevision":gear_062.VERSION},wear222.KEY:w.durability,"selectedSupplies":{}}}
    return c,w,wrap,s


@pytest.mark.asyncio
async def test_fresh_exact_release_cohort(actor,production):
    c,w,wrap,s=actor
    assert release.fresh_live(URL,c,s,[w,wrap])
    s["battle"]["selectedSupplies"]={str(wrap.id):1}
    assert release.fresh_live(URL,c,s,[w,wrap])
    for field,value in (("status","prepare"),("atHut",True),("episode","sluice"),("activeEnemy","mavka"),("defeated",["bog_wraith"]),(release.KEY,{})):
        assert not release.fresh_live(URL,c,{**s,field:value},[w,wrap])
    for field,value in (("round",2),("revision",2),("enemyProfile","story_gatekeeper"),("rules",61)):
        assert not release.fresh_live(URL,c,{**s,"battle":{**s["battle"],field:value}},[w,wrap])
    wrap.quantity=2
    assert not release.fresh_live(URL,c,s,[w,wrap])
    wrap.quantity=1
    s["battle"]["selectedSupplies"]={str(uuid4()):1}
    assert not release.fresh_live(URL,c,s,[w,wrap])
    s["battle"]["selectedSupplies"]={}
    assert not release.fresh_live(URL,c,s,[wrap]) # no weapon
    w.durability=0
    assert not release.fresh_live(URL,c,s,[w,wrap])
    w.durability=w.max_durability
    w.rarity=ItemRarity.FINE
    assert not release.fresh_live(URL,c,s,[w,wrap])
    w.rarity=ItemRarity.COMMON
    w.genetics={**w.genetics,"active_skill":{"code":"ash_edge"}}
    assert not release.fresh_live(URL,c,s,[w,wrap])


def test_readiness_and_provenance_drain(production):
    assert type(settings).model_fields["enable_card714_mire_v4_live"].default is False
    assert release.ready(URL)["mire_card714_p4_live"]
    version=core.VERSION4
    pin={"version":version,"enemy":"bog_wraith","weaponUUID":"w","attempt":1,"revision":6,
         "battle":{"six439":{gear663.KEY:{"rows":{"weapon":{"template":"knotted_cudgel","rarity":"COMMON","plain":True,"uuid":"w"}},"supplyQuotes":{}}}}}
    s={"status":"combat","atHut":False,"episode":"backwater","activeEnemy":"bog_wraith","defeated":[],
       "attempt":1,"revision":6,"battle":{"status":"active","enemyProfile":"bog_wraith","rules":62},release.KEY:pin}
    assert not release.can_resume(URL,s) # V4 laboratory, not authorized
    assert release.tag_live(pin)
    assert release.can_resume(URL,s)
    pin["battle"]["six439"][gear663.KEY]["rows"]["weapon"]["plain"]=False
    assert release.can_resume(URL,s)
    for old in (core.VERSION,core.VERSION2,core.VERSION3,core.VERSION4A,"unknown"):
        p={**pin,"version":old,release.MARKER:{"scope":"live","cohort":release.COHORT,"version":old}}
        assert not release.can_resume(URL,{**s,release.KEY:p})
    assert not release.can_resume(URL,{**s,"revision":s["revision"]+1})
    forged=deepcopy(pin)
    forged[release.MARKER]["cohort"]="other"
    assert not release.can_resume(URL,{**s,release.KEY:forged})
    production.setattr(settings,"enable_wisdom266",False)
    with pytest.raises(HTTPException) as err:release.ready(URL)
    assert err.value.status_code==503
    production.setattr(settings,"enable_wisdom266",True)
    production.setattr(settings,"enable_wear222",False)
    with pytest.raises(HTTPException) as err:release.ready(URL)
    assert err.value.status_code==503
    production.setattr(settings,"enable_card714_mire_v4_live",False)
    assert not release.ready(URL)["mire_card714_p4_live"]
    # Existing pin doesn't depend on any fresh-admission feature flag.
    production.setattr(settings,"enable_mire063_live",False)
    production.setattr(settings,"mire063_mode","off")
    assert release.can_resume(URL,s)
    before=deepcopy(s)
    production.setattr(settings,"app_env","development")
    assert not release.can_resume(URL,s) # live provenance is never acted on as lab
    lab=deepcopy(pin);lab.pop(release.MARKER)
    assert release.can_resume(URL,{**s,release.KEY:lab})
    assert s==before
