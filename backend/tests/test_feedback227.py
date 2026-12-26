"""QA052–057, exact authenticated entry points; no production tables."""
from copy import deepcopy
from types import SimpleNamespace
import pytest
from app.core.config import settings
from app.domains.world import adventure164 as adv, campaign171, saga, known227, life153
from app.domains.narrative import residents124
from app.models.game import Character
from .test_first_evening224 import enter, flags
from .test_prologue217 import auth, execute, getstate
from .test_package5_integration import test_client, fresh_hut_per_test
from .test_adventure164 import get_story, possible_paths, seed_trip, saved, follow, make, action_for
from .test_mire060 import ok, game_view, command, make_hero, items_by_code

pytestmark=pytest.mark.usefixtures("fresh_hut_per_test")

def test_known_facts_and_personal_visitors_are_not_arrival_guesses():
    raw={"road_flags":["FLAG_045_SAVED_MIRE_TRAVELER"]}
    assert known227.facts(raw)[0]["name"]=="Путник у гати" and not known227.residents(raw)
    raw["road_flags"].append("FLAG_045_R1A_CHN01_PATH_ALLY")
    assert "развилки" in known227.facts(raw)[0]["text"] and not known227.residents(raw)
    raw["fate"]={"complete":{known227.EREMEY:"END_045_01_ALLY"}}
    assert [r["id"] for r in known227.residents(raw)]==["eremey227"]
    raw["fate"]["complete"][known227.BETRAYAL]="END_045_09_SEVERED_TIES"
    raw["fate"]["actors227"]={known227.BETRAYAL:"eremey"}
    assert not known227.residents(raw)
    raw["fate"]["effects"]={"END_045_01_ALLY:ambush":{"kind":"ambush","amount":-.05,"scope":"REG_045_BLACKWOODS","until":None}}
    assert saga.bonus(raw,"REG_045_BLACKWOODS","ambush")==0
    raw["fate"]["actors227"][known227.BETRAYAL]="timofey"
    assert saga.bonus(raw,"REG_045_BLACKWOODS","ambush")==-.05
    assert [r["id"] for r in known227.residents(raw)]==["eremey227"]
    raw["fate"]["complete"][known227.DEMYAN]="END_045_07_WARDEN_OATH_FULFILLED"
    assert [r["id"] for r in known227.residents(raw)]==["eremey227"]
    raw["fate"]["complete"][known227.DEMYAN]="END_045_07_FAMILY_SAVED_DEBT_TAKEN"
    assert [r["id"] for r in known227.residents(raw)]==["eremey227","demyan227"]
    assert not known227.residents({})  # independent player
    before=deepcopy(raw)
    roster=residents124.view(raw)
    assert raw==before and all(not r["scene"]["choices"] for r in roster if r["id"].endswith("227"))


def test_saga_actor_bound_at_first_decision_not_recomputed_later():
    event=saga.scenes["EVT_045_R1E_CHN09_S1"]
    raw={"road_turn":3,"fate":{"complete":{known227.EREMEY:"END_045_01_ALLY"}}}
    assert "либо" not in saga.scene_description(raw,event)
    assert "Еремей" in saga.scene_description(raw,event)
    c=event["choices"][0]
    saga.apply(raw,event,c,c["outcomes"][0])
    assert raw["fate"]["actors227"][known227.BETRAYAL]=="eremey"
    raw["fate"]["complete"].pop(known227.EREMEY)
    assert raw["fate"]["actors227"][known227.BETRAYAL]=="eremey"


