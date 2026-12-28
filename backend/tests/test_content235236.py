"""Author replay against normalized engine decisions (no live data)."""
from pathlib import Path
import json
from types import SimpleNamespace
from uuid import uuid4
from app.core.config import settings
from app.domains.world import adventure164 as adv,content235236 as c,fate199,fate201,attributes203,felix212
from app.domains.crafting import mastery

def test_story_graph_native_reachability(monkeypatch):
    monkeypatch.setattr(settings,"enable_content235236",True)
    monkeypatch.setattr(settings,"enable_road_content232",True)
    monkeypatch.setattr(fate201,"profile",lambda char:{"xp":0,"allocated":{s:0 for s in fate199.STATS}})
    monkeypatch.setattr(attributes203,"excess",lambda *_:0)
    monkeypatch.setattr(mastery,"experience",lambda *_:0)
    monkeypatch.setattr(fate201,"secret",lambda:b"synthetic-only-secret")
    stories=adv.catalogue({})
    rows=[stories[k] for k in c.IDS]
    assert sum(len(r["scenes"]) for r in rows)==119
    assert sum(len(s["choices"]) for r in rows for s in r["scenes"])==311
    assert sum(len(r["endings"]) for r in rows)==34
    root=Path(__file__).resolve().parents[2]
    for n in c.manuscript().values():
        assert (root/"frontend/public/assets/road235236"/(n["art"]+".webp")).is_file()
    routes=json.loads((root/"qa/content235236/routes.json").read_text())
    reached=set()
    for end,examples in routes.items():
        for example in examples:
            row=stories["ADV_232_VILLAGE235" if example["chapter"]=="road" else "ADV_232_DEVILS236"]
            char=SimpleNamespace(id=uuid4(),narrative={felix212.KEY:{"seen":["test"]} if example["friend"] else {}},skills={},appearance={})
            scenes={s["id"]:s for s in row["scenes"]}
            states=[(row["start_scene"],[],3)]
            for choice_id in example["route"]:
                next_states=[]
                for node,flags,stock in states:
                    scene=scenes.get(node)
                    if not scene:continue
                    choice=next((x for x in scene["choices"] if x["id"]==choice_id),None)
                    if not choice:continue
                    saved={"flags":flags,"firstSeenAt":1}
                    edge={"stock235236":stock,"adventureGear164":[]}
                    if adv.requirement(char,edge,saved,choice):continue
                    for roll in (0,99): # deliberately exercise both native hidden results
                        monkeypatch.setattr(fate199,"stable_number",lambda *_,n=roll:n)
                        r=c.resolve(char,edge,saved,choice)
                        state=(r["next_scene"] or r["ending_id"],r["replaceFlags235236"],stock-c.COST.get(choice_id,0))
                        if state not in next_states:next_states.append(state)
                states=next_states
            if any(r[0]==end for r in states):reached.add(end)
    assert reached==set(routes), sorted(set(routes)-reached)

import asyncio
from copy import deepcopy
import pytest
from app.models.game import Character,Item,ItemCategory
from .test_content232 import test_client,fresh_hut_per_test,direct_fixture,PROFILES,game_view,ok,command,items_by_code,make_hero,skills_for
from app.domains.world import weather130

