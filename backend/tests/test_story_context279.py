"""Native signed commands, synthetic admission fixtures and matched context.
No live profiles and no forced outcomes. Weather fixed as a fixture condition,
not RNG. The ordinary handlers own all effects, receipts and saved decisions.
"""
import asyncio
from copy import deepcopy
from types import SimpleNamespace
import pytest
from sqlalchemy import select
from app.core.config import settings
from app.models.game import Character, Item, ItemCategory
from app.domains.world import adventure164 as a, story_context279 as c, survival, weather130, pack261, felix212
from app.domains.crafting import cudgel266
from .test_adventure164 import make, saved, stage_for, action_for
from .test_mire060 import game_view, command, ok
from .test_package5_integration import fresh_hut_per_test, test_client


@pytest.fixture(autouse=True)
def flags(monkeypatch):
    monkeypatch.setattr(settings,"app_env","development")
    for f in ("enable_adventure164","enable_tales275","enable_hearth276","enable_context279","enable_wisdom266","enable_pack261","enable_cudgel266","enable_decision_memory196"):
        monkeypatch.setattr(settings,f,True)
    if (settings.game_data_dir/"release096_profile.json").is_file():
        monkeypatch.setattr(settings,"enable_hearth276",False)
    monkeypatch.setattr(weather130,"conditions",lambda:weather130.Conditions("night","rain",900,1))


def get(sid):
    if sid==c.POST and (settings.game_data_dir/"release096_profile.json").is_file():
        pytest.skip("SHR-276 deferred to 0.9.7; full private tests still required")
    return a.catalogue({})[sid]


async def admit(client,dbs,story,*,rope=False,bleed=False,old=False):
    hero,h,_=await make(client,dbs,story,open_scene=old)
    async with dbs() as db:
        ch=await db.get(Character,hero)
        raw=deepcopy(ch.narrative);edge=raw["edge"]
        if rope:
            item=Item(owner_char_id=ch.id,hut_id=ch.hut_id,template_code="rope261",category=ItemCategory.CONSUMABLE,quantity=1,durability=1,max_durability=1)
            db.add(item);await db.flush()
            edge[pack261.KEY]={"ids":[str(item.id)],"capacity":6,"maxLoad":12}
        if bleed:edge["bleed"]=True
        if not old:a.start_scene(ch,raw,edge,story)
        a.refresh(await survival.inventory(db,ch),edge)
        ch.narrative=raw;await db.commit()
    return hero,h,await game_view(client,h)


async def step(client,h,state,sid,choice,story,*,prep=False,concurrent=False):
    action=action_for(story,sid,next(x for x in stage_for(story,sid)["choices"] if x["id"]==choice))+(c.PREP if prep else "")
    assert action in [x["id"] for x in state["edge"]["event"]["choices"]]
    if concurrent:
        results=await asyncio.gather(*(command(client,h,state["revision"],action) for _ in range(2)))
        assert all(x.status_code==200 for x in results),[x.text for x in results]
        x,y=[q.json() for q in results]
        assert x["revision"]==y["revision"]==state["revision"]+1
        assert x["edge"]["decisionResult163"]==y["edge"]["decisionResult163"]
        return x
    return await ok(client,h,state,action)


@pytest.mark.asyncio
@pytest.mark.usefixtures("fresh_hut_per_test")
async def test_native_rope_paid_once_and_drain(test_client,monkeypatch):
    client,dbs=test_client
    s=get(c.POST)
    hero,h,v=await admit(client,dbs,s,rope=True)
    v=await step(client,h,v,"S1","C1_2",s)
    assert any(x["id"].endswith(c.PREP) for x in v["edge"]["event"]["choices"])
    assert c.KEY not in v["edge"] and "claims" not in str(v["edge"]["event"])
    monkeypatch.setattr(settings,"enable_context279",False)
    v=await game_view(client,h) # admitted story continues
    before=v["edge"]["energy"]
    v=await step(client,h,v,"S3","C3_1",s,prep=True,concurrent=True)
    assert before-v["edge"]["energy"]<9
    assert "верёвку" in v["edge"]["decisionResult163"]["text"]
    raw=await saved(dbs,hero)
    assert a.progress(raw,s["id"])[c.KEY]["claims"]==["S3:C3_1"]
    assert a.progress(raw,s["id"])["stage"]=="S6"
    async with dbs() as db:
        ch=await db.get(Character,hero)
        assert not [i for i in await survival.inventory(db,ch) if i.template_code=="rope261"]
    for disposition in ("skipped","read"):
        r=await client.post("/v030/wisdom266",headers=h,json={"id":"context279","disposition":disposition})
        assert r.status_code==200,r.text
        assert next(x for x in r.json()["history"] if x["id"]=="context279")["status"]==disposition
    assert "верёвку" in (await game_view(client,h))["edge"]["decisionResult163"]["text"]


