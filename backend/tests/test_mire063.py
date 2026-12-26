"""Integration with a dedicated numeric-loopback shron_mire063_* PostgreSQL instance."""
import asyncio
import os
import re
from copy import deepcopy
from urllib.parse import urlparse

import pytest
from sqlalchemy import select

from app.api import mire_063
from app.core.config import settings
from app.domains.combat import sandbox_061 as battle
from app.domains.world import mire063 as story
from app.models.game import Character, CharacterStatus, Item, ItemCategory
from .test_mire060 import make_hero, items_by_code, community, game_view
from .test_package5_integration import test_client

pytestmark = pytest.mark.asyncio
PATH = "/v063/mire"


@pytest.fixture
def isolated(test_client, monkeypatch):
    url = urlparse(os.getenv("SHRON_TEST_DATABASE_URL",""))
    if not (url.hostname in {"127.0.0.1","::1"} and re.fullmatch(r"/shron_mire063(?:_[a-z0-9_]+)?",url.path)):
        pytest.skip("Use the separate shron_mire063 test database")
    monkeypatch.setattr(settings,"app_env","development")
    monkeypatch.setattr(settings,"mire063_mode","on")
    return test_client


async def player(client,sessions,outcome="A_FULL",stage="goal",hp=100):
    id,h = await make_hero(client,sessions,hp=hp)
    async with sessions() as db:
        char = await db.get(Character,id)
        char.narrative = {**char.narrative, "mire060":{"state":stage,"attempt":1,"clue":outcome in {"A_FULL","B_PARTIAL"},
                           "outcome":outcome,"receipt":{"mireOutcome":outcome}},
                          "_combat061": {"sentinel":"untouched"}}
        db.add(Item(owner_char_id=id,hut_id=char.hut_id,category=ItemCategory.WEAPON,template_code="knotted_cudgel",
                    quantity=1,equipped_slot="MAIN_HAND",max_durability=35,durability=35,quality_score=45))
        await db.commit()
    return id,h


async def get(c,h):
    r = await c.get(PATH,headers=h)
    assert r.status_code==200,r.text
    return r.json()


async def post(c,h,s,action,**extra):
    return await c.post(PATH+"/command",headers=h,json={"revision":s["revision"],"action":action,**extra})


async def run(c,h,s,action,**extra):
    r = await post(c,h,s,action,**extra)
    assert r.status_code==200,(action,r.text)
    v=r.json()
    assert v["revision"]==s["revision"]+1 and v["commandApplied"],(action,v)
    return v


async def until_bolotnik(c,h,v):
    for move in ("investigate","follow","read_tracks","inspect_patrol","approach_bolotnik","fight"):
        v=await run(c,h,v,move)
    return v


async def win(c,h,v,phases=None):
    for _ in range(30):
        if v["status"]!="combat":
            return v
        foe=v["combat"]["enemy"]
        if phases is not None:
            phases.add(foe["phase"]["number"])
        intent = foe["intent"]["id"]
        if foe.get("opening"):
            ideal="heavy"
        elif phases is not None and intent == "brace":
            ideal="guard"
        else:
            ideal={"strike":"attack","heavy":"dodge","brace":"attack"}[intent]
        if not any(a["id"]==ideal and a["enabled"] for a in v["combat"]["actions"]):
            ideal="guard"
        v=await run(c,h,v,ideal)
    return v


@pytest.mark.parametrize("old,stage,ready",[("A_FULL","goal",True),("B_PARTIAL","goal",True),
                          ("A_FULL","debrief",False),("C_RETREAT","prepare",False),("D_DEFEAT","prepare",False)])
async def test_legacy_outcomes_do_not_reissue_060(isolated,old,stage,ready):
    c,ss=isolated
    id,h=await player(c,ss,old,stage)
    before=await community(ss,id)
    v=await get(c,h)
    assert v["status"]==("available" if ready else "locked")
    r=await post(c,h,v,"investigate")
    assert r.status_code==(200 if ready else 409)
    async with ss() as db:
        char=await db.get(Character,id)
        assert char.narrative["mire060"]["state"]==stage
        assert char.narrative["_combat061"]=={"sentinel":"untouched"}
    assert await community(ss,id)==before


async def bestiary(c,h):
    r = await c.get("/v084/bestiary", headers=h)
    assert r.status_code == 200 and r.headers["cache-control"] == "private, no-store"
    return {entry["id"]: entry for entry in r.json()["entries"] if entry["known"]}