def test_investigation_no_future_or_unknown_mill_facts():
    data=known227.investigation({},[],[],[],None,[])
    assert not data["facts"] and not data["questions"]
    raw={"road_flags":["FLAG_045_R1E_CHN10_NAMES_COPIED"]}
    data=known227.investigation(raw,[],[],[],None,[])
    assert "мельнику" in data["facts"][0]["text"]
    assert len(data["questions"])==1
    assert "грамота" not in repr(data).lower()
    raw["road_flags"].append("FLAG_045_R1E_CHN10_S4_DONE")
    assert not known227.investigation(raw,[],[],[],None,[])["questions"]
    raw["road_flags"].extend(("FLAG_045_R1E_CHN10_CHARTER_DAMP","FLAG_045_R1B_CHN04_HYPOTHESIS_WARDEN","FLAG_045_IDOL_RIFT_TRUTH"))
    after=known227.investigation(raw,[],[],[],None,[])
    assert any("подмок" in row["text"] for row in after["facts"])
    assert any(row.get("kind")=="hypothesis" for row in after["facts"])
    assert any("не доказывает" in q for q in after["questions"])
    assert "ещё не доказана" in campaign171.WHY


def test_retry_schedule_irreversible_and_no_hidden_choice_leak(monkeypatch):
    monkeypatch.setattr(adv,"enabled",lambda:True)
    monkeypatch.setattr(adv,"encounter_roll",lambda *_:99)
    story=adv.catalogue()["ADV_164_11_AXE"]
    raw={"road_count":8,"journeys":4,adv.STATE:{story["id"]:dict(firstSeenAt=1,endings=["END_164_11_S"],lastEnding="END_164_11_S",lastTurn=1)}}
    edge={adv.MARK:True,"solved":1}
    char=SimpleNamespace(narrative=raw)
    assert not adv.offer(char,raw,edge,story["region"])
    raw["journeys"]=7
    assert adv.offer(char,raw,edge,story["region"])==story
    savedrow=adv.progress(raw,story["id"])
    savedrow.update(rewarded=True,lastFlags227=["FLAG_KNOWN"],lastDecisions=[{"choice":"прошлая"}])
    adv.open_scene(char,raw,edge,story["region"],adv.OPEN+story["id"])
    assert savedrow["rewarded"] and savedrow["retries227"]==1
    assert savedrow["attempts227"][0]["flags"]==["FLAG_KNOWN"]
    assert savedrow["flags"]==[]
    assert "Знакомое место" in adv.present(char,edge,adv.current(raw,edge,story["region"]))[0]["description"]
    for end in ("END_164_11_J","END_164_11_D","END_164_05_FREE","END_164_12_G"):
        assert not adv.retryable227({"lastEnding":end,"endings":[end]})
    assert not adv.retryable227({"lastEnding":"END_164_11_S","endings":["END_164_11_S"],"retries227":2})
    assert not adv.retryable227({"lastEnding":"END_164_11_S","endings":["END_164_11_S","END_164_11_D"]})


@pytest.mark.parametrize("origin,maximum,enabled",[("wanderer",110,True),("craftsman",100,True),("wanderer",110,False)])
async def test_actual_energy_quest_and_key_max_is_same_transaction(test_client,monkeypatch,origin,maximum,enabled):
    client,sessions=test_client
    # Native creation + tutorial. Use flag-off origin variant too (same legacy bonus).
    flags(monkeypatch)
    if enabled:
        uid,h,me,st=await enter(client,monkeypatch,"preset_m_wanderer_0",origin)
    else:
        import uuid
        monkeypatch.setattr(settings,"enable_origin222",False)
        uid=uuid.uuid4().int%2**48
        h,me=await auth(client,uid,"Испытатель")
        st=await getstate(client,h)
        st=await execute(client,h,st,"intro224_seen")
        st=await execute(client,h,st,"preset_m_wanderer_0",name="Испытатель",origin=origin)
    def pair(s):
        v=s["selfVitals"]
        assert s["heroMax217"]["energy"]==v["max_stamina"]==maximum
        assert 0<=v["stamina"]<=maximum
        if s.get("edge"):
            assert s["edge"]["energy"]==v["stamina"]
    pair(st)
    for action in ("approach_stove142","where_am_i","go_stove","confirm_stove","stove_inspected","tinder_collected","firewood_collected","stove_lit","search_key","depart","starosta_cart","fight_shishiga_for_key"):
        st=await execute(client,h,st,action)
        pair(st)
    for _ in range(12):
        if not st["edge"].get("enemy"):break
        st=await execute(client,h,st,"strike")
        pair(st)
        second_h,again=await auth(client,uid,"Испытатель")
        assert again["max_stamina"]==maximum
        pair(await getstate(client,second_h))
    assert st["edge"]["key"]
    st=await execute(client,h,st,"home")
    pair(st)
    _,new=await auth(client,uid,"Испытатель")
    assert new["max_stamina"]==maximum


