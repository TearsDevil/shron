"""VII native integration with actual prior VI reports and isolated PostgreSQL.

No production data; identity and old chapter fixtures must predate the first
178 command. All site choices, effects, retreat and report use the native API.
"""
from __future__ import annotations

import asyncio
from copy import deepcopy
import time

import pytest
from sqlalchemy import select, text

from app.core.config import settings
from app.core.game_data import game_data_manager
from app.domains.world import adventure164, expedition, floor176, life153, map_presence154, shrine178 as chapter, starosta177 as prior
from app.models.game import Character,Hut,HutRoom,Item,ItemCategory,ItemRarity,User
from .test_floor172 import identity,read as shelter,command as world_command,step as world_step
from .test_starosta177 import pg,fixture as prior_fixture,route as prior_route,COMMON,state_and_items
from .test_package5_integration import test_client,_build_signed_init_data

PATH="/v178/shrine"

@pytest.fixture(autouse=True)
def signed_test_token(monkeypatch):
    # Shelter checks intentionally has no BOT_TOKEN; exercise the real auth
    # handler with an isolated, fabricated test token in both CI workflows.
    monkeypatch.setattr(settings,"bot_token","123456:LOCAL_TEST_BOT")



async def get(c,h):
    r=await c.get(PATH,headers=h)
    assert r.status_code==200,r.text
    return r.json()


async def act(c,h,s,action):
    return await c.post(PATH+"/command",headers=h,json={"revision":s["revision"],"action":action})


async def step(c,h,s,action):
    r=await act(c,h,s,action)
    assert r.status_code==200,(action,s["step"],r.text)
    return r.json()


def enabled(s):
    return {x["id"] for x in s["choices"] if x.get("enabled")}


async def fixture(c,ss,*,ending="guard",tier=1,hp=None,armed=True,with_keys=False):
    """Complete 177 through the same actual native transport, then construct
    the old save's historical house tier and optional existing keys."""
    hut,cid,h=await prior_fixture(c,ss,armed=armed,prior="trust")
    previous={**COMMON,"s01":"ask_trusted","s16":{"guard":"guard_records","witness":"public_witness","inquiry":"independent_inquiry"}[ending],
              "s17":"report_"+ending}
    done=await prior_route(c,ss,cid,h,previous)
    assert done["complete"]
    async with ss() as db:
        char=await db.get(Character,cid)
        assert prior.complete(prior.saved(char.narrative)) and prior.saved(char.narrative)["ending"]==ending
        house=await db.get(Hut,hut)
        house.season_chapter=tier
        # Older houses may preserve an already paid F4 despite old tier.
        assert await db.scalar(select(HutRoom.is_unlocked).where(HutRoom.hut_id==hut,HutRoom.room_code==floor176.ROOM))
        user=await db.get(User,char.user_id)
        tg_id=user.tg_id
        if hp is not None:
            char.hp=hp
            char.narrative={**char.narrative,"rest":int(time.time()),"rest_s":0,"rest_h":0}
        if with_keys:
            for category in (ItemCategory.QUEST,ItemCategory.RESOURCE):
                db.add(Item(hut_id=hut,owner_char_id=cid,template_code="rune_key",quantity=1,
                            category=category,genetics={},rarity=ItemRarity.COMMON))
        await db.commit()
    signed=await c.post("/auth/telegram",json={"init_data":_build_signed_init_data(tg_id,"QA178",settings.bot_token)})
    assert signed.status_code==200,signed.text
    assert signed.json()["snapshot"]["me"]["id"]==str(cid)
    return hut,cid,{"Authorization":"Bearer "+signed.json()["access_token"]}


async def house_facts(ss,hut,cid):
    async with ss() as db:
        house=await db.get(Hut,hut)
        rooms=(await db.scalars(select(HutRoom).where(HutRoom.hut_id==hut))).all()
        keys=(await db.scalars(select(Item).where(Item.owner_char_id==cid,Item.template_code=="rune_key"))).all()
        return dict(tier=house.season_chapter,stock=deepcopy(house.shared_storage),
                    rooms={r.room_code:(r.is_unlocked,r.unlock_progress) for r in rooms},
                    keys={str(i.id):(i.category.value,i.quantity) for i in keys})


