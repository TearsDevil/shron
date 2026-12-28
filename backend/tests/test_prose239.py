"""Targeted editorial regression for the actual 164 choice receipt.
No RNG patches; directed synthetic positions, real decision/receipt transaction.
"""
from copy import deepcopy
from uuid import UUID
import pytest

from app.core.config import settings
from app.domains.world import adventure164 as adv, content235236 as c, marineris234w as mar, felix212
from app.domains.world.prose239 import BRIDGES, marineris_test
from app.models.game import Character, Item, ItemCategory
from .test_content232 import direct_fixture, PROFILES, projection_profile
from .test_mire060 import game_view, ok, command
from .test_package5_integration import test_client, fresh_hut_per_test

@pytest.fixture(autouse=True)
def enabled(monkeypatch):
    for flag in ("enable_adventure164","enable_road_content232","five_sparks153_enabled",
                 "enable_fate201","enable_decision_memory196","enable_content235236","enable_marineris234w"):
        monkeypatch.setattr(settings,flag,True)
    monkeypatch.setattr(settings,"app_env","development")
    monkeypatch.setattr(settings,"fate201_secret","prose239-closed-fixture-no-live-secret")

def test_all_blank_transitions_have_post_choice_prose():
    source=c.manuscript()
    missing={ch["id"] for node in source.values() for ch in node["choices"]
             if not ch["out"] and source[ch["to"]]["choices"]}
    assert len(missing)==72 and set(BRIDGES)==missing
    blanks=0;terminals=0;tested=0
    for story in adv.catalogue({}).values():
        if story["id"] not in c.IDS:continue
        hero,edge=projection_profile(PROFILES[0],"")
        hero.id=UUID("d1b4c3d9-2390-453d-872b-383f571b4427")
        hero.narrative[felix212.KEY]={"seen":["prose-fixture"]}
        edge["stock235236"]=6
        for scene in story["scenes"]:
            for choice in scene["choices"]:
                ch=choice["source235236"];flags={"felix"}
                for group in ch.get("req","").split():
                    term=group.split("/")[0]
                    if term.startswith("!"):flags.discard(term[1:])
                    else:flags.add(term)
                saved={"flags":sorted(flags),"firstSeenAt":1}
                out=c.resolve(hero,edge,saved,choice)
                text=out["result_text"]
                assert "Ты доводишь дело до развязки" not in text
                if out["next_scene"]:
                    assert text and text!=choice["label"].strip(),choice["id"]
                elif not text:
                    # The blank final is rendered only once its ending is committed.
                    ending=next(e for e in story["endings"] if e["id"]==out["ending_id"])
                    assert ending["description"].strip()
                    terminals+=1
                if not ch["out"]:blanks+=1
                tested+=1
    assert tested==311 and blanks==93 and terminals>0

def test_marineris_all_15_test_dynamics_maintain_author_prose():
    count=0
    for node,data in mar.source().items():
        for choice in data["choices"]:
            if choice.get("test"):
                _,yes,no=choice["test"];body=choice["text"].replace("¶","\n\n")
                success=marineris_test(body,node,yes)
                failure=marineris_test(body,node,no)
                assert success!=failure and body in success and body in failure
                assert "70%" not in success and "70%" not in failure
                count+=1
    assert count==15
    assert marineris_test("Приземляешься в сено.","yard","зацепившись полой, повисаешь на жерди").startswith("Зацепившись")

async def stage(db,hero,story,node,flags=(),**extra):
    char=await db.get(Character,hero)
    raw=deepcopy(char.narrative)
    saved=raw[adv.STATE][story["id"]];saved.update(stage=node,flags=list(flags),**extra)
    raw["edge"][adv.SCENE]["stage"]=node
    char.narrative=raw
    return char