async def test_real_native_failed_story_repeat_claims_remain_used(test_client,monkeypatch):
    client,sessions=test_client
    monkeypatch.setattr(settings,"enable_adventure164",True)
    monkeypatch.setattr(settings,"five_sparks153_enabled",True)
    monkeypatch.setattr(adv,"encounter_roll",lambda *_:99)
    story=get_story("ADV_164_11_AXE")
    target=lambda _,c:c.get("ending_id")=="END_164_11_S"
    path=next(possible_paths(story,target))
    hero,h,st=await make(client,sessions,story,open_scene=True)
    st=await follow(client,h,st,story,path)
    if st.get("edge"):
        st=await ok(client,h,st,"home")
    first=await saved(sessions,hero)
    assert adv.progress(first,story["id"])["rewarded"]
    assert adv.retryable227(adv.progress(first,story["id"]))
    # Directed test: seed elapsed journeys + a solved native road only, never
    # the repeat offer or an ending. Real next open/choices settle via API.
    await seed_trip(sessions,hero,story,open_scene=False,preserve=True)
    async with sessions() as db:
        char=await db.get(Character,hero)
        raw=deepcopy(char.narrative)
        raw["journeys"]=adv.progress(raw,story["id"])["lastTurn"]+6
        char.narrative=raw
        await db.commit()
    st=await game_view(client,h)
    assert st["edge"]["adventureOffer164"]["id"]==adv.OPEN+story["id"]
    st=await ok(client,h,st,adv.OPEN+story["id"])
    assert "Знакомое место" in st["edge"]["event"]["description"]
    assert "unavailable" not in repr(st["edge"]["event"])
    st=await follow(client,h,st,story,path)
    next_raw=await saved(sessions,hero)
    p=adv.progress(next_raw,story["id"])
    assert p["rewarded"] and p["retries227"]==1 and p["endings"]==["END_164_11_S"]
    assert len(p["attempts227"])==1 and p["attempts227"][0]["decisions"]

async def test_native_accepted_ally_after_saga_arrives_and_survives_reload(test_client,monkeypatch):
    client,sessions=test_client
    monkeypatch.setattr(settings,"enable_adventure164",True)
    monkeypatch.setattr(settings,"five_sparks153_enabled",True)
    story=get_story("ADV_164_11_AXE")
    hero,h,st=await make(client,sessions,story,open_scene=False)
    final="EVT_045_R1A_CHN01_S6"
    async with sessions() as db:
        char=await db.get(Character,hero)
        raw=deepcopy(char.narrative)
        raw["road_flags"]=["FLAG_045_SAVED_MIRE_TRAVELER","FLAG_045_R1A_CHN01_S5_DONE","FLAG_045_R1A_CHN01_PATH_ALLY"]
        raw["fate"]={"progress":{known227.EREMEY:[5,0]}}
        raw["edge"].update(encounter=final,visited=[final],foe=0)
        char.narrative=raw
        await db.commit()
    st=await game_view(client,h)
    assert st["edge"]["event"]["id"]==final
    assert {c["id"] for c in st["edge"]["event"]["choices"]}=={"c1"}
    st=await ok(client,h,st,"c1")
    assert adv.STATE not in await saved(sessions,hero) # no fake road story
    assert not st.get("residents124") # currently away
    st=await ok(client,h,st,"home")
    assert any(r["id"]=="eremey227" for r in st["residents124"])
    old=st["revision"]
    st=await game_view(client,h)
    assert st["revision"]==old
    assert any(r["id"]=="eremey227" for r in st["residents124"])
    assert any(r["name"]=="Ходок Еремей" for r in st["campaign171"]["investigation227"]["characters"])
    assert (await command(client,h,st["revision"],"resident124:eremey227:home:reward")).status_code==409
