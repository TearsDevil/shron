"""Private relic tests: exact claim, cost, native round and off-by-default."""
from copy import deepcopy
from types import SimpleNamespace
import uuid
import pytest

from app.core.config import settings
from app.models.game import ItemCategory
from app.domains.world import fate200, fate201, scribe_relic213 as r
from app.domains.crafting import economy167
from app.domains.combat import ridge_067 as fight, fate201_magic as magic

class DB:
    def __init__(self):self.added=[];self.deleted=[]
    def add(self,item):self.added.append(item)
    async def delete(self,item):self.deleted.append(item)

def character():
    return SimpleNamespace(id=uuid.uuid4(),hut_id=uuid.uuid4(),narrative={},hp=100,
        stamina=100,max_hp=100,max_stamina=100,skills={},traits={},appearance={})

def win():
    return {"story":r.STORY,"stage":None,"ending":r.ENDING,"flags":["scribe_victory213"],
        "scribeWin213":{"battle":r.FOE,"startRevision":20,"wonRevision":30},
        "scribe213Result":{"foe":r.FOE,"status":"victory","enemyHp":0,"startRevision":20,"revision":10}}

def new_battle():
    state=fight.start(r.FOE,hp=100,stamina=100,seed=0,weapon_condition=0)
    magic.pin_battle(state,True)
    return state

def supply(char,code,n):
    return SimpleNamespace(id=uuid.uuid4(),template_code=code,quantity=n,owner_char_id=char.id,
        hut_id=char.hut_id,category=ItemCategory.RESOURCE,equipped_slot=None,genetics={},
        durability=50,max_durability=50)

@pytest.fixture
def experiment(monkeypatch):
    for k in ("enable_fate201","enable_fate212","enable_fate213","enable_fate213_relic","five_sparks153_enabled"):
        monkeypatch.setattr(settings,k,True)
    monkeypatch.setattr(settings,"app_env","test")
    monkeypatch.setattr(settings,"fate201_secret","local-213-relic-secret-private-long")

@pytest.mark.asyncio
async def test_exact_victory_one_time_claim_and_lost_recipient():
    c=character();db=DB();rows=[]
    for broken in ({"story":"other"},{"ending":"END_MAP_TRUTH"},{"flags":[]},
                   {"scribe213Result":{"foe":r.FOE,"status":"retreated","enemyHp":0,"startRevision":20,"revision":1}},
                   {"scribeWin213":{"battle":r.FOE,"startRevision":20,"wonRevision":20}}):
        test={**win(),**broken}
        assert await r.settle(db,c,test,rows) is None
        assert not db.added and not c.narrative
    item=await r.settle(db,c,win(),rows)
    assert r.authentic(item) and item.id==r.bound_id(c) and item.category==ItemCategory.QUEST
    assert item is db.added[0] is rows[0]
    assert fate200.protected(item) and economy167.salvage_policy(item)=="protected"
    # Quest relic is neither equipment nor ordinary resource/ingredient.
    assert fate200.worn_items(c,{"custody":{}},rows)==[]
    assert fate200.spendable_resources(c,{"custody":{}},rows).get(r.CODE,0)==0
    assert not c.skills
    c2=character();item.owner_char_id=c2.id;item.hut_id=c2.hut_id
    assert r.carried(c2,{"custody":{}},rows) is None
    assert await r.settle(db,c,win(),[]) is None
    assert len(db.added)==1
    # Missing/malformed recovery claims never silently reissue.
    c3=character();c3.narrative[r.CLAIM]=None
    assert await r.settle(db,c3,win(),[]) is None
    c4=character();exact=r.new_item(c4)
    assert await r.settle(db,c4,win(),[exact]) is None

