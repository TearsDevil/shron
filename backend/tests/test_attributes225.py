"""225D single-factor comparisons: same identity, input, item and turn seed.
No production access. Native HTTP route uses the existing isolated DB fixture.
"""
import json
import random
import uuid
from copy import deepcopy
import pytest
from app.core.config import settings
from app.domains.combat import fate202_mire_magic as mire, sandbox_061 as combat, gear_062
from app.domains.world import fate201 as f, fate199 as old, fate200 as rules, survival, attributes203, adventure164
from app.models.game import ItemCategory, Character
from .test_attributes203 import hero, item, make_run
from .test_fate203_xp import activate
from .test_hunt087 import local, actor, go, get, hunt_response
from .test_ridge067_integration import isolated
from .test_package5_integration import test_client

FIXED=uuid.UUID(int=225)

def paired_hero(stat=None,n=18):
    h=hero()
    h.id=FIXED;h.hut_id=uuid.UUID(int=226);h.user_id=uuid.UUID(int=227)
    p=f.profile(h);p.update(xp=old.THRESHOLDS[12])
    p["allocated"]={key:(n if key==stat else 0) for key in old.STATS}
    f.set_profile(h,p)
    return h

@pytest.fixture(autouse=True)
def candidate(monkeypatch):
    activate(monkeypatch)

def make_combat(h,foe="bog_wraith",armed=True,pin=True):
    weapon=item(h,"knotted_cudgel",ItemCategory.WEAPON,"MAIN_HAND",{"dmg_max":15})
    weapon.quality_score=60;weapon.id=uuid.UUID(int=500)
    load=gear_062.build_loadout([weapon] if armed else [],gear160=True)
    b=combat.advance(combat.initial(),"start",load,foe)
    b["stamina"]=25
    if pin:mire.pin(b,str(weapon.id) if armed else None)
    return b, [weapon] if armed else []

@pytest.mark.asyncio
@pytest.mark.parametrize("stat,foe,intent,action,delta",[
    ("strength","bog_wraith","strike","attack",{"enemyHp":-3}),
    ("dexterity","bog_wraith","heavy","dodge",{"stamina":2}),
    ("endurance","bog_wraith","strike","guard",{"stamina":2}),
    ("will","mavka","heavy","guard",{"stamina":3}),
])
async def test_live_contextual_combat_pair(stat,foe,intent,action,delta,monkeypatch):
    results=[]
    for h in (paired_hero(),paired_hero(stat)):
        b,items=make_combat(h,foe);b["intent"]=intent
        options=mire.choices(h,items,b)
        assert not any(combat.ATTR_TURN in json.dumps(r) for r in options)
        out=await mire.advance(None,h,h.narrative,items,b,action)
        assert combat.ATTR_TURN not in out
        results.append(out)
    x,y=results
    assert {k:y[k]-x[k] for k in ("enemyHp","hp","stamina") if y[k]!=x[k]}==delta
    assert [tuple(e.get(k) for k in ("type","source","slot","after")) for e in x["turnEvents"] if e["type"]=="wear"]==[tuple(e.get(k) for k in ("type","source","slot","after")) for e in y["turnEvents"] if e["type"]=="wear"]
    assert x["condition"]==y["condition"]
    # Reuse the same high-stat hero against the old in-flight save and switch-off.
    h=paired_hero(stat)
    b,items=make_combat(h,foe,pin=False);b["intent"]=intent
    out=await mire.advance(None,h,h.narrative,items,b,action)
    assert all(out[k]==x[k] for k in ("enemyHp","hp","stamina"))
    b,items=make_combat(h,foe);b["intent"]=intent
    monkeypatch.setattr(settings,"enable_fate201",False)
    out=await mire.advance(None,h,h.narrative,items,b,action)
    assert all(out[k]==x[k] for k in ("enemyHp","hp","stamina"))

@pytest.mark.asyncio
async def test_no_bare_or_disabled_weapon_force_and_no_campaign_pin():
    b,items=make_combat(paired_hero("strength"),armed=False)
    b["intent"]="strike"
    h=paired_hero("strength")
    a=await mire.advance(None,h,h.narrative,[],b,"attack")
    h=paired_hero();x=await mire.advance(None,h,h.narrative,[],b,"attack")
    assert a["enemyHp"]==x["enemyHp"]
    h=paired_hero("strength");b,items=make_combat(h,combat.gatekeeper_063.ID)
    assert combat.ATTR_VERSION not in b
    b,items=make_combat(h);b["intent"]="strike"
    r=make_run("P01",h);rules.inflict(r,"dead_grip");f.save_condition_state(h,r)
    disabled=await mire.advance(None,h,h.narrative,items,b,"attack")
    assert disabled["condition"]["weapon"]==b["condition"]["weapon"]
    assert not any(e["type"]=="wear" and e.get("slot")=="weapon" for e in disabled["turnEvents"])
    plain=paired_hero();r=make_run("P01",plain);rules.inflict(r,"dead_grip");f.save_condition_state(plain,r)
    absent=await mire.advance(None,plain,plain.narrative,items,b,"attack")
    assert disabled["enemyHp"]==absent["enemyHp"]

