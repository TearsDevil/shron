"""QA029: new text is neutral/consistent, historic recorded text stays literal."""
from pathlib import Path
import json
import uuid
from copy import deepcopy
import pytest
from app.core.config import settings
from app.models.game import Character, CharacterGender
from app.domains.world import decision_receipt163
from .test_prologue217 import auth, getstate, execute, BOT
from .test_package5_integration import test_client

ROOT = Path(__file__).resolve().parents[2]
ORIGINS = ("hunter", "craftsman", "wanderer", "herbalist", "rogue_guardsman", "fisherman")

@pytest.mark.parametrize("origin", ORIGINS)
@pytest.mark.parametrize("preset,gender",[
    ("preset_m_wanderer_0", CharacterGender.MALE),
    ("preset_f_scout_0", CharacterGender.FEMALE),
])
async def test_gender_origin_actual_signed_creation(test_client,monkeypatch,origin,preset,gender):
    client,sessions=test_client
    monkeypatch.setattr(settings,"app_env","development")
    monkeypatch.setattr(settings,"bot_token",BOT)
    uid=uuid.uuid4().int%2**48
    headers,old=await auth(client,uid,"Ива")
    state=await getstate(client,headers)
    body={"name":"Ива","origin":origin}
    updated=await execute(client,headers,state,preset,**body)
    _,new=await auth(client,uid,"Ива")
    assert updated["revision"]==state["revision"]+1
    assert new["appearance"]["origin"]==origin
    async with sessions() as db:
        char=await db.get(Character,uuid.UUID(new["id"]))
        assert char.gender==gender
        # Simulate one legacy literal entry, as stored by older clients. No
        # editorial migration, normalization or gender rewriting is permitted.
        historical={"ts":"historic_before_219","text":"Нашёл старый ключ у дороги."}
        char.biography_log=[*char.biography_log,historical]
        await db.commit()
    replay=await execute(client,headers,state,preset,**body)
    assert replay["revision"]==updated["revision"]
    _,again=await auth(client,uid,"Ива")
    assert new["skills"]==again["skills"] and new["max_hp"]==again["max_hp"]
    assert new["max_stamina"]==again["max_stamina"]
    async with sessions() as db:
        char=await db.get(Character,uuid.UUID(new["id"]))
        assert historical in char.biography_log and char.biography_log.count(historical)==1

def test_all_origin_names_and_prologue_choice_are_neutral():
    creation=(ROOT/"frontend/src/ui/HeroCreation.tsx").read_text()
    for origin,label in zip(ORIGINS,["Охотница","Ремесленница","Странница","Травница","Беглая дружинница","Рыбачка"]):
        assert f'{origin}:"{label}"' in creation
    assert "ты когда-то вывел" not in creation
    assert "удалось вывести соседского ребёнка" in creation
    prologue=json.loads((ROOT/"game_data/prologue_030.json").read_text())
    node=prologue["elder_borislav"]["dialogue_nodes"]["node_first_expedition_briefing"]
    ready=node["choices"][0]
    assert ready["id"]=="ready_night" and ready["label"]=="Можно начинать сборы"
    assert ready["trust_delta"]==1 and ready["consequence_flag"]=="expedition_accepted" and ready["next_node"] is None
    assert 'Можно начинать сборы' in (ROOT/"frontend/src/ui/tutorialReplay211aModel.ts").read_text()

def test_literary_ending_templates_keep_facts_without_player_gender():
    ferryman=json.loads((ROOT/"game_data/pilots/ferryman_209.json").read_text())
    entry=next(r for r in ferryman["endings"] if r["id"]=="END_209_22")
    assert "Клинок оставлен ради берега" in entry["chronicle"] and "пустоты" in entry["chronicle"]
    wolf=json.loads((ROOT/"game_data/pilots/wolfskins_201.json").read_text())
    assert next(r for r in wolf["endings"] if r["id"]=="END_WOUNDED_FREE")["description"]=="Ты на свободе, но с раной; изъятые вещи остались внутри."
    assert all("ты остался жив" not in (e.get("description") or "").lower() for e in wolf["endings"])