@pytest.mark.asyncio
async def test_old_paid_f4_personal_only_and_unchanged_legacy_gates(pg,monkeypatch):
    monkeypatch.setattr(settings,"enable_shrine178",True)
    c,ss=pg
    hut,cid,h=await fixture(c,ss,with_keys=True)
    before=await house_facts(ss,hut,cid)
    assert before["tier"]==1 and before["rooms"]["herbalist_4"][0] and not before["rooms"]["sanctum_5"][0]
    raw,_=await state_and_items(ss,cid)
    assert chapter.KEY not in raw
    s=await get(c,h)
    assert s["revision"]==0 and s["step"]=="intro" and s["clues"]==[]
    view=await shelter(c,h)
    assert view["shrineStory"]=={"canOpen":True,"mustResume":False,"location":"izba"}
    assert view["campaign171"]["chapter"]["number"]==7
    legacy=next(r for r in view["roads"]["regions"] if r["id"]==chapter.REGION)
    assert legacy["lock"] and expedition.lock(raw,next(r for r in expedition.regions if r["id"]==chapter.REGION))
    for action in ("depart:ancient_sanctum","depart:road:6:0"):
        r=await world_command(c,h,await shelter(c,h),action)
        assert r.status_code in (400,409),(action,r.text)
    assert await house_facts(ss,hut,cid)==before
    # Another real resident shares the paid room but lacks the personal report.
    peer_id,peer=await identity(c)
    async with ss() as db:
        char=await db.get(Character,peer_id)
        char.hut_id=hut;char.onboarding_step=5;char.customization_completed=True
        char.room_location="izba"
        char.narrative={k:v for k,v in raw.items() if k!=prior.KEY}
        await db.commit()
    assert (await c.get(PATH,headers=peer)).status_code==409
    assert (await c.post(PATH+"/command",headers=peer,json={"revision":0,"action":"depart"})).status_code==409
    assert "shrineStory" not in await shelter(c,peer)
    async with ss() as db:
        char=await db.get(Character,peer_id)
        assert chapter.REGION not in map_presence154.allowed_locations(char,1,db.get_bind().url,butchery_open=True,smeltery_open=True)
    # Legacy raid remains the original named old raid, not a solo chapter action.
    boss=game_data_manager.current.monsters_bosses.raid_bosses["leshy_bonebreaker"]
    assert boss.min_players==3 and boss.max_players>=3 and boss.required_unlocked_room=="herbalist_4"
    r=await c.post("/night/raid",headers=h,json={"boss_code":"leshy_bonebreaker","participant_char_ids":[str(cid),str(peer_id)]})
    assert r.status_code==400 and "3" in r.text
    assert await house_facts(ss,hut,cid)==before


async def arrive_hub(c,h):
    s=await get(c,h)
    for _ in range(5):
        if s["step"]=="hub":
            assert s["away"];return s
        picks=[choice for choice in chapter.scenes()[s["step"]]["choices"] if choice["id"] in enabled(s)]
        assert picks
        s=await step(c,h,s,picks[0]["id"])
    assert False,"intro did not reach hub"



def risk(choice):
    """Choose deliberate safe paths with authored evidence, not random actions."""
    costs={"injury":100,"poison":75,"bleed":25,"curse":25,"supply_loss":15,"gear_damage":10,"medicine":5}
    return sum(costs.get(e["type"],max(0,-(e.get("delta") or e.get("hp") or e.get("stamina") or 0)))
               for e in choice["effects"])


def authored(s):
    return [c for c in chapter.scenes()[s["step"]]["choices"] if c["id"] in enabled(s)]


def choose(s,*,reverse=False,desired=None):
    rows=authored(s)
    assert rows,(s["step"],s["choices"])
    if s["step"]=="hub":
        candidates=[r for r in rows if any(f.startswith("FLAG_178_SITE_") for f in r.get("exclude_flags",()))]
        if candidates:
            return candidates[-1 if reverse else 0]["id"]
    if desired:
        if c:=next((r for r in rows if r.get("ending_id")==desired),None):
            return c["id"]
        flags={f for r in chapter.scenes().get("report",{}).get("choices",())
               if r.get("ending_id")==desired for f in r["requirements"]}
        if c:=next((r for r in rows if flags.intersection(r.get("set_flags",()))),None):
            return c["id"]
    return min(rows,key=lambda c:(risk(c),-len(c["clues"])))["id"]


