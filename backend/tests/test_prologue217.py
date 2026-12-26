"""Directed prologue contract and actual signed isolated HTTP routes (SHR-DEV-217)."""
import json
import uuid
from pathlib import Path
import pytest
from app.core.config import settings
from app.domains.world import campaign171
from app.domains.narrative import voices_072
from .test_package5_integration import test_client, _build_signed_init_data

DATA=Path(__file__).resolve().parents[2]/"game_data"
BOT="123456:QA217_LOCAL_TEST"

async def auth(client, uid, name):
    r=await client.post("/auth/telegram",json={"init_data":_build_signed_init_data(uid,name,BOT)})
    assert r.status_code==200,r.text
    return {"Authorization":"Bearer "+r.json()["access_token"]},r.json()["snapshot"]["me"]

async def getstate(client, headers):
    r=await client.get("/v030/snapshot",headers=headers)
    assert r.status_code==200,r.text
    return r.json()

async def execute(client,headers,state,action,**kw):
    r=await client.post("/v030/command",headers=headers,json={"revision":state["revision"],"action":action,**kw})
    assert r.status_code==200,(action,r.status_code,r.text)
    return r.json()

@pytest.mark.parametrize("origin,stamina,craft",[
    ("hunter",5,0),("craftsman",0,1),("wanderer",10,0),
    ("herbalist",0,0),("rogue_guardsman",0,0),("fisherman",8,0)])
async def test_origin_actual_creation_and_replay(test_client,monkeypatch,origin,stamina,craft):
    client,_=test_client
    monkeypatch.setattr(settings,"app_env","development")
    monkeypatch.setattr(settings,"bot_token",BOT)
    uid=uuid.uuid4().int%2**48
    headers,old=await auth(client,uid,"Испытатель")
    state=await getstate(client,headers)
    body={"name":"Испытатель","origin":origin}
    updated=await execute(client,headers,state,"preset_m_wanderer_0",**body)
    _,new=await auth(client,uid,"Испытатель")
    assert updated["revision"]==state["revision"]+1
    assert new["appearance"]["origin"]==origin
    assert new["max_stamina"]-old["max_stamina"]==stamina
    assert new["max_hp"]==old["max_hp"]
    assert updated["heroMax217"]=={"hp":new["max_hp"],"energy":new["max_stamina"]}
    assert new["skills"]["crafting"]["level"]-old["skills"]["crafting"]["level"]==craft
    # Fresh roster only has crafting; other numeric origin keys must not be presented as applied.
    assert not set(("foraging","carry_weight","scout_speed_pct","chill_resist_pct","blunt_weapons","housekeeping"))&new["skills"].keys()
    replay=await execute(client,headers,state,"preset_m_wanderer_0",**body)
    assert replay["revision"]==updated["revision"]
    _,again=await auth(client,uid,"Испытатель")
    assert again["max_hp"]==new["max_hp"] and again["max_stamina"]==new["max_stamina"] and again["skills"]==new["skills"]

@pytest.mark.parametrize("preset,branch,watch",[
    ("preset_m_wanderer_0",0,"watch_note"),("preset_f_scout_0",1,"decline_note")])