@pytest.mark.asyncio
async def test_actual_commands_all_34_endings(test_client,fresh_hut_per_test,monkeypatch):
    client,sessions=test_client
    for k in ("enable_adventure164","enable_road_content232","five_sparks153_enabled","enable_fate201","enable_decision_memory196","enable_content235236"):
        monkeypatch.setattr(settings,k,True)
    monkeypatch.setattr(weather130,"conditions",lambda *a:weather130.Conditions("day","clear",600,1))
    stories=adv.catalogue({})
    root=Path(__file__).resolve().parents[2]
    routes=json.loads((root/"qa/content235236/routes.json").read_text())
    original_roll=fate199.stable_number
    current_roll=0
    def roll(secret,domain,*parts):
        return current_roll if domain=="235236-check" else original_roll(secret,domain,*parts)
    monkeypatch.setattr(fate199,"stable_number",roll)
    total=0
    for end,examples in routes.items():
        match=None
        for example in sorted(examples,key=lambda e:e["steps"]):
            row=stories["ADV_232_VILLAGE235" if example["chapter"]=="road" else "ADV_232_DEVILS236"]
            scenes={s["id"]:s for s in row["scenes"]}
            projected=SimpleNamespace(id=uuid4(),narrative={felix212.KEY:{"seen":["test"]} if example["friend"] else {}},skills={},appearance={},onboarding_step=5)
            states=[(row["start_scene"],[],3,[])]
            for choice_id in example["route"]:
                next_states=[]
                for node,flags,stock,path in states:
                    scene=scenes.get(node)
                    if not scene:continue
                    choice=next((x for x in scene["choices"] if x["id"]==choice_id),None)
                    if not choice:continue
                    saved={"flags":flags,"firstSeenAt":1}
                    edge={"stock235236":stock,"adventureGear164":[]}
                    if adv.requirement(projected,edge,saved,choice):continue
                    for current_roll in (0,99):
                        res=c.resolve(projected,edge,saved,choice)
                        triplet=(res["next_scene"] or res["ending_id"],res["replaceFlags235236"],stock-c.COST.get(choice_id,0))
                        state=(*triplet,[*path,(node,choice_id,current_roll)])
                        if not any(v[:3]==triplet for v in next_states):next_states.append(state)
                states=next_states
            found=next((v[-1] for v in states if v[0]==end),None)
            if found:
                match=(row,example,found);break
        assert match,end
        row,example,path=match
        hero,h,state=await direct_fixture(client,sessions,row,PROFILES[0],hp=100)
        async with sessions() as db:
            char=await db.get(Character,hero)
            raw=deepcopy(char.narrative)
            if example["friend"]:raw[felix212.KEY]={"seen":["test"]}
            db.add(Item(owner_char_id=hero,hut_id=char.hut_id,category=ItemCategory.RESOURCE,template_code="scrap_metal",quantity=3))
            char.narrative=raw
            await db.commit()
        state=await game_view(client,h)
        for n,(scene,choice,current_roll) in enumerate(path):
            action=adv.PREFIX+row["id"]+":"+scene+":"+choice
            assert state["edge"]["adventure164"]["stage"]==scene,(end,n,state["edge"])
            assert action in {x["id"] for x in state["edge"]["event"]["choices"]},(end,scene,choice,state["edge"]["event"])
            if n==len(path)-1:
                pair=await asyncio.gather(command(client,h,state["revision"],action),command(client,h,state["revision"],action))
                assert all(x.status_code==200 for x in pair), (end,[x.text[:300] for x in pair])
                state=pair[0].json()
                assert state["edge"]["decisionResult163"]==pair[1].json()["edge"]["decisionResult163"]
            else:state=await ok(client,h,state,action)
            assert state["edge"]["decisionResult163"]["text"]
            total+=1
        assert state["edge"]["decisionResult163"]["endingId"]==end
        assert not state["edge"].get("adventure164")
        assert (await game_view(client,h))["edge"]["decisionResult163"]==state["edge"]["decisionResult163"]
        assert (await command(client,h,state["revision"],action)).status_code==409
        async with sessions() as db:
            char=await db.get(Character,hero)
            saved=char.narrative[adv.STATE][row["id"]]
            assert end in saved["endings"],(end,saved.get("stage"),saved.get("endings"))
            assert saved.get("rewarded") is True
            assert not saved.get("stage")
        bag={k:v["qty"] for k,v in state["edge"]["bag"].items()}
        for code,qty in c.PRIZES.get(end,{}).items():assert bag.get(code,0)>=qty,(end,bag)
        before=await items_by_code(sessions,hero)
        state=await ok(client,h,state,"home")
        after=await items_by_code(sessions,hero)
        for code,qty in bag.items():assert after.get(code,0)-before.get(code,0)==qty,(end,code,qty)
    print("Native API route decisions",total)