@pytest.mark.asyncio
@pytest.mark.parametrize("old_ending,ending_idx,reverse,ritual",[("guard",0,False,"sequence"),("witness",1,True,"partial"),("inquiry",2,False,"break"),("guard",0,True,"bypass")])
async def test_real_177_endings_178_nonlinear_report_and_replay(pg,monkeypatch,old_ending,ending_idx,reverse,ritual):
    monkeypatch.setattr(settings,"enable_shrine178",True)
    c,ss=pg
    hut,cid,h=await fixture(c,ss,ending=old_ending,with_keys=True)
    before,items=await state_and_items(ss,cid);house_before=await house_facts(ss,hut,cid)
    assert f"FLAG_178_PRIOR_{old_ending.upper()}" in chapter.initial(before)["flags"]
    s=await arrive_hub(c,h)
    assert (await shelter(c,h))["shrineStory"]["mustResume"]
    assert s["region"]==chapter.REGION and s["campaign171"]["chapter"]["number"]==7
    assert (await act(c,h,s,"report_forged")).status_code==409
    assert (await world_command(c,h,await shelter(c,h),"walk",goal=[185,765])).status_code==409
    async with ss() as db:
        char=await db.get(Character,cid)
        assert map_presence154.position(char)[:2]==(chapter.REGION,"explore")
    desired=chapter.catalogue()["endings"][ending_idx]["id"]
    visited=[];paused=False
    for _ in range(100):
        if s["complete"]:break
        assert s["step"] not in ("battle","paused")
        action=choose(s,reverse=reverse,desired=desired)
        overrides={"ritual":"ritual_"+ritual}
        if ritual=="break":
            overrides.update(trail_entry="trail_pull",stone_entry="stone_blow",well_entry="well_plank",
                             cache_trap="cache_rip",idols_puzzle="idols_order_reversed",well_puzzle="well_bad_order")
        action=overrides.get(s["step"],action)
        assert action in enabled(s)
        if s["step"]=="hub" and any(x.get("id")==action and x.get("exclude_flags") for x in chapter.scenes()["hub"]["choices"]):
            assert action not in visited
            if visited and not paused:
                clues=s["clues"];p=await step(c,h,s,"home")
                assert p["step"]=="paused" and p["clues"]==clues and not p["away"]
                # Already-seen story 164 and legacy short/long route permissions don't change.
                same=await get(c,h)
                assert p["revision"]==same["revision"] and p["clues"]==same["clues"]
                v=await shelter(c,h);assert v["room"]=="izba"
                r=await world_command(c,h,v,"depart:ancient_sanctum")
                assert r.status_code in (400,409)
                s=await step(c,h,same,"resume");assert s["step"]=="hub" and s["clues"]==clues
                paused=True
            visited.append(action)
        row=next(x for x in authored(s) if x["id"]==action)
        if row.get("action")=="report":
            a,b=await asyncio.gather(act(c,h,s,action),act(c,h,s,action))
            assert a.status_code==b.status_code==200,(a.text,b.text)
            s=a.json();assert s["revision"]==b.json()["revision"] and s["complete"]
            break
        if not visited and s["step"]=="hub":assert False,"no site chosen"
        s=await step(c,h,s,action)
    assert s["complete"] and s["campaign171"]["complete"] and len(set(visited))==6 and paused,s
    assert s["campaign171"]["progress"]["done"]==s["campaign171"]["progress"]["total"]
    raw,after=await state_and_items(ss,cid)
    saved=chapter.saved(raw)
    assert chapter.complete(saved) and saved["ending"]==desired
    assert set(chapter.catalogue()["required_clues"])<={x["id"] for x in s["clues"]}
    assert len(set(saved["appliedDelayed"]))==len(saved["appliedDelayed"])
    if ritual=="break":
        assert {"wire_ache","dust_memory","well_strain","torn_copy"}<=set(saved["appliedDelayed"])
        assert "FLAG_178_RITUAL_BROKEN" in saved["flags"]
        assert saved["wounds"]>=3
    if ritual=="partial":assert "FLAG_178_RITUAL_PARTIAL" in saved["flags"]
    if ritual=="bypass":assert "FLAG_178_RITUAL_BYPASS" in saved["flags"]
    if ritual=="sequence":assert "FLAG_178_RITUAL_CORRECT" in saved["flags"]
    assert await house_facts(ss,hut,cid)==house_before
    for key in (prior.KEY,"roadStories164","fate",floor176.KEY,"road_flags"):
        assert raw[key]==before[key]
    assert not any(code=="unfinished_blade" for code,_ in after.values())
    assert len([row for row in (await get(c,h))["clues"]])==len(s["clues"])
    async with ss() as db:
        char=await db.get(Character,cid)
        assert sum(row["ts"]==chapter.KEY+":complete" for row in char.biography_log)==1
        if settings.enable_chronicle158:
            assert await db.scalar(text("SELECT count(*) FROM public.shron_chronicle_entry158 WHERE hut_id=:hut AND source_key=:key"),
                {"hut":hut,"key":f"{chapter.KEY}:complete:{cid}"})==1