@pytest.mark.asyncio
async def test_flag_disabled_even_in_production_and_no_mutation(experiment,monkeypatch):
    c=character();db=DB();items=[]
    item=await r.settle(db,c,win(),items)
    items += [supply(c,k,n) for k,n in r.PRICE.items()]
    run={"story":r.STORY,"stage":"M213_BATTLE","custody":{}}
    b=new_battle()
    for flag in ("enable_fate213_relic","enable_fate213","enable_fate212","enable_fate201","five_sparks153_enabled"):
        with monkeypatch.context() as m:
            m.setattr(settings,flag,False)
            assert not r.enabled() and r.choice_row(c,run,items,b) is None
            before=deepcopy(c.narrative)
            with pytest.raises(ValueError):await r.prepare(db,c,{},run,items,b)
            assert c.hp==c.stamina==100 and item.durability==100 and c.narrative==before
    monkeypatch.setattr(settings,"app_env","production")
    assert not r.enabled()
    assert r.choice_row(c,run,items,b) is None
    with pytest.raises(ValueError):await r.prepare(db,c,{},run,items,b)
    assert not db.deleted and [i.quantity for i in items]==[1,2,1]

@pytest.mark.asyncio
async def test_native_single_turn_exact_price_and_disarm(experiment):
    c=character();db=DB();items=[]
    item=await r.settle(db,c,win(),items)
    items += [supply(c,k,n+2) for k,n in r.PRICE.items()]
    run={"story":r.STORY,"stage":"M213_BATTLE","custody":{}}
    b=new_battle()
    assert fight._INTENTS[fight._intent(b)][2]>0
    assert r.choice_row(c,run,items,b)["id"]==r.ACTION
    before=deepcopy(b);raw=deepcopy(c.narrative)
    pre,receipt=await r.prepare(db,c,raw,run,items,b)
    assert before==b and pre["revision"]==b["revision"] and pre[r.USED]
    assert c.hp==90 and c.stamina==84 and item.durability==75 and receipt["remaining"]==75
    assert [i.quantity for i in items]==[1,2,2]
    assert r.CURSE in fate201.condition_state(c)["curses"]
    assert raw[fate201.CONDITIONS]==c.narrative[fate201.CONDITIONS]
    visual={}
    result=await magic.advance_locked(db,c,raw,items,pre,"guard",bell_visual=visual,
        allow_passive=False,intent_override="rest")
    assert result["revision"]==b["revision"]+1 and result["phaseTurn"]==b["phaseTurn"]+1
    assert result["enemyHp"]==b["enemyHp"] and result["hp"]==90
    assert result[r.USED] and visual["damage"]==0 and visual["cancelledIntent"] is True
    assert r.CURSE in fate201.condition_state(c)["curses"]
    assert "incantationReceipt201" not in result
    assert r.choice_row(c,run,items,result) is None
    assert "sparks153" not in c.narrative  # not a death-receipt or insurance
    # A hostile request cannot use the paid adapter on another foe or a rest.
    other=fight.start(fight.BOSS,hp=100,stamina=100)
    with pytest.raises(ValueError):fight.advance(other,"guard",intent_override="rest")
    with pytest.raises(ValueError):fight.advance(b,"heavy",intent_override="rest")

@pytest.mark.asyncio
async def test_unavailable_conditions_and_no_partial_payment(experiment):
    c=character();db=DB();items=[]
    item=await r.settle(db,c,win(),items)
    items += [supply(c,"ash_dust",1),supply(c,"iron_strip",1)]
    run={"story":r.STORY,"stage":"M213_BATTLE","custody":{}}
    b=new_battle()
    assert r.choice_row(c,run,items,b) is None
    with pytest.raises(ValueError):await r.prepare(db,c,{},run,items,b)
    assert [i.quantity for i in items]==[1,1,1] and item.durability==100 and c.hp==100
    items[1].quantity=2
    for constraint in ("blocked","insufficientHp","insufficientStamina","used","wrongBinding","wornOut","rest"):
        test=deepcopy(b);local=deepcopy(run);c.hp=c.stamina=100;item.durability=100
        if constraint=="blocked":local["custody"][str(item.id)]={"state":"lost"}
        if constraint=="insufficientHp":c.hp=10
        if constraint=="insufficientStamina":c.stamina=15
        if constraint=="used":test[r.USED]=True
        if constraint=="wrongBinding":item.genetics={**item.genetics,r.BINDING:"wrong"}
        if constraint=="wornOut":item.durability=0
        if constraint=="rest":
            test=deepcopy(b)
            while fight._intent(test)!="rest":test["phaseTurn"]+=1
        before=([i.quantity for i in items],item.durability,c.hp,c.stamina,deepcopy(c.narrative))
        assert not r.choice_row(c,local,items,test)
        with pytest.raises(ValueError):await r.prepare(db,c,{},local,items,test)
        assert before==([i.quantity for i in items],item.durability,c.hp,c.stamina,c.narrative)
        item.genetics={**item.genetics,r.BINDING:str(item.id)}