@pytest.mark.asyncio
@pytest.mark.usefixtures("fresh_hut_per_test")
async def test_old_adventure_not_rewritten(test_client):
    client,dbs=test_client;s=get(c.POST)
    hero,h,v=await admit(client,dbs,s,rope=True,old=True)
    v=await step(client,h,v,"S1","C1_2",s)
    assert not any(x["id"].endswith(c.PREP) for x in v["edge"]["event"]["choices"])
    before=v["edge"]["energy"];v=await step(client,h,v,"S3","C3_1",s)
    assert before-v["edge"]["energy"]==4
    assert c.KEY not in a.progress(await saved(dbs,hero),s["id"])


@pytest.mark.asyncio
@pytest.mark.usefixtures("fresh_hut_per_test")
async def test_native_rescue_pry_biography_and_receipt(test_client):
    client,dbs=test_client;s=get(c.GOOSE)
    hero,h,v=await admit(client,dbs,s)
    async with dbs() as db:
        ch=await db.get(Character,hero)
        weapon=next(i for i in await survival.inventory(db,ch) if i.equipped_slot=="MAIN_HAND")
        weapon.template_code=cudgel266.CODE;weapon.durability=35;weapon.max_durability=35
        uid=weapon.id;await db.commit()
    v=await step(client,h,v,"S1","C1_2",s)
    v=await step(client,h,v,"S3","C3_2",s,concurrent=True)
    raw=await saved(dbs,hero)
    assert a.progress(raw,s["id"])["stage"]=="S5"
    assert a.progress(raw,s["id"])[c.KEY]["claims"]==["S3:C3_2"]
    assert "девочк" in v["edge"]["decisionResult163"]["text"].lower()
    async with dbs() as db:
        w=await db.get(Item,uid)
        assert 0<w.durability<=35
        assert cudgel266.meta(w)["counts"]["rescue"]==1


@pytest.mark.asyncio
@pytest.mark.usefixtures("fresh_hut_per_test")
async def test_delayed_honey_actual_poison(test_client):
    client,dbs=test_client;s=get(c.HONEY)
    hero,h,v=await admit(client,dbs,s,bleed=True)
    v=await step(client,h,v,"S1" if s["start_scene"]=="S1" else "S01","C01_D",s)
    v=await step(client,h,v,"S02","C02_B",s,concurrent=True)
    raw=await saved(dbs,hero)
    assert raw[a.DEFER]["poison"] is True
    assert "капля" in v["edge"]["decisionResult163"]["text"]
    # Next accepted decision triggers native poison, not a new random penalty.
    v=await step(client,h,v,"S04","C04_A",s)
    raw=await saved(dbs,hero)
    assert not raw[a.DEFER].get("poison")
    assert raw["edge"]["sick"] is True and raw["edge"]["poison"]>=1
    assert "недомогание" in v["edge"]["decisionResult163"]["text"]


def test_matched_felix_context_and_dead_guard():
    char=SimpleNamespace(id=None,appearance={},skills={},narrative={},has_chill=False)
    story={"id":c.DEVILS};scene={"id":"S30"};choice={"id":"C30_C","next_scene":"S38"}
    # Only actual relation flags affect the already-authored partner action.
    base={};felix212.apply_raw(base,["felix212_betrayed:test"])
    friendly={};felix212.apply_raw(friendly,["felix212_saved:test"])
    dead={};felix212.apply_raw(dead,["felix212_dead:test"])
    save={"flags":["felix"]};c.start(save,story)
    b=c.evaluate(char,base,{},[],story,save,scene,choice)
    f=c.evaluate(char,friendly,{},[],story,save,scene,choice)
    assert b["effects"]==[{"type":"stamina","delta":-3}] and not f["effects"]
    assert c.evaluate(char,dead,{},[],story,save,scene,choice) is None
    save["flags"]=["hag"]
    assert c.evaluate(char,friendly,{},[],story,save,scene,choice) is None