async def test_bestiary084_old_save_and_other_player_remain_private(isolated):
    c, ss = isolated
    id, h = await player(c, ss)
    _, other = await player(c, ss)
    async with ss() as db:
        char = await db.get(Character,id)
        saved = story.initial()
        saved.update(defeated=[story.BOSS], status="complete", rewardStatus="granted")
        char.narrative = {**char.narrative, story.KEY: saved}
        await db.commit()
    assert (await c.get("/v084/bestiary")).status_code == 401
    assert await bestiary(c,h) == {}
    assert await bestiary(c,other) == {}
    async with ss() as db:
        assert (await db.get(Character,id)).bestiary084 is None


async def test_complete_route_real_turns_forgery_and_idempotent_claim(isolated, monkeypatch):
    # This route verifies idempotence; the R1 matrix separately exercises 8 seeds.
    monkeypatch.setattr(battle.gatekeeper_063, "randbits", lambda bits: 42)
    c,ss=isolated
    from ._prepared_combat221 import equip, choose
    id,h=await player(c,ss)
    await equip(ss,id)
    old=await game_view(c,h)
    community_before=await community(ss,id)
    v=await until_bolotnik(c,h,await get(c,h))
    assert v["combat"]["enemy"]["id"]=="bog_wraith"
    seen = await bestiary(c,h)
    assert set(seen) == {"bog_wraith"} and not seen["bog_wraith"]["victory"]
    assert (await c.post("/v030/command",json={"revision":old["revision"],"action":"depart:mire"},headers=h)).status_code==409
    assert (await post(c,h,v,"win",hp=999)).status_code==422
    for _ in range(30):
        if v["status"]!="combat": break
        v=await run(c,h,v,choose(v["combat"],"mire"))
    assert v["status"]=="aftermath" and "bog_wraith" in v["defeated"]
    studied_foe = (await bestiary(c,h))["bog_wraith"]
    assert studied_foe["wins"] == 1 and studied_foe["studied"] and "guide" in studied_foe
    v=await run(c,h,v,"proceed")
    assert (await post(c,h,v,"approach_bolotnik")).status_code == 409
    for choice in ("read_marks","examine_order","discover","home"):
        v=await run(c,h,v,choice)
    assert set(v["clues"])==story.REQUIRED and v["bossDiscovered"]
    async with ss() as db:
        char=await db.get(Character,id)
        assert char.hp<100
        weap=next(i for i in (await db.scalars(select(Item).where(Item.owner_char_id==id))).all() if i.equipped_slot=="MAIN_HAND")
        assert weap.durability<weap.max_durability
        # This independent encounter QA fixture simulates legitimate repair/rest
        # between battles; the browser smoke exercises normal entry separately.
        char.hp=char.max_hp
        char.stamina=char.max_stamina
        weap.durability=weap.max_durability
        for item in (await db.scalars(select(Item).where(Item.owner_char_id==id))).all():
            if item.equipped_slot: item.durability=item.max_durability
        await db.commit()
    v=await run(c,h,v,"resume")
    v=await run(c,h,v,"prepare_boss")
    assert v["combat"]["enemy"]["hp"]==v["combat"]["enemy"]["maxHp"]
    r1,r2=await asyncio.gather(*(post(c,h,v,"fight") for _ in range(2)))
    assert r1.status_code==r2.status_code==200
    assert sum(r.json()["commandApplied"] for r in (r1,r2))==1
    v=await get(c,h)
    phases=set()
    for _ in range(30):
        if v["status"]!="combat": break
        phases.add(v["combat"]["enemy"]["phase"]["number"])
        v=await run(c,h,v,choose(v["combat"],"mire"))
    assert v["status"]=="decision",v
    assert phases=={1,2,3} and v["rewardStatus"]=="earned"
    observed_boss = (await bestiary(c,h))[story.BOSS]
    assert observed_boss["wins"] == 1 and observed_boss["studied"] and "guide" in observed_boss
    assert observed_boss["trophy"]["owned"] is False
    v=await run(c,h,v,"secret")
    v=await run(c,h,v,"home")
    assert v["status"]=="report" and v["rewardStatus"]=="earned"
    assert not (await items_by_code(ss,id))[story.TROPHY["code"]]
    r1,r2=await asyncio.gather(*(post(c,h,v,"report") for _ in range(2)))
    assert r1.status_code==r2.status_code==200
    assert (await bestiary(c,h))[story.BOSS]["trophy"]["owned"] is True
    assert sum(r.json()["commandApplied"] for r in (r1,r2))==1
    v=await get(c,h)
    assert v["status"]=="complete" and v["readyForNext"] and v["communityStance"]=="discreet"
    assert (await items_by_code(ss,id))[story.TROPHY["code"]]==1
    assert (await post(c,h,v,"report")).status_code==409
    assert (await game_view(c,h))["roads"]["regions"]==old["roads"]["regions"]
    assert await community(ss,id)==community_before