@pytest.mark.asyncio
async def test_real_scribe_adapter_paid_action_and_deletion(experiment):
    from app.domains.world import scribe213 as s
    c=character();db=DB();items=[]
    item=await r.settle(db,c,win(),items)
    materials=[supply(c,k,n) for k,n in r.PRICE.items()]
    items.extend(materials)
    run={"id":str(uuid.uuid4()),"story":r.STORY,"stage":s.STAGE,"custody":{},"flags":[]}
    # Start a legitimate new native encounter with a chosen isolated initial
    # fixture seed that has an actual incoming strike, not a fake battle DTO.
    for rev in range(100,112):
        b=s.begin(c,run,items,revision=rev)
        if fight._INTENTS[fight._intent(b)][2]>0:break
    else:raise AssertionError("all initial native tells are rest")
    run[s.KEY]=b
    assert r.choice_row(c,run,items,b)["enabled"] is True
    result=await s.advance(db,c,run,items,b,r.ACTION,revision=rev+1)
    assert result["revision"]==1 and result["enemyHp"]==b["enemyHp"]
    assert result[r.RECEIPT]["remaining"]==75 and result[r.USED]
    assert result["scribeVisual"]["damage"]==0 and result["scribeVisual"]["cancelledIntent"]
    assert c.hp==90 and c.stamina==result["stamina"] and item.durability==75
    assert all(i.quantity==0 for i in materials) and len(db.deleted)==2
    assert fate201.condition_state(c)["curses"][r.CURSE] and r.CURSE in run["curses"]
    assert r.choice_row(c,run,items,result) is None

@pytest.mark.asyncio
async def test_four_finite_charges_no_refill_after_cure_or_new_encounter(experiment):
    c=character();db=DB();items=[]
    item=await r.settle(db,c,win(),items)
    materials=[supply(c,k,n*5) for k,n in r.PRICE.items()]
    items.extend(materials)
    run={"story":r.STORY,"stage":"M213_BATTLE","custody":{}}
    b=new_battle()
    for remaining in (75,50,25,0):
        c.hp=c.stamina=100  # isolated next encounter fixture, not runtime regeneration
        state=fate201.condition_state(c)
        state["step"]+=8  # time/canonical condition expiration between encounters
        fate201.save_condition_state(c,state)
        raw=deepcopy(c.narrative)
        pre,receipt=await r.prepare(db,c,raw,run,items,b)
        assert pre[r.USED] and item.durability==receipt["remaining"]==remaining
    c.hp=c.stamina=100
    state=fate201.condition_state(c);state["step"]+=8
    fate201.save_condition_state(c,state)
    assert [i.quantity for i in materials]==[2,1] and item.durability==0
    assert r.choice_row(c,run,items,b) is None
    with pytest.raises(ValueError):await r.prepare(db,c,{},run,items,b)
    # Quest category never has a normal equipment-repair quote, even broken.
    assert economy167.repair_quote(item,None)=={}
    assert await r.settle(db,c,win(),items) is None and len(db.added)==1