@pytest.mark.asyncio
@pytest.mark.usefixtures("fresh_hut_per_test")
async def test_earned_goose_help_reduces_actual_cost(test_client,monkeypatch):
    client,dbs=test_client;s=get(c.GOOSE)
    costs=[]
    for alternate in ("C3_1","C3_3"):
        hero,h,v=await admit(client,dbs,s)
        v=await step(client,h,v,"S1","C1_2",s)
        v=await step(client,h,v,"S3",alternate,s)
        # Pin persisted rain, even if service weather shifted before the choice.
        monkeypatch.setattr(weather130,"conditions",lambda:weather130.Conditions("day","clear",900,2))
        before=v["edge"]["energy"]
        v=await step(client,h,v,"S4","C4_2",s)
        costs.append(before-v["edge"]["energy"])
        raw=await saved(dbs,hero)
        assert a.progress(raw,s["id"])["stage"]=="S6"
        assert a.progress(raw,s["id"])[c.KEY]["claims"]==["S4:C4_2"]
        if alternate=="C3_1":
            assert "Гусь сам" in v["edge"]["decisionResult163"]["text"]
            assert raw[a.STATE][s["id"]][c.KEY]["air"]["weather"]=="rain"
    assert costs[0]==6 and costs[1]>=8


@pytest.mark.asyncio
@pytest.mark.usefixtures("fresh_hut_per_test")
async def test_unselected_rope_cannot_be_used(test_client):
    client,dbs=test_client;s=get(c.POST)
    hero,h,v=await admit(client,dbs,s,rope=True)
    async with dbs() as db:
        ch=await db.get(Character,hero)
        raw=deepcopy(ch.narrative);raw["edge"][pack261.KEY]["ids"]=[]
        a.refresh(await survival.inventory(db,ch),raw["edge"])
        ch.narrative=raw;await db.commit()
    v=await game_view(client,h);v=await step(client,h,v,"S1","C1_2",s)
    assert not any(x["id"].endswith(c.PREP) for x in v["edge"]["event"]["choices"])
    action=f"{a.PREFIX}{s['id']}:S3:C3_1"+c.PREP
    r=await command(client,h,v["revision"],action)
    assert r.status_code>=400,r.text
    async with dbs() as db:
        ch=await db.get(Character,hero)
        assert sum(i.quantity for i in await survival.inventory(db,ch) if i.template_code=="rope261")==1
    assert a.progress(await saved(dbs,hero),s["id"])["stage"]=="S3"


def test_craft_skill_and_named_exact_uuid_context():
    char=SimpleNamespace(id=None,appearance={},skills={},narrative={},has_chill=False)
    story={"id":c.GOOSE};scene={"id":"S3"};choice={"id":"C3_2","next_scene":"S5"}
    save={};c.start(save,story)
    weapon=SimpleNamespace(template_code=cudgel266.CODE,quantity=1,category=ItemCategory.WEAPON,durability=35,equipped_slot="MAIN_HAND",genetics={})
    ordinary=c.evaluate(char,{}, {},[weapon],story,save,scene,choice)
    assert {x["type"] for x in ordinary["effects"]}=={"stamina","gear_damage"}
    char.appearance={"origin":"carpenter"}
    crafted=c.evaluate(char,{}, {},[weapon],story,save,scene,choice)
    assert not crafted["effects"] and "опора" in crafted["prose"]
    char.appearance={}
    weapon.genetics={cudgel266.META:{"trait":cudgel266.TRAIT}}
    named=c.evaluate(char,{}, {},[weapon],story,save,scene,choice)
    assert not named["effects"] and "пустоты" in named["prose"]
    weapon.durability=0
    assert c.evaluate(char,{}, {},[weapon],story,save,scene,choice) is None


def test_frozen_release_refuses_deferred_module(monkeypatch):
    if not (settings.game_data_dir/"release096_profile.json").is_file():
        pytest.skip("release projection only")
    from app.main import fate_release_readiness
    from fastapi import HTTPException
    monkeypatch.setattr(settings,"app_env","production")
    import json
    for key in json.loads((settings.game_data_dir/"release096_profile.json").read_text())["deferred_flags"]:
        monkeypatch.setattr(settings,key,False)
    fate_release_readiness()
    monkeypatch.setattr(settings,"enable_hearth276",True)
    with pytest.raises(HTTPException) as exc:fate_release_readiness()
    assert exc.value.status_code==503