async def test_reconnect_single_last_item_defeat_and_drain(isolated,monkeypatch):
    c,ss=isolated
    id,h=await player(c,ss,hp=20)
    async with ss() as db:
        char=await db.get(Character,id)
        item=Item(owner_char_id=id,hut_id=char.hut_id,category=ItemCategory.CONSUMABLE,template_code="field_wrap",quantity=1)
        db.add(item);await db.commit(); item_id=str(item.id)
    v=await get(c,h)
    for move in ("investigate","follow","read_tracks","inspect_patrol","approach_bolotnik"):
        v=await run(c,h,v,move)
    v=await run(c,h,v,"fight",itemIds=[item_id])
    assert v["combat"]["player"]["hp"]==20
    v=await run(c,h,v,"guard")
    a,b=await asyncio.gather(*(post(c,h,v,"use",itemId=item_id) for _ in range(2)))
    assert a.status_code==b.status_code==200,(a.text,b.text)
    assert sum(r.json()["commandApplied"] for r in (a,b))==1
    assert (await items_by_code(ss,id))["field_wrap"]==0
    v=await get(c,h)
    assert not v["commandApplied"] and v["combat"]["round"]==3
    monkeypatch.setattr(settings,"mire063_mode","off")
    v=await get(c,h)  # off drains active fights
    for _ in range(8):
        if v["status"]!="combat":
            break
        v=await run(c,h,v,"attack")
    assert v["status"]=="return" and v["combat"]["status"]=="defeat"
    v=await run(c,h,v,"home")
    assert v["atHut"] and "patrol_track" in v["clues"]
    assert (await c.get(PATH,headers=h)).status_code==404
    monkeypatch.setattr(settings,"mire063_mode","on")
    assert (await post(c,h,v,"resume")).status_code==409
    async with ss() as db:
        char=await db.get(Character,id)
        assert char.hp==1 and char.status==CharacterStatus.IDLE
        char.narrative={**char.narrative,"recover_until":0}
        char.hp=90;char.stamina=60;char.status=CharacterStatus.IDLE
        await db.commit()
    v=await run(c,h,v,"resume")
    v=await run(c,h,v,"approach_bolotnik")
    v=await run(c,h,v,"fight")
    assert v["attempt"]==2 and "patrol_track" in v["clues"]


async def test_full_pack_keeps_entitlement_and_old_areas(isolated):
    c,ss=isolated
    id,h=await player(c,ss)
    async with ss() as db:
        char=await db.get(Character,id)
        state=story.initial()
        state.update(status="report",decision="burn",rewardStatus="earned",discovered=True,
                     defeated=[story.BOSS],clues=list(story.REQUIRED),episode="sluice")
        char.narrative={**char.narrative,story.KEY:state}
        for n in range(story.CARRY_LIMIT):
            db.add(Item(owner_char_id=id,hut_id=char.hut_id,category=ItemCategory.RESOURCE,
                        template_code=f"qa_capacity_{n}",quantity=1))
        await db.commit()
    v=await run(c,h,await get(c,h),"report")
    assert v["rewardStatus"]=="waiting" and v["readyForNext"]
    assert not (await items_by_code(ss,id))[story.TROPHY["code"]]
    async with ss() as db:
        for row in (await db.scalars(select(Item).where(Item.owner_char_id==id,Item.template_code.like("qa_capacity_%")))).all():
            await db.delete(row)
        await db.commit()
    v=await run(c,h,v,"claim")
    assert v["rewardStatus"]=="granted" and (await items_by_code(ss,id))[story.TROPHY["code"]]==1


async def test_production_gate_with_isolated_binding(isolated,monkeypatch):
    c,ss=isolated
    _,h=await player(c,ss)
    monkeypatch.setattr(settings,"app_env","production")
    # With valid production signing configuration, a development-only JWT
    # must be refused before live story admission. Without a signing key,
    # scope is unavailable and no API is exposed.
    monkeypatch.setattr(settings,"bot_token","")
    assert (await c.get(PATH,headers=h)).status_code==404
    monkeypatch.setattr(settings,"bot_token","123456:LOCAL_TEST_BOT")
    monkeypatch.setattr(settings,"enable_mire063_live",False)
    assert (await c.get(PATH,headers=h)).status_code==401
    import uuid
    from .test_package5_integration import _build_signed_init_data
    signed=_build_signed_init_data(uuid.uuid4().int%2**50,"QA isolated",settings.bot_token)
    r=await c.post("/auth/telegram",json={"init_data":signed});assert r.status_code==200
    authenticated={"Authorization":"Bearer "+r.json()["access_token"]}
    assert (await c.get(PATH,headers=authenticated)).status_code==404