async def test_prologue_natural_route_dawn_resume_and_known_note(test_client,monkeypatch,preset,branch,watch):
    client,_=test_client
    monkeypatch.setattr(settings,"app_env","development")
    monkeypatch.setattr(settings,"bot_token",BOT)
    monkeypatch.setattr(settings,"enable_voices072",True)
    uid=uuid.uuid4().int%2**48
    headers,_=await auth(client,uid,"Испытатель")
    st=await getstate(client,headers)
    st=await execute(client,headers,st,preset,name="Испытатель",origin="hunter")
    seen_nights=[];record=None
    for _ in range(60):
        st=await getstate(client,headers)
        if st["done"]:break
        if st.get("opening142"):action="approach_stove142"
        elif st.get("edge"):
            e=st["edge"]
            action="strike" if e.get("enemy") else "fight_shishiga_for_key" if e.get("event") else "home" if e.get("key") else "starosta_cart"
        elif st.get("dialogue"):
            if st.get("dialogueId142")=="prologue_wake":
                assert len(st["dialogue"]["choices"])==4
                action="who_are_you" if branch else "where_am_i"
            elif st.get("dialogueId142")=="node_stove_briefing":
                voices=(await client.get("/v072/voices",headers=headers))
                assert voices.status_code==200,voices.text
                v=voices.json(); note=next(s for s in v["scenes"] if s["id"]=="meet_borislav")
                assert note["status"]=="available" and "Я Борислав" not in note["text"]
                body={"revision":v["revision"],"sceneId":"meet_borislav","choiceId":watch,"operationId":str(uuid.uuid4())}
                response=await client.post("/v072/voices",json=body,headers=headers)
                assert response.status_code==200,response.text
                r=await client.post("/v072/voices",json=body,headers=headers)
                assert r.status_code==200 and not r.json()["applied"]
                st=await getstate(client,headers)
                assert st["voicesRead217"][0]["id"]=="meet_borislav"
                action="confirm_stove"
            elif st.get("dialogueId142")=="node_key_riddle":
                assert "опушку" in st["dialogue"]["text"].lower() and "трав" not in st["dialogue"]["text"].lower()
                action="search_key"
            elif st["stage"]==8:
                index=len(seen_nights)
                assert st["nightPhase217"]==("dawn" if index==2 else "night")
                assert st["campaign171"]["goal"]["action"]==("Встретить рассвет" if index==2 else "Ответить на ночную тревогу")
                action=st["dialogue"]["choices"][branch]["id"]
                if index==2:
                    headers,_=await auth(client,uid,"Испытатель")
                    again=await getstate(client,headers)
                    assert again["revision"]==st["revision"] and again["dialogue"]==st["dialogue"]
                    record=st
                seen_nights.append(action)
            else: action=st["dialogue"]["choices"][0]["id"]
        else:
            action=st["action"]
            if action=="first_night_survived":
                assert st["nightPhase217"]=="dawn" and st["label"]=="Проверить очаг на рассвете"
                assert st["campaign171"]["goal"]["action"]==st["label"]
                assert "Ночь позади" in st["campaign171"]["goal"]["why"]
                assert record
                assert len([e for e in st["journal"] if e["type"]=="FIRST_NIGHT"])==3
        next_state=await execute(client,headers,st,action)
        if record is st:
            replay=await execute(client,headers,st,action)
            assert replay["revision"]==next_state["revision"]
            assert len([e for e in replay["journal"] if e["type"]=="FIRST_NIGHT"])==3
    assert st["done"] and len(seen_nights)==3
    assert st["chronicleBook"]["voicesRead217"][0]["id"]=="meet_borislav"
    notes=[e["label"] for e in st["journal"] if e["type"]=="FIRST_NIGHT"]
    expected=[e["choices"][branch]["chronicle_entry"] for e in json.loads((DATA/"night.json").read_text())["events"]]
    assert notes==expected
    _,me=await auth(client,uid,"Испытатель")
    assert me["onboarding_step"]==5
    assert sum(i["template_code"]=="knotted_cudgel" for i in me["inventory"])==1
    assert all("травы" not in e for e in notes)


def test_restored_voice_choice_yields_only_known_note():
    initial=voices_072.saved({})
    assert voices_072.completed_notes217({})==[]
    state,_=voices_072.choose(initial,{"meet_borislav":True},0,"meet_borislav","decline_note",str(uuid.uuid4()))
    raw={voices_072.KEY:state}
    before=json.dumps(raw)
    projection=voices_072.completed_notes217(raw)
    assert projection==[{"id":"meet_borislav","title":"Записка дозора","choice":"Не браться за записку","response":"Хорошо. Это только для желающих."}]
    assert json.dumps(raw)==before

# Native auth keeps neighbors within this test but never reuses a prior test's hut.
from tests.test_package5_integration import fresh_hut_per_test
pytestmark = pytest.mark.usefixtures("fresh_hut_per_test")