@pytest.mark.asyncio
async def test_natural_discovery_resume_closed_admission(test_client,fresh_hut_per_test,monkeypatch):
    from app.domains.world import expedition,content232
    for k in ("enable_adventure164","enable_road_content232","five_sparks153_enabled","enable_fate201","enable_decision_memory196","enable_content235236"):
        monkeypatch.setattr(settings,k,True)
    client,sessions=test_client
    profile=(*PROFILES[-1][:3],["smith","carpenter","tanner","herbalist"])
    hero,h=await make_hero(client,sessions,roads=8,hp=100)
    async with sessions() as db:
        char=await db.get(Character,hero);char.skills=skills_for(profile)
        raw=deepcopy(char.narrative);raw["journeys"]=4;char.narrative=raw
        await db.commit()
    monkeypatch.setattr(expedition.random,"random",lambda:0.95)
    monkeypatch.setattr(expedition.random,"choice",lambda seq:seq[0])
    monkeypatch.setattr(expedition.random,"choices",lambda seq,weights,**_: [seq[max(range(len(seq)),key=lambda i:weights[i])]])
    async def trip(state,target=None):
        for _ in range(22):
            state=await ok(client,h,state,"depart:road:0:0")
            assert "adventureOffer164" not in state["edge"]
            forged=adv.OPEN+(target or "ADV_232_VILLAGE235")
            assert (await command(client,h,state["revision"],forged)).status_code==409
            state=await ok(client,h,state,"path:0")
            assert "adventureOffer164" not in state["edge"]
            stock=state["edge"]["stock"]
            choice=next(x for x in state["edge"]["event"]["choices"] if all(stock.get(k,0)>=v for k,v in x.get("supplies",{}).items()))
            state=await ok(client,h,state,choice["id"])
            offer=state["edge"].get("adventureOffer164")
            if offer and offer["id"].removeprefix(adv.OPEN) in (c.IDS if target is None else {target}):
                assert offer==(await game_view(client,h))["edge"]["adventureOffer164"]
                return await ok(client,h,state,offer["id"])
            state=await ok(client,h,state,"home")
        pytest.fail("new legend not naturally offered")
    state=await trip(await game_view(client,h))
    sid=state["edge"]["adventure164"]["storyId"]
    action=state["edge"]["event"]["choices"][0]["id"]
    state=await ok(client,h,state,action)
    stage=state["edge"]["adventure164"]["stage"]
    state=await ok(client,h,state,"home")
    monkeypatch.setattr(settings,"enable_content235236",False)
    monkeypatch.setattr(settings,"enable_road_content232",False)
    state=await trip(state,sid)
    assert state["edge"]["adventure164"]["stage"]==stage
    assert (await game_view(client,h))["edge"]["adventure164"]["stage"]==stage

def test_dead_felix_and_real_barter(monkeypatch):
    monkeypatch.setattr(settings,"enable_content235236",True)
    monkeypatch.setattr(settings,"enable_road_content232",True)
    story=adv.catalogue({})["ADV_232_DEVILS236"]
    scenes={s["id"]:s for s in story["scenes"]}
    raw={felix212.KEY:{"dead":True}}
    char=SimpleNamespace(narrative=raw)
    saved={"flags":["felix"]}
    c23=next(x for x in scenes["S23"]["choices"] if x["id"]=="C23_A")
    assert not c.allowed(char,{},saved,c23)
    for k in ("S06","S45","S53","S58"):
        scene=c.dead_felix_scene(story,scenes[k],raw)
        assert scene["choices"][0]["next_scene"]=="S43"
        assert scene["choices"][0]["effects"]==[]
    barter=next(x for x in scenes["S12"]["choices"] if x["id"]=="C12_A")
    assert not c.allowed(char,{"stock235236":0},{"flags":[]},barter)
    assert c.allowed(char,{"stock235236":1},{"flags":[]},barter)
    assert not c.allowed(char,{"stock235236":1},{"flags":["spentBarter235236"]},barter)
