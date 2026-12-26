"""QA028: the prologue key is earned by a real choice, not a return counter."""
import uuid
from sqlalchemy import select
from app.core.config import settings
from app.models.game import Character
from .test_prologue217 import auth, getstate, execute, test_client, BOT
import pytest


async def to_edge(client, monkeypatch):
    monkeypatch.setattr(settings, "app_env", "development")
    monkeypatch.setattr(settings, "bot_token", BOT)
    uid=uuid.uuid4().int%2**48
    headers,me=await auth(client,uid,"Испытатель")
    state=await getstate(client,headers)
    state=await execute(client,headers,state,"preset_f_scout_0",name="Испытатель",origin="hunter")
    for action in ["approach_stove142","where_am_i","go_stove","confirm_stove","stove_inspected",
                   "tinder_collected","firewood_collected","stove_lit","search_key"]:
        state=await execute(client,headers,state,action)
    assert state["action"]=="depart" and state["stage"]==3
    return uid,headers,me,state

async def assert_retry(client,headers,state):
    assert state["action"]=="depart" and state["stage"]==3 and not state["edge"]
    assert "Ключ старосты ещё не найден." in state["receipt"]
    assert "межевого камня" in state["campaign171"]["goal"]["why"]
    # Forged hatch preparation cannot grant the missing key.
    r=await client.post("/v030/command",json={"revision":state["revision"],"action":"cellar_key_found"},headers=headers)
    assert r.status_code==409
    assert (await getstate(client,headers))["revision"]==state["revision"]

@pytest.mark.parametrize("exit_mode",["retreat","defeat","home_in_combat","distract"])
async def test_key_not_given_by_exit_or_repeat_visits(test_client,monkeypatch,exit_mode):
    client,sessions=test_client
    uid,headers,me,state=await to_edge(client,monkeypatch)
    state=await execute(client,headers,state,"depart")
    state=await execute(client,headers,state,"starosta_cart")
    if exit_mode=="distract":
        state=await execute(client,headers,state,"distract_shishiga_and_search")
    else:
        state=await execute(client,headers,state,"fight_shishiga_for_key")
        assert state["edge"]["enemy"]==45
        if exit_mode=="defeat":
            # Isolated fixture: the wounded character receives the real server
            # counterattack; no narrative flags/transitions or outcome injected.
            async with sessions() as db:
                hero=await db.scalar(select(Character).where(Character.id==uuid.UUID(me["id"])))
                hero.hp=8
                await db.commit()
            state=await execute(client,headers,state,"strike")
            assert state["edge"]["shishigaOutcome143"]=="escape"
            assert state["edge"]["hp"]==1 and not state["edge"]["enemy"]
        elif exit_mode=="retreat":
            state=await execute(client,headers,state,"strike")
            assert state["edge"]["enemy"]>0
            state=await execute(client,headers,state,"retreat")
            assert state["edge"]["shishigaOutcome143"]=="retreat"
        elif exit_mode=="home_in_combat":
            assert state["edge"]["enemy"]>0
    assert state["edge"]["key"] is False
    headers,_=await auth(client,uid,"Испытатель")
    restored=await getstate(client,headers)
    assert restored["revision"]==state["revision"] and not restored["edge"]["key"]
    home=await execute(client,headers,state,"home")
    await assert_retry(client,headers,home)
    replay=await execute(client,headers,state,"home")
    assert replay["revision"]==home["revision"] and replay["receipt"]==home["receipt"]
    # Prior bug also granted the key on any second visited-place return,
    # even without a key-bearing choice. Repeat against that exact path.
    next_state=await execute(client,headers,home,"depart")
    next_state=await execute(client,headers,next_state,"fallen_birch")
    assert not next_state["edge"]["key"]
    home2=await execute(client,headers,next_state,"home")
    await assert_retry(client,headers,home2)
    # A legitimate fallback remains available every visit; choices in the
    # stone event itself (not an automatic home action) acquire the key.
    next_state=await execute(client,headers,home2,"depart")
    next_state=await execute(client,headers,next_state,"boundary_stone")
    assert not next_state["edge"]["key"]
    option="clear_moss_around_base" if exit_mode in {"retreat","distract"} else "trace_runes_quietly"
    next_state=await execute(client,headers,next_state,option)
    assert next_state["edge"]["key"] and "ключ старосты" in next_state["edge"]["notice"].lower()
    assert next_state["campaign171"]["goal"]["target"]=="home"
    home3=await execute(client,headers,next_state,"home")
    assert home3["action"]=="cellar_key_found" and "Ключ старосты принесён" in home3["receipt"]
    headers,updated=await auth(client,uid,"Испытатель")
    assert not any(i["template_code"]=="starosta_key" for i in updated["inventory"])
    acquired=await execute(client,headers,home3,"cellar_key_found")
    assert acquired["items"]["Ключ"]==1
    duplicate=await execute(client,headers,home3,"cellar_key_found")
    assert duplicate["revision"]==acquired["revision"] and duplicate["items"]["Ключ"]==1
    unlocked=await execute(client,headers,acquired,"hatch_unlocked")
    assert "Ключ" not in unlocked["items"]


@pytest.mark.parametrize("choice",["fight_shishiga_for_key","snatch_key_and_slip"])
async def test_key_acquired_by_real_cart_outcome(test_client,monkeypatch,choice):
    client,_=test_client
    uid,headers,me,state=await to_edge(client,monkeypatch)
    state=await execute(client,headers,state,"depart")
    state=await execute(client,headers,state,"starosta_cart")
    assert not state["edge"]["key"]
    state=await execute(client,headers,state,choice)
    if choice=="fight_shishiga_for_key":
        assert not state["edge"]["key"]
        for _ in range(10):
            if not state["edge"]["enemy"]:break
            state=await execute(client,headers,state,"strike")
        assert state["edge"]["shishigaOutcome143"]=="victory"
    assert state["edge"]["key"] and "ключ старосты" in state["edge"]["notice"].lower()
    headers,_=await auth(client,uid,"Испытатель")
    restored=await getstate(client,headers)
    assert restored["edge"]["key"]
    home=await execute(client,headers,restored,"home")
    assert home["action"]=="cellar_key_found" and "Других находок:" in home["receipt"]
    replay=await execute(client,headers,restored,"home")
    assert replay["revision"]==home["revision"] and replay["receipt"]==home["receipt"]


async def test_historical_key_flag_keeps_progress(test_client,monkeypatch):
    client,sessions=test_client
    uid,headers,me,state=await to_edge(client,monkeypatch)
    # Exact old representation of a key granted by 217 before any 218 code;
    # no rewriting, revalidation or confiscation of already awarded story facts.
    async with sessions() as db:
        hero=await db.scalar(select(Character).where(Character.id==uuid.UUID(me["id"])))
        hero.narrative={**hero.narrative,"key":True,"visits":2}
        await db.commit()
    state=await getstate(client,headers)
    assert state["action"]=="cellar_key_found"
    st=await execute(client,headers,state,"cellar_key_found")
    assert st["items"]["Ключ"]==1
    unlock=await execute(client,headers,st,"hatch_unlocked")
    assert "Ключ" not in unlock["items"]

# Native auth keeps neighbors within this test but never reuses a prior test's hut.
from tests.test_package5_integration import fresh_hut_per_test
pytestmark = pytest.mark.usefixtures("fresh_hut_per_test")