@pytest.mark.asyncio
async def test_real_trap_death_idempotence_and_flag_evacuate(pg,monkeypatch):
    monkeypatch.setattr(settings,"enable_shrine178",True)
    c,ss=pg
    hut,cid,h=await fixture(c,ss,ending="guard",hp=3,armed=False)
    s=await arrive_hub(c,h)
    monkeypatch.setattr(life153,"randbelow",lambda n:0)
    # Locate a reachable authored injury, not an administrative life decrement.
    # Select a site and its risky choices. Completion is not needed to test an
    # actual fatal choice and the native checkpoint.
    seen=set()
    for _ in range(35):
        if s["step"]=="paused":break
        rows=authored(s)
        if s["step"]=="hub":
            row=next((x for x in rows if x["id"] not in seen and x.get("exclude_flags")),None)
            assert row
            seen.add(row["id"])
        else:
            row=max(rows,key=risk)
        assert row
        before=s
        s=await step(c,h,s,row["id"])
        if s["step"]=="paused":
            assert s["lifeOutcome153"]["lost_spark"] and s["sparks153"]["sparks"]==4
            same=await act(c,h,before,row["id"])
            assert same.status_code==200 and same.json()["sparks153"]["sparks"]==4
            assert same.json()["revision"]==s["revision"]
            break
    assert s["step"]=="paused" and not s["away"]
    assert s["sparks153"]["sparks"]==4
    reload=await get(c,h);assert reload["clues"]==s["clues"]
    assert (await act(c,h,reload,"resume")).status_code==409
    # Advance only elapsed recovery, not HP or inventory. Native rest restores
    # the standard minimum and existing Five Sparks keeps exactly one loss.
    async with ss() as db:
        char=await db.get(Character,cid)
        char.narrative={**char.narrative,"recover_until":int(time.time())-1}
        await db.commit()
    s=await step(c,h,await get(c,h),"resume")
    assert s["away"] and s["sparks153"]["sparks"]==4
    monkeypatch.setattr(settings,"enable_shrine178",False)
    async with ss() as db:
        assert await chapter.evacuate_all(db)>=1
    assert "shrineStory" not in await shelter(c,h)
    raw,_=await state_and_items(ss,cid)
    assert chapter.saved(raw)["step"]=="paused" and life153.public(raw)["sparks"]==4


@pytest.mark.asyncio
async def test_paused_shrine_allows_164_and_preserves_reconnect(pg,monkeypatch):
    monkeypatch.setattr(settings,"enable_shrine178",True)
    monkeypatch.setattr(settings,"enable_adventure164",True)
    c,ss=pg
    _,cid,h=await fixture(c,ss,ending="witness")
    side=adventure164.catalogue()["ADV_164_05_LAST_FIRE"];side_id=side["id"]
    async with ss() as db:
        char=await db.get(Character,cid)
        raw=deepcopy(char.narrative)
        raw[adventure164.STATE][side_id]=dict(stage=side["start_scene"],flags=[],decisions=[],endings=[],
            rewarded=False,firstSeenAt=life153.now(),lastSeenAt=life153.now())
        char.narrative=raw
        await db.commit()
    s=await arrive_hub(c,h)
    p=await step(c,h,s,"home")
    assert p["step"]=="paused"
    v=await world_step(c,h,await shelter(c,h),"depart:road:0:0")
    assert v["edge"]["adventureOffer164"]["id"]=="side164:open:"+side_id
    v=await world_step(c,h,v,v["edge"]["adventureOffer164"]["id"])
    assert v["edge"]["adventure164"]["stage"]==side["start_scene"]
    pending=await get(c,h);assert pending["step"]=="paused" and not pending["choices"]
    assert (await act(c,h,pending,"resume")).status_code==409
    v=await world_step(c,h,v,f"side164:{side_id}:{side['start_scene']}:C01_A")
    assert v["edge"]["adventure164"]["stage"]=="S02"
    v=await world_step(c,h,v,"home")
    assert not v.get("edge")
    resumed=await get(c,h)
    assert resumed["step"]=="paused" and resumed["revision"]==p["revision"] and resumed["clues"]==p["clues"]
    resumed=await step(c,h,resumed,"resume")
    assert resumed["step"]=="hub" and resumed["away"]
    async with ss() as db:
        char=await db.get(Character,cid)
        assert adventure164.progress(char.narrative,side_id)["stage"]=="S02"