@pytest.mark.parametrize("status,episode,at_hut,drain,decision,fragment,actions", [
    ("locked","alarm",True,False,None,"отчитайся",set()),
    ("available","alarm",True,False,None,"Расспроси",{"investigate"}),
    ("investigation","alarm",False,False,None,"осмотреть настил",{"follow","home"}),
    ("investigation","sluice",True,False,None,"Вернись к мёртвому шлюзу",{"resume"}),
    ("investigation","backwater",False,False,None,"поверженным Болотником",{"read_marks","listen_mavka","bypass_mavka","probe_silt","home"}),
    ("prepare","sluice",False,False,None,"начни бой",{"fight","home","cancel"}),
    ("prepare","sluice",False,True,None,"Новые схватки",{"home"}),
    ("combat","sluice",False,False,None,"намерением",set()),
    ("aftermath","backwater",False,False,None,"Продолжи",{"proceed","home"}),
    ("return","sluice",False,False,"burn","к Бориславу",{"home"}),
    ("return","sluice",False,False,None,"улики не потеряются",{"home"}),
    ("decision","sluice",False,False,None,"Реши судьбу",{"restore","burn"}),
    ("report","sluice",True,False,"burn","Расскажи Бориславу",{"report"}),
    ("pending","sluice",True,False,"burn","одно место",{"claim"}),
    ("complete","sluice",True,False,"burn","новая область пока не открыта",set()),
    ("available","alarm",True,True,None,"временно остановлены",set()),
])
async def test_display_goal_matches_server_actions(status, episode, at_hut, drain, decision, fragment, actions):
    from types import SimpleNamespace
    from app.models.game import CharacterGender

    char = SimpleNamespace(id="test-hero", narrative={}, gender=CharacterGender.MALE, hp=100,
                           max_hp=100, stamina=100, max_stamina=100)
    s = story.initial()
    s.update(status=status, episode=episode, atHut=at_hut, decision=decision,
             activeEnemy=story.BOSS, defeated=["bog_wraith"], discovered=True)
    view = mire_063.display(char,s,[],draining=drain)
    assert view["viewerId"] == "test-hero"
    assert fragment in view["objective"]
    assert {choice["id"] for choice in view["choices"]} == actions
    assert (view["status"] == "paused") == (status == "available" and drain)
    if status in {"pending","complete"}:
        assert view["epilogue"] == story.content()["decisions"][decision]["note"]
        assert view["decisionLabel"] == story.content()["decisions"][decision]["label"]


async def test_optional_knowledge_adds_a_line_not_a_gate(isolated):
    c,ss=isolated
    id,h=await player(c,ss)
    async with ss() as db:
        char=await db.get(Character,id)
        state=story.initial()
        state.update(status="investigation",episode="sluice",atHut=False,discovered=True,
                     clues=list(story.REQUIRED),defeated=["bog_wraith"],optional=["silt_path","ferryman_name"])
        char.status=CharacterStatus.EXPEDITION
        char.narrative={**char.narrative,story.KEY:state}
        await db.commit()
    v=await get(c,h)
    assert {choice["id"] for choice in v["choices"]} == {"prepare_boss","home","hail_keeper"}
    v=await run(c,h,v,"hail_keeper")
    assert "трижды стучали" in v["note"]
    assert not any(choice["id"]=="hail_keeper" for choice in v["choices"])
    assert "Еремей" in v["chronicle"][-1]
    v=await run(c,h,v,"prepare_boss")
    assert "проседает" in v["knowledge"]
    assert "fight" in {choice["id"] for choice in v["choices"]}


@pytest.mark.parametrize("decision,relation",[("restore","building"),("burn","protective"),("secret","discreet")])
async def test_each_outcome_persists_borislav_epilogue(isolated,decision,relation):
    c,ss=isolated
    id,h=await player(c,ss)
    async with ss() as db:
        char=await db.get(Character,id)
        state=story.initial()
        state.update(status="decision",episode="sluice",atHut=False,discovered=True,
                     rewardStatus="earned",clues=list(story.REQUIRED),defeated=[story.BOSS],
                     optional=["hidden_order"] if decision=="secret" else [])
        char.narrative={**char.narrative,story.KEY:state}
        await db.commit()
    v=await run(c,h,await get(c,h),decision)
    v=await run(c,h,v,"home")
    await run(c,h,v,"report")
    v=await get(c,h)
    chosen=story.content()["decisions"][decision]
    assert v["status"]=="complete" and v["decision"]==decision and v["communityStance"]==relation
    assert v["decisionLabel"]==chosen["label"] and v["epilogue"]==chosen["note"]
    assert v["chronicle"].count(chosen["chronicle"])==1
    assert (await items_by_code(ss,id))[story.TROPHY["code"]]==1