@pytest.mark.asyncio
async def test_blank_transition_terminal_and_chronicle_native(test_client,fresh_hut_per_test):
    client,sessions=test_client
    story=adv.catalogue({})["ADV_232_DEVILS236"]
    hero,h,_=await direct_fixture(client,sessions,story,PROFILES[0])
    async with sessions() as db:
        await stage(db,hero,story,"S11",("felix",))
        await db.commit()
    state=await game_view(client,h)
    cmd=adv.PREFIX+story["id"]+":S11:C11_A"
    after=await ok(client,h,state,cmd)
    r=after["edge"]["decisionResult163"]
    assert "Феликс отдаёт залог" in r["text"] and r["text"]!=r["choice"]
    assert r==(await game_view(client,h))["edge"]["decisionResult163"]
    async with sessions() as db:
        char=await stage(db,hero,story,"S39")
        await db.commit()
    state=await game_view(client,h)
    cmd=adv.PREFIX+story["id"]+":S39:C39_A"
    after=await ok(client,h,state,cmd)
    r=after["edge"]["decisionResult163"]
    assert r["endingId"]=="F16" and "Из котелка" in r["text"] and "Ты доводишь" not in r["text"]
    assert {x["code"]:x["delta"] for x in r["changes"] if x["kind"]=="bag"}==c.PRIZES["F16"]
    again=await command(client,h,state["revision"],cmd)
    assert again.status_code==200 and again.json()["edge"]["decisionResult163"]==r
    async with sessions() as db:
        char=await db.get(Character,hero)
        saved=char.narrative[adv.STATE][story["id"]]
        assert saved["endingProse239"]["F16"] in r["text"]
        assert saved["lastDecisions"][-1]["result"]==saved["endingProse239"]["F16"]
        row=next(x for x in adv.chronicle(char.narrative) if x["id"]==story["id"])
        assert row["ending"]["text"]==saved["endingProse239"]["F16"]
        assert {x["id"] for x in row["endings"]}=={"F16"}

@pytest.mark.asyncio
async def test_native_exchange_cost_and_actual_cashback(test_client,fresh_hut_per_test):
    client,sessions=test_client;story=adv.catalogue({})["ADV_232_DEVILS236"]
    hero,h,_=await direct_fixture(client,sessions,story,PROFILES[0])
    async with sessions() as db:
        char=await stage(db,hero,story,"S33")
        db.add(Item(owner_char_id=hero,hut_id=char.hut_id,category=ItemCategory.RESOURCE,
                    template_code="scrap_metal",quantity=3))
        # Direct fixtures must model the cache filled by native departure,
        # just like the real inventory. No progress, award or RNG is altered.
        raw=deepcopy(char.narrative);raw["edge"]["stock235236"]=3;char.narrative=raw
        await db.commit()
    state=await game_view(client,h)
    cmd=adv.PREFIX+story["id"]+":S33:C33_B"
    after=await ok(client,h,state,cmd)
    result=after["edge"]["decisionResult163"]
    assert result["endingId"]=="F07" and "металл" in result["text"]
    rows={x["kind"]:x["delta"] for x in result["changes"] if x.get("code")=="scrap_metal"}
    assert rows=={"inventory":-3,"bag":1}
    assert "лишнюю монету и суёт тебе" not in result["text"]

