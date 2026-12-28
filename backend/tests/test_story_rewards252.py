"""Finite individual ending prizes and natural rediscovery. Synthetic only."""
from copy import deepcopy
from types import SimpleNamespace
import uuid
import pytest
from app.core.config import settings
from app.domains.world import (adventure164 as adv, fate201 as f, fate200,
    story_rewards252 as sr, tale_discovery215 as d, asides129, survival, expedition)
from app.models.game import Character, CharacterStatus
from .test_fate203_recovery_transport import state, actor, call, command, choose, local_recovery

@pytest.fixture(autouse=True)
def flags(monkeypatch):
    for name in ("enable_fate201","enable_fate201_new_tales","enable_fate209","enable_fate212","enable_fate215_discovery"):
        monkeypatch.setattr(settings,name,True)

def test_all_road_catalogue_rewards_are_bounded_and_real():
    stories=adv._catalogue(True,True,True,True,True,True)
    mapped=[]
    for sid,story in stories.items():
        for end in story["endings"]:
            found=sr.road(story,end,{})
            if not found:continue
            code,prose=found
            assert code in survival.materials and len(prose)>15
            assert not end.get("reward") and end["outcome_type"] in ("good","bittersweet")
            for saved in ({"rewarded":True},{"endings":["committed"]},{"stepClaims":["paid"]},{"materialPrize252":True}):
                assert sr.road(story,end,saved) is None
            mapped.append((sid,end["id"]))
    assert len({sid for sid,end in mapped})>=30
    assert len(mapped)==len(set(mapped))
    for sid,story in stories.items():
        if story.get("buffy245") or story.get("buffy246"):
            assert not any(sr.road(story,e,{}) for e in story["endings"])

def test_real_rediscovery_once_on_last_safe_step_and_refusal(monkeypatch):
    char=SimpleNamespace(id=uuid.uuid4(),hp=100)
    story=f.STORY; region=f.region_id(story); run={"story":story,"id":"prior","ending":"END_TURNED_ROAD"}
    raw={"road_count":8,"journeys":4,f.PRESENCE:{"story":story,"saved":[story,f.FELIX_MAP]}}
    char.narrative=raw
    f.mark_end251(raw,run)
    assert raw["tale251"][story]["after"]==13 and f.replay_locked251(char,run,story)
    monkeypatch.setattr(d,"repeat_roll252",lambda *a:0) # directed branch, not chance estimate
    edge={"asides129":True,"limit":5,"solved":5}
    raw["road_count"]=11
    assert not d.offer(raw,edge,region,char)
    raw["road_count"]=12
    assert not d.offer(raw,{**edge,"solved":4},region,char)
    before=deepcopy(raw)
    scene=d.offer(raw,edge,region,char)
    assert scene["repeat252"] and scene["story"]==story
    for _ in range(10):assert d.offer(raw,edge,region,char)==scene
    assert raw==before
    edge.update(roadAsideScene129=scene["id"],asideUsed129=True)
    assert d.current(raw,edge,region)==scene
    asides129.choose(raw,edge,scene,d.action_id(scene,scene["choices"][1]),char)
    assert f.replay_locked251(char,run,story)
    assert d.offer(raw,edge,region,char) is None
    raw["journeys"]+=1
    edge={"asides129":True,"limit":5,"solved":5}
    scene=d.offer(raw,edge,region,char)
    edge.update(roadAsideScene129=scene["id"],asideUsed129=True)
    asides129.choose(raw,edge,scene,d.action_id(scene,scene["choices"][0]),char)
    assert not f.replay_locked251(char,run,story)
    assert not d.offer(raw,{"asides129":True,"limit":5,"solved":5},region,char)
    # After an actual replay produces the same ending, cooldown starts again.
    raw["road_count"]=13;f.mark_end251(raw,{**run,"id":"new-prior"})
    assert raw["tale251"][story]["seen"]==["END_TURNED_ROAD"]
    assert raw["tale251"][story]["after"]==18 and not raw["tale251"][story]["heard"]

def test_legacy_actual_endings_and_impossible_remaining():
    raw={"road_count":3,"npcReactions215":{"version":1,"facts":["wolf_riot"]}}
    run={"story":f.STORY,"id":"old","ending":"END_TURNED_ROAD"}
    f.repair_tale_history252(raw,{"run":run,"archives":{f.FERRY:{"story":f.FERRY,"id":"ferry-old","ending":"END_209_24"}}})
    assert raw["tale251"][f.STORY]["seen"]==["END_RIOT_SAFE","END_TURNED_ROAD"]
    assert raw["tale251"][f.FERRY]["seen"]==["END_209_24"]
    for sid in f.STORIES:
        seen=list(f.reachable_ordinary252(sid))
        assert not f.remaining251(sid,{"seen":seen},None)
    assert not f.remaining251(f.FELIX_MAP,{"seen":[]},None,raw={"felix212":{"dead":True}})
    # No fabricated endings if the only record is a heard invitation.
    raw={"taleDiscovery215":{"known":[f.STORY]}}
    f.repair_tale_history252(raw,{"run":None,"archives":{}})
    assert "tale251" not in raw

def test_stable_roll_distribution_no_refresh_reroll():
    char=SimpleNamespace(id=uuid.UUID(int=42))
    rolls=[d.repeat_roll252(char,{"journeys":i},f.region_id(f.STORY)) for i in range(1000)]
    n=sum(v<15 for v in rolls)
    assert 115<n<185
    assert rolls==[d.repeat_roll252(char,{"journeys":i},f.region_id(f.STORY)) for i in range(1000)]