@pytest.mark.parametrize("stat,event,choice",[
    ("strength","OE_03","c2"),("dexterity","RM_03","c1"),("endurance","RM_06","c2"),
    ("intellect","OE_13","c2"),("will","RM_02","c1"),("charisma","AS_04","c1"),
])
def test_same_seed_exploration(stat,event,choice):
    event="PROP_042_EVT_"+event
    c=next(x for x in survival.catalog[event]["choices"] if x["id"]==choice)
    edge={"event":event,"phase":"day"}
    counts=[]
    opts=c["possible_outcomes"]
    for h in (paired_hero(),paired_hero(stat)):
        w=survival.odds(h,edge,c,[],set())
        rng=random.Random(225)
        n=sum(rng.choices(range(len(opts)),weights=w)[0]==0 for _ in range(5000))
        counts.append(n)
    assert counts[1]>counts[0]
    print(f"{stat} {event}:{choice}: {counts}")

def test_actual_oath_matches_profile_and_tale_context():
    h=paired_hero("charisma")
    run=make_run("P01",h);rules.inflict(run,"oath_bind");f.save_condition_state(h,run)
    p=f.public_profile(h,0)
    char=next(s for s in p["stats"] if s["id"]=="charisma")
    actual=f.context(h,run,[])
    assert char["effective"]==actual.values["stat.charisma"]==old.BASE+18-1
    assert actual.values["state.trust"]==-1
    # Neither precise hidden luck nor author predicates/thresholds are public.
    assert "luck" not in p and "luck" not in {s["id"] for s in p["stats"]}
    scene=f.present(h,run,[])
    assert all(set(c)=={"id","label"} for c in scene["choices"])
    assert actual.luck==old.sealed_luck(f.secret(),h.id)
    assert actual.luck==f.context(h,run,[]).luck

@pytest.mark.asyncio
async def test_real_hunt_xp_allocate_effect_and_replay(local,monkeypatch):
    """Native signed route. Initial prior chapter/gear are explicit fixture
    prerequisites; XP is actually earned by actions, not seeded."""
    client,sessions=local
    monkeypatch.setattr(settings,"enable_gear160",True)
    cid,headers=await actor(client,sessions)
    async def profile():
        r=await client.get("/v201/character",headers=headers)
        assert r.status_code==200,r.text
        return r.json()
    before=await profile();assert before["xp"]==0 and before["level"]==1
    v=await go(client,headers,await get(client,headers),"start",enemyId="bog_wraith")
    v=await go(client,headers,v,"ambush")
    for _ in range(25):
        if v["status"]!="active":break
        v=await go(client,headers,v,hunt_response(v,"bog_wraith"))
    assert v["status"]=="victory"
    await go(client,headers,v,"dismiss")
    after=await profile()
    assert after["xp"]==41 and after["level"]==2
    assert after["unspent"]-before["unspent"]==2
    delta={"dexterity":2}
    body={"revision":after["revision"],"delta":delta}
    p=await client.post("/v201/character/preview",headers=headers,json=body)
    assert p.status_code==200,p.text
    assert (await profile())==after
    b={**body,"operation":str(uuid.uuid4()),"quote":p.json()["quote"]}
    bad=await client.post("/v201/character/allocate",headers=headers,json={**b,"delta":{"strength":2}})
    assert bad.status_code>=400
    r=await client.post("/v201/character/allocate",headers=headers,json=b)
    assert r.status_code==200,r.text
    again=await client.post("/v201/character/allocate",headers=headers,json=b)
    assert again.status_code==200 and again.json()==r.json()
    final=await profile()
    assert final["unspent"]==after["unspent"]-2 and final["xp"]==41
    assert next(s for s in final["stats"] if s["id"]=="dexterity")["value"]==old.BASE+2
    async with sessions() as db:
        h=await db.get(Character,cid)
        assert attributes203.excess(h,"dexterity")==2
        event="PROP_042_EVT_RM_03";choice=next(x for x in survival.catalog[event]["choices"] if x["id"]=="c1")
        w=survival.odds(h,{"event":event,"phase":"day"},choice,[],set())
        save=deepcopy(h.skills)
        # Compare actual stored row in memory only, with identical identity;
        # never persist the control's hypothetical unallocated values.
        p=f.profile(h);p["allocated"]["dexterity"]=0;f.set_profile(h,p)
        base=survival.odds(h,{"event":event,"phase":"day"},choice,[],set())
        assert w[0]>base[0] and w[1:]==base[1:]
        h.skills=save
    print(f"Native hunt XP {before['xp']}→{after['xp']}, level {before['level']}→{after['level']}, free points {before['unspent']}→{after['unspent']}→{final['unspent']}; native dexterity weight {base[0]}→{w[0]}")