@pytest.mark.asyncio
async def test_stale_stock_native_receipt_and_rejection(test_client,fresh_hut_per_test):
    client,sessions=test_client;story=adv.catalogue({})["ADV_232_DEVILS236"]
    hero,h,_=await direct_fixture(client,sessions,story,PROFILES[0])
    async with sessions() as db:
        await stage(db,hero,story,"S33")
        await db.commit()
    state=await game_view(client,h)
    cmd=adv.PREFIX+story["id"]+":S33:C33_B"
    assert cmd not in {x["id"] for x in state["edge"]["event"]["choices"]}
    rejected=await command(client,h,state["revision"],cmd)
    assert rejected.status_code==409
    assert (await game_view(client,h))["revision"]==state["revision"]
    async with sessions() as db:
        char=await db.get(Character,hero)
        # Simulate a real inventory change while the journey's cached stock
        # still reflects its last view, without granting any story progress.
        db.add(Item(owner_char_id=hero,hut_id=char.hut_id,category=ItemCategory.RESOURCE,
                    template_code="scrap_metal",quantity=3))
        assert char.narrative["edge"]["stock235236"]==0
        await db.commit()
    state=await game_view(client,h)
    assert cmd not in {x["id"] for x in state["edge"]["event"]["choices"]}
    after=await ok(client,h,state,cmd)
    receipt=after["edge"]["decisionResult163"]
    rows={x["kind"]:x["delta"] for x in receipt["changes"] if x.get("code")=="scrap_metal"}
    assert receipt["endingId"]=="F07" and rows=={"inventory":-3,"bag":1}
    assert (await game_view(client,h))["edge"]["decisionResult163"]==receipt
    replay=await command(client,h,state["revision"],cmd)
    assert replay.status_code==200 and replay.json()["edge"]["decisionResult163"]==receipt

@pytest.mark.asyncio
async def test_native_marineris_outcome_receipt_and_unique_gift(test_client,fresh_hut_per_test):
    client,sessions=test_client
    story=adv.catalogue({})[mar.key("meet")]
    hero,h,state=await direct_fixture(client,sessions,story,PROFILES[0])
    state=await ok(client,h,state,adv.PREFIX+story["id"]+":meet:meet_1")
    state=await ok(client,h,state,adv.PREFIX+story["id"]+":nose:nose_2")
    r=state["edge"]["decisionResult163"]
    assert "Из норы пулей вылетает щенок" in r["text"]
    assert ("Корень поддаётся сразу" in r["text"]) ^ ("Пока вы возитесь, спину сводит" in r["text"])
    if "спину сводит" in r["text"]:
        assert any(x["kind"]=="stamina" and x["delta"]<0 for x in r["changes"])
    state=await ok(client,h,state,adv.PREFIX+story["id"]+":paw:paw_1")
    assert "стала доверять" in state["edge"]["decisionResult163"]["text"]
    # A directed original gift, and the same gift through a distinct eligible episode.
    for root,node,expected in (("cat","sole",True),("bell","sins",False)):
        tale=adv.catalogue({})[mar.key(root)]
        hero,h,_=await direct_fixture(client,sessions,tale,PROFILES[0])
        async with sessions() as db:
            char=await stage(db,hero,tale,node)
            if not expected:
                raw=deepcopy(char.narrative);raw[mar.STATE]={"gifts":["thread"]};char.narrative=raw
            await db.commit()
        state=await game_view(client,h)
        after=await ok(client,h,state,adv.PREFIX+tale["id"]+":"+node+":"+node+"_1")
        r=after["edge"]["decisionResult163"]
        eq=any(x.get("code")=="story_marineris_thread" and x["delta"]==1 for x in r["changes"])
        assert eq==expected
        assert ("Подарок остаётся" if expected else "Второго не прибавилось") in r["text"]
        if not expected:
            assert "У тебя под дверью пучок льна" not in r["text"]
        async with sessions() as db:
            char=await db.get(Character,hero)
            saved=char.narrative[adv.STATE][tale["id"]]
            row=next(x for x in adv.chronicle(char.narrative) if x["id"]==tale["id"])
            assert row["ending"]["text"]==saved["endingProse239"][saved["lastEnding"]]

def test_system_ending_remains_in_chronicle():
    raw={adv.STATE:{mar.key("fair"):{"firstSeenAt":1,"endings":["MAR_FELIX_ABSENT"],
                                     "lastEnding":"MAR_FELIX_ABSENT"}}}
    row=adv.chronicle(raw)[0]
    assert row["ending"]["id"]=="MAR_FELIX_ABSENT" and row["openedEndings"]==1
    assert "Феликса" in row["ending"]["text"]