@pytest.mark.asyncio
@pytest.mark.parametrize("story,stage,choice,ending,code",[
    (f.STORY,"N12","CN12_A","END_VILLAGE_WITNESS","bast"),
    (f.FERRY,"S37","V3_S37_2","END_209_02","rags"),
    (f.FUNERAL,"F22","C212F_F22_1","END_212_F_JUSTICE","iron_strip"),
    (f.FELIX_MAP,"M07","C212M_M07_2","END_MAP_HOUSE","bast"),
])
async def test_native_terminal_inventory_receipt_and_locked_replay(local_recovery,story,stage,choice,ending,code):
    c,ss=local_recovery;cid,h=await actor(c,ss)
    async with ss() as db:
        char=await db.get(Character,cid)
        char.narrative={**char.narrative,d.KEY:{"version":1,"known":[story]}}
        prior=f.init_run(char,None,{},story)
        prior["stage"]=stage
        char.status=CharacterStatus.EXPEDITION
        if story==f.FERRY:prior["flags"]=["clue_midwife"]
        await f.save_state(db,char,{"revision":1,"archives":{}},prior)
        await db.commit()
    v=await call(c,h,"/v201/tale?story="+story)
    assert any(x["id"].endswith(":"+choice) for x in v["stage"]["choices"]),v
    v,b=await choose(c,h,v,choice)
    assert not v["active"] and not v["canStart"] and v["ending"]["id"]==ending
    assert any(x.get("code")==code and x["delta"]==1 for x in v["result"]["changes"]),v["result"]
    proof=await state(ss,cid)
    assert sum(i["quantity"] for i in proof["rows"] if i["template_code"]==code)==1
    assert await call(c,h,"/v201/tale/choice",b)==v and await state(ss,cid)==proof
    await call(c,h,"/v201/tale/start",{"operation":str(uuid.uuid4()),"revision":v["revision"],"story":story},expect=409)
    assert await state(ss,cid)==proof

@pytest.mark.asyncio
async def test_native_completed_road_hear_decline_then_accept_and_no_repeat_prize(local_recovery,monkeypatch):
    """Directed fifth-journey prerequisites; all accept/return/start paths native."""
    c,ss=local_recovery;cid,h=await actor(c,ss)
    story=f.STORY;region=f.region_id(story)
    async with ss() as db:
        char=await db.get(Character,cid)
        char.narrative={**char.narrative,d.KEY:{"version":1,"known":[story,f.FELIX_MAP]}}
        prior=f.init_run(char,None,{},story)
        prior["stage"]="N12"
        char.status=CharacterStatus.EXPEDITION
        await f.save_state(db,char,{"revision":1,"archives":{}},prior)
        await db.commit()
    v=await call(c,h,"/v201/tale?story="+story)
    v,_=await choose(c,h,v,"CN12_A")
    assert not v["canStart"]
    async with ss() as db:
        char=await db.get(Character,cid)
        raw=deepcopy(char.narrative);raw["road_count"]=raw["tale251"][story]["after"]-1
        char.narrative=raw
        await db.commit()
    monkeypatch.setattr(d,"repeat_roll252", lambda *a:0) # directed positive roll
    async def depart_complete():
        before=await call(c,h,"/v030/snapshot")
        road=await call(c,h,"/v030/command",{"revision":before["revision"],"action":"depart:road:0:0"})
        # The complete native route state is the test prerequisite. No prize,
        # offer or decision is put into the edge; those use real commands.
        async with ss() as db:
            char=await db.get(Character,cid);raw=deepcopy(char.narrative);edge=raw["edge"]
            edge["solved"]=edge["limit"]
            await_db=raw["edge"]
            # Use an actual region event identity for return/chronicle paths.
            await_db["visited"]=[next(iter(expedition.pool(raw,edge,0)))]
            if not isinstance(await_db["visited"][0],str):
                await_db["visited"]=[await_db["visited"][0]["id"]]
            char.narrative=raw;await db.commit()
        return await call(c,h,"/v030/snapshot")
    async def road_cmd(v,action):return await call(c,h,"/v030/command",{"revision":v["revision"],"action":action})
    for accept in (False,True):
        road=await depart_complete()
        assert road["edge"]["aside129"]["id"]==asides129.OPEN
        road=await road_cmd(road,asides129.OPEN)
        # Actual situation presented, either response is available.
        action=next(x["id"] for x in road["edge"]["event"]["choices"] if x["id"].endswith(":hear" if accept else ":pass"))
        road=await road_cmd(road,action)
        assert not road["edge"].get("aside129") or road["edge"]["aside129"]["id"]!=asides129.OPEN
        road=await road_cmd(road,"home")
        t=await call(c,h,"/v201/tale?story="+story)
        assert t["canStart"]==accept
    t,_=await command(c,h,t,"start",story=story)
    assert t["active"]
    async with ss() as db:
        char=await db.get(Character,cid);st=await f.read_state(db,char)
        run=st["run"];run["stage"]="N07";run["flags"]=[x for x in run["flags"] if x not in ("prison_prior_betrayal",)]
        # Choose a different full ending. Existing prior claim and run identity
        # stay intact through the native re-admission.
        await f.save_state(db,char,st,run);await db.commit()
    t=await call(c,h,"/v201/tale?story="+story)
    # First old completion prize was bast; another ending cannot create a new
    # monetary wallet even if its own supplemental row maps to a different code.
    async with ss() as db:
        char=await db.get(Character,cid);st=await f.read_state(db,char)
        assert "find:252_completion:"+story in st["run"]["claims"]
        end=next(x for x in f.catalogue(story)["endings"] if x["id"]=="END_RIOT_SAFE")
        assert sr.major(char,st["run"],end,[],fate200.make_item) is None