@pytest.mark.parametrize("stat,stage,choice,flags,trust,armed,expected",[
    ("strength","P02","CP02_D",[],0,True,"OP02_D_STRENGTH203"),
    ("dexterity","P04","CP04_B",[],0,False,"OP04_B_BODY203"),
    ("endurance","N07","CN07_G_203",["prison_gate","gordey_safe"],0,False,"ON07_G_KEEP203"),
    ("intellect","N03","CN03_G_203",["prisoner_map"],0,False,"ON03_G_PLAN203"),
    ("will","N03","CN03_F",[],0,False,"ON03_F_WILL203"),
    ("charisma","P02","CP02_B",[],0,False,"OP02_B_ASK"),
])
def test_same_identity_and_roll_story_pair(stat,stage,choice,flags,trust,armed,expected):
    a=paired_hero();b=paired_hero(stat)
    r=make_run(stage,a,flags,trust)
    r["id"]="225-same-native-decision"
    w=item(a,"knotted_cudgel",ItemCategory.WEAPON,"MAIN_HAND") if armed else None
    items=[w] if w else []
    s=rules.scene(f.catalogue(),stage)
    c=next(x for x in s["choices"] if x["id"]==choice)
    action=adventure164.action_id(f.catalogue(),s,c)
    assert f.context(a,r,items).luck==f.context(b,r,items).luck
    previous=f.resolve(a,deepcopy(r),items,action,5)[2]["id"]
    improved=f.resolve(b,deepcopy(r),items,action,5)[2]["id"]
    assert improved==expected and previous!=improved
    assert improved==f.resolve(b,deepcopy(r),items,action,5)[2]["id"]
    assert all(set(row)=={"id","label"} for row in f.present(b,r,items)["choices"])
    print(f"Story {stat} {stage}:{choice}: {previous}→{improved}")

def test_hidden_luck_private_tied_tier_sensitivity():
    """Only analytic counterfactual luck values; production luck is fixed to ID."""
    h=paired_hero("intellect");r=make_run("S02",h)
    c=next(x for x in rules.scene(f.catalogue(),"S02")["choices"] if x["id"]=="C02_B")
    actual=f.context(h,r,[])
    counts=[]
    # Same private deterministic HMAC outcomes, synthetic fixed luck
    # extremes. This does not change char.id, secret or create a reroll route.
    for luck in (-2,2):
        counterfactual=rules.Facts(actual.values,luck)
        count=sum(rules.resolve(c,counterfactual,f.secret(),h.id,"225-seed-"+str(i),1)["id"]=="O02_B_LOGIC" for i in range(5000))
        counts.append(count)
    assert counts[1]>counts[0]
    assert actual.luck==old.sealed_luck(f.secret(),h.id)
    # Factual poison overrides both extreme luck values.
    r["poison"]=True
    sick=f.context(h,r,[])
    for luck in (-2,2):
        assert rules.resolve(c,rules.Facts(sick.values,luck),f.secret(),h.id,r["id"],1)["id"]=="O02_B_SICK"
    print(f"Sealed luck analytic pair, fixed facts S02:C02_B: {counts}")

def test_rest_and_quality_paired_native_nonrandom():
    from app.domains.crafting import equipment160 as e
    from types import SimpleNamespace
    h=paired_hero();x=paired_hero("endurance")
    now=1800000000
    for hero_ in (h,x):
        hero_.stamina=0
        survival.rest(hero_,{"rest":now-120},now)
    assert (h.stamina,x.stamina)==(12,15)
    rec=SimpleNamespace(craft=SimpleNamespace(profession="smith"))
    a=e._quality(paired_hero(),rec);b=e._quality(paired_hero("intellect"),rec)
    assert b[2:]==tuple(v+3 for v in a[2:])
    print(f"Rest (120s cold) {h.stamina}→{x.stamina}; crafting native quality {a}→{b}")

# Scope real synthetic auth allocation per case to avoid shared-hut state leakage.
from tests.test_package5_integration import fresh_hut_per_test
pytestmark = pytest.mark.usefixtures("fresh_hut_per_test")
