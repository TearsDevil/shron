"""Directed Keeper checks; no Production connections."""
from copy import deepcopy
from types import SimpleNamespace as NS
import uuid, asyncio
import pytest
from app.core.config import settings
from app.core.game_data import game_data_manager
from app.domains.combat import ridge_067 as native, gear_062
from app.domains.world import keeper209 as k, fate200, hunt087
from app.models.game import ItemCategory

@pytest.fixture(scope="module",autouse=True)
def data():
    original=settings.five_sparks153_enabled
    settings.five_sparks153_enabled=True
    asyncio.run(game_data_manager.reload("keeper209"))
    yield
    settings.five_sparks153_enabled=original

def hero():
    return NS(id=uuid.UUID(int=42),hut_id=uuid.uuid4(),hp=100,max_hp=100,
              stamina=100,max_stamina=100,narrative={},skills={},traits={})

def row(char,code="knotted_cudgel",category=ItemCategory.WEAPON,slot="MAIN_HAND"):
    return NS(id=uuid.uuid4(),owner_char_id=char.id,hut_id=char.hut_id,
        template_code=code,category=category,quantity=1,equipped_slot=slot,
        durability=100,max_durability=100,quality_score=75,genetics={"stats":{"dmg_min":14,"dmg_max":20}},rarity="COMMON")

def test_native_three_phases():
    c=hero();w=row(c);run={}
    b=k.begin(c,run,[w],revision=7)
    phases={1};actions=[];wear=b["weaponCondition"]
    for _ in range(48):
        i=native._intent(b)
        if b["opening"] or i=="rest":a="heavy"
        else:a=native._INTENTS[i][-1] or "guard"
        if not native._enabled(b,a):a="guard"
        b=native.advance(b,a)
        actions.append(a);phases.add(b["phase"])
        if b["status"]!="active":break
    assert b["status"]=="victory",(b,actions)
    assert phases=={1,2,3} and b["revision"]>3 and b["weaponCondition"]<wear
    assert native.KEEPER not in hunt087.REGIONS

def test_unarmed_confiscated_and_retreat(monkeypatch):
    c=hero();w=row(c);run={"custody":{str(w.id):{"state":"held"}}}
    b=k.begin(c,run,[w],revision=2)
    assert not b["gearCondition"]["weapon"] and not b.get("weaponItemId")
    run[k.KEY]=b
    async def retreat():
        n=await k.advance(None,c,run,[w],b,"retreat",revision=3)
        assert n["status"]=="retreated" and w.durability==100
        assert n["revision"]==1 and n["enemyHp"]==126
        run[k.KEY]=n
        with pytest.raises(ValueError):await k.advance(None,c,run,[w],n,"attack",revision=4)
    asyncio.run(retreat())

def test_held_after_start_no_phantom_wear():
    c=hero();w=row(c);run={}
    b=k.begin(c,run,[w],revision=2);run[k.KEY]=b
    run["custody"]={str(w.id):{"state":"held"}}
    n=asyncio.run(k.advance(None,c,run,[w],b,"attack",revision=3))
    assert n["weaponCondition"]==0 and w.durability==100
    assert n["revision"]==1

def test_blind_heavy_is_real_failed_strike():
    b=native.start(native.KEEPER,hp=100,stamina=100,seed=0)
    n=native.advance(b,"heavy",incantation_effect="force")
    assert n["enemyHp"]==b["enemyHp"] and n["hp"]<b["hp"] and n["stamina"]<b["stamina"]

@pytest.mark.parametrize("sparks",[1,5])
def test_actual_native_boss_death_and_last_spark(monkeypatch,sparks):
    from app.domains.world import chronicle158, legacy155, sparks153
    c=hero();c.hp=2;c.biography_log=[]
    c.narrative={sparks153.KEY:{"sparks":sparks}}
    w=row(c);run={"id":"keeper-test"}
    async def no_write(*args,**kwargs):pass
    monkeypatch.setattr(chronicle158,"record",no_write)
    monkeypatch.setattr(legacy155,"publish_death",no_write)
    monkeypatch.setattr(settings,"fate201_secret","isolated-keeper-native-test-209-000")
    b=k.begin(c,run,[w],revision=6);b["seed"]=0;run[k.KEY]=b
    n=asyncio.run(k.advance(None,c,run,[w],b,"attack",revision=7))
    assert n["status"]=="defeat" and n["deathReceipt"]["lost_spark"]
    assert c.narrative[sparks153.KEY]["sparks"]==sparks-1
    assert c.hp==1 and run["metrics"]["sparks_spent"]==1 and w.durability<100
    run[k.KEY]=n
    with pytest.raises(ValueError):asyncio.run(k.advance(None,c,run,[w],n,"attack",revision=8))
