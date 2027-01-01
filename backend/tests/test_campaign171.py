"""Campaign projection at actual route transitions; no second progression engine."""
from copy import deepcopy
from types import SimpleNamespace
import pytest

from app.domains.narrative.repository_030 import restore
from app.domains.narrative.story_engine_030 import PlayerNarrativeState
from app.domains.world import campaign171 as campaign, mire060, mire063, ridge067
from app.core.config import settings


@pytest.fixture(autouse=True)
def story_on(monkeypatch):
    monkeypatch.setattr(settings, "mire063_mode", "on")
    monkeypatch.setattr(campaign.floor172, "enabled",lambda:False)
    monkeypatch.setattr(campaign.grave173, "enabled",lambda:False)
    monkeypatch.setattr(campaign.floor174, "enabled",lambda:False)
    monkeypatch.setattr(campaign.memory175, "enabled",lambda:False)


def stage(**kw):
    base = dict(active_stage=8,chapter_completed=True,completed_stages=set(range(1,9)),
                server_flags={"first_night_survived"})
    return PlayerNarrativeState(player_id="test",**(base|kw))


def view(raw, st=None, **kw):
    st=st or stage()
    before = deepcopy(raw)
    result = campaign.project(raw,{"done":st.chapter_completed,**kw},st,
                             mire_scope="isolated",ridge_enabled=True)
    assert raw == before
    return result


def base():
    return {"road_count":1,mire060.KEY:{"state":"goal","clue":True,"outcome":"A_FULL"}}


def mire_finished(status="complete", reward="granted"):
    s=mire063.initial()
    s.update(status=status,rewardStatus=reward,episode="sluice",discovered=True,
             clues=[*mire063.REQUIRED],defeated=["bog_wraith",mire063.BOSS],
             atHut=True,decision="restore",readyForNext=True)
    return {**base(),mire063.KEY:s}


def test_new_character_and_prologue_cellar():
    st=stage(active_stage=1,chapter_completed=False,completed_stages=set(),server_flags=set())
    book=view({},st,stage=1,opening142=True)
    assert book["chapter"]["id"]=="hearth" and book["progress"]=={"done":0,"total":8}
    assert book["goal"]["target"]=="stove"
    assert not book["steps"] and not book["clues"] and not book["decisions"]
    assert "Гатейник" not in repr(book) and "Звонарь" not in repr(book)
    st=stage(active_stage=5,chapter_completed=False,completed_stages=set(range(1,5)),
             server_flags={"key_riddle_heard","cellar_key_found","hatch_unlocked"})
    book=view({},st,stage=5,action="first_weapon_crafted",label="Смастерить дубину",target="workbench",room="cellar_1")
    assert book["progress"]=={"done":4,"total":8}
    assert book["goal"]["target"]=="workbench"
    assert {p["name"] for p in book["characters"]}=={"Пропавший староста"}
    assert "Ключ старосты" in [a["title"] for a in book["clues"]]


@pytest.mark.parametrize("key,expected",[ (False,"Отыскать ключ старосты"), (True,"Вернуться с ключом") ])
def test_training_edge_goal_not_overwritten_by_enemy(key,expected):
    st=stage(active_stage=3,chapter_completed=False,completed_stages={1,2},server_flags={"key_riddle_heard"})
    book=view({"edge":{"key":key}},st,stage=3,edge={"enemy":45,"event":{"title":"Шишига"}})
    assert book["goal"]["action"]==expected
    assert book["goal"]["mapId"]=="overgrown_edge"


def test_first_route_and_intro_never_requires_repeat_training():
    book=view({})
    assert book["chapter"]["id"]=="mire"
    assert book["goal"]["id"]=="forest"
    assert book["goal"]["mapId"]=="REG_045_BLACKWOODS"
    assert book["progress"]=={"done":0,"total":8}
    raw={"road_count":1}
    book=view(raw)
    assert book["goal"]["kind"]=="elder" and book["goal"]["mapId"]=="shelter"
    raw[mire060.KEY]={"state":"prepare"}
    assert view(raw)["goal"]["id"]=="mire_legacy"
    raw[mire060.KEY]={"state":"debrief","outcome":"C_RETREAT"}
    assert view(raw)["goal"]["kind"]=="elder"
    raw=base()
    book=view(raw)
    assert book["goal"]["mapId"]=="swamp_gate"
    assert book["progress"]=={"done":3,"total":8}
    assert "Гатейник" not in repr(book)


def test_native_mire_progress_recovery_and_boss_disclosure():
    raw={**base(),mire063.KEY:mire063.initial()}
    s=raw[mire063.KEY]
    s.update(status="investigation",atHut=False,episode="backwater",clues=[mire060.CLUE_ID,"patrol_track"])
    book=view(raw)
    assert "Болот" in book["goal"]["action"] and book["progress"]["done"]==4
    s.update(episode="sluice",status="prepare",clues=[*mire063.REQUIRED],
             defeated=["bog_wraith"],discovered=True,activeEnemy=mire063.BOSS)
    book=view(raw)
    assert book["goal"]["id"]=="mire_resume" and book["progress"]["done"]==6
    assert "Гатейник" in [x["name"] for x in book["characters"]]
    assert "Еремей" not in repr(book) # no ferryman-name clue
    s.update(status="decision",defeated=["bog_wraith",mire063.BOSS],rewardStatus="earned")
    assert view(raw)["goal"]["action"]=="Решить судьбу переправы"
    s.update(status="report",atHut=True,decision="restore")
    report=view(raw)
    assert report["goal"]["id"]=="mire_report" and report["progress"]["done"]==7
    s.update(status="pending",rewardStatus="waiting",readyForNext=True)
    book=view(raw,recover=25)
    assert book["goal"]["id"]=="mire_claim" and "восстанови" in book["blocked"]


def test_native_ridge_progress_and_honest_available_end():
    raw=mire_finished()
    book=view(raw)
    assert book["chapter"]["id"]=="ridge" and book["goal"]["action"]=="Узнать о дальнем дозоре"
    assert book["progress"]=={"done":0,"total":8}
    s=ridge067.initial("restore")
    raw[ridge067.KEY]=s
    s.update(step="paused",checkpoint="witness",visited=["ascent","markers","witness"],clues=["mark_rune"])
    book=view(raw)
    assert book["goal"]["action"]==ridge067.GOALS["witness"]
    assert "Записка сигнальщика" not in repr(book)
    assert "Глухой Звонарь" not in repr(book)
    s.update(step="decision",bossDefeated=True,clues=[*ridge067.CLUES])
    assert view(raw)["progress"]["done"]==6
    s.update(step="report",choice="silent")
    assert view(raw)["goal"]["id"]=="ridge_report"
    s.update(step="complete",rewardGranted=True)
    book=view(raw)
    assert book["complete"] is True and book["goal"] is None
    assert book["progress"]=={"done":8,"total":8}
    assert "завершена" in book["recap"]
    assert "Отметить тропу без звона" in repr(book["decisions"])


def test_optional_trip_does_not_replace_main_objective_or_reveal_its_content():
    raw=mire_finished()
    before=view(raw)
    raw.update(edge={"road":True,"adventure164":{"event":"secret"}},room="cellar_1")
    book=view(raw,edge={"enemy":123,"event":{"title":"Тайна незнакомого колодца"}})
    assert book["goal"]==before["goal"]
    assert book["progress"]==before["progress"]
    assert "Тайна незнакомого колодца" not in repr(book)


def test_sparse_completed_archive_no_false_clues_and_no_replay():
    raw=mire_finished()
    raw[mire063.KEY].pop("clues")
    raw[ridge067.KEY]={"step":"complete","rewardGranted":True}
    book=view(raw)
    assert book["complete"] and book["goal"] is None and book["progress"]["done"]==8
    assert "подробностей" in book["recap"]
    assert "Записка сигнальщика" not in repr(book)
    assert not any(step["id"]=="3:marks" for step in book["steps"])


def test_legacy_prologue_admission_without_inventing_flags():
    raw={"onboarding_completed":True,"road_count":1}
    char=SimpleNamespace(id="old",narrative=raw,onboarding_step=5)
    before=deepcopy(raw)
    st=restore(char)
    assert "first_night_survived" not in st.server_flags
    assert "legacy_prologue_access171" in st.server_flags
    assert mire060.eligible(raw,st.server_flags)
    book=view(raw,st)
    assert book["goal"]["id"]=="mire_talk"
    assert not book["decisions"] and not book["clues"]
    assert len([r for r in book["steps"] if r["chapter"]==1])==1
    assert raw==before
    old_resident=SimpleNamespace(id="resident",narrative={"resident":True,"road_count":1},onboarding_step=5)
    state=restore(old_resident)
    assert mire060.eligible(old_resident.narrative,state.server_flags)
    assert campaign.project(old_resident.narrative,{"done":True},state)["goal"]["id"]=="mire_talk"
    unfinished=SimpleNamespace(id="new",narrative={"resident":True,"road_count":1},onboarding_step=0)
    assert not mire060.eligible(unfinished.narrative,restore(unfinished).server_flags)


def test_disabled_and_unknown_story_routes_are_not_fabricated():
    raw=base()
    book=campaign.project(raw,{"done":True},stage(),mire_scope=None)
    assert book["goal"] is None and not book["complete"] and "недоступно" in book["blocked"]
    # Partial save doesn't make a successful Mire report if only a failed retreat was stored.
    raw[mire060.KEY]={"state":"prepare","outcome":"C_RETREAT"}
    book=campaign.project(raw,{"done":True},stage())
    assert book["goal"]["mapId"]=="REG_045_ROTTEN_MIRE"
    assert book["progress"]["done"]==2


def test_pending_mire_receipt_does_not_replace_already_open_ridge_route():
    raw=mire_finished(status="pending",reward="waiting")
    assert view(raw)["goal"]["id"]=="mire_claim"
    raw[ridge067.KEY]=ridge067.initial("restore")
    raw[ridge067.KEY].update(step="markers",away=True,visited=["ascent","markers"])
    book=view(raw)
    assert book["chapter"]["id"]=="ridge" and book["goal"]["action"]==ridge067.GOALS["markers"]
    raw[ridge067.KEY].update(step="complete",away=False,rewardGranted=True)
    book=view(raw)
    assert not book["complete"] and book["goal"]["id"]=="mire_claim"


def test_modern_completed_resident_does_not_infer_missing_night_flag():
    raw={"version":"0.3.0","resident":True,"road_count":1,"narrative":{
        "chapter_completed":True,"active_stage":8,
        "completed_stages":list(range(1,9)),"server_flags":[]}}
    char=SimpleNamespace(id="modern",narrative=raw,onboarding_step=5)
    before=deepcopy(raw)
    st=restore(char)
    assert st.chapter_completed
    assert "legacy_prologue_access171" not in st.server_flags
    assert not mire060.eligible(raw,st.server_flags)
    book=view(raw,st)
    assert book["goal"] is None and not book["complete"] and "нет подтверждённого" in book["blocked"]
    assert raw==before


def test_recorded_020_migration_preserves_access_after_serialization():
    raw={"version":"0.3.0","resident":True,"road_count":1,"narrative":{
        "chapter_completed":True,"active_stage":8,
        "completed_stages":list(range(1,9)),"server_flags":[],
        "chronicle":[{"event":"MIGRATED_FROM_020","note":"Странник уже освоился в избе до Чёрного Мора."}]}}
    st=restore(SimpleNamespace(id="old",narrative=raw,onboarding_step=5))
    assert "first_night_survived" not in st.server_flags
    assert "legacy_prologue_access171" in st.server_flags
    assert mire060.eligible(raw,st.server_flags)


@pytest.mark.parametrize("old_choice",["restore","burn","secret"])
def test_floor172_follows_mire_only_after_real_report_and_preserves_receipt(old_choice, monkeypatch):
    from app.domains.world import floor172
    monkeypatch.setattr(floor172,"enabled",lambda:True)
    raw=mire_finished(status="pending",reward="waiting")
    raw[mire063.KEY]["decision"]=old_choice
    assert view(raw)["goal"]["id"]=="mire_claim"
    raw[mire063.KEY].update(status="complete",rewardStatus="granted")
    book=view(raw)
    assert book["chapter"]=={"id":"butchery","number":2,"title":"Под половицами"}
    assert book["goal"]["target"]=="elder"
    assert book["progress"]=={"done":0,"total":6}
    assert not any(row["id"].startswith("2-floor:") for row in book["steps"])
    assert "Запись в Мясницком погребе" not in repr(book)


def test_floor172_projection_is_personal_and_keeps_old_ridge_progress(monkeypatch):
    from app.domains.world import floor172
    monkeypatch.setattr(floor172,"enabled",lambda:True)
    raw=mire_finished()
    raw["floor172"]={"briefed":True}
    raw.update(room="cellar_1")
    floor_view=dict(enabled=True,open=True,eligible=True)
    first=view(raw,butchery172=floor_view)
    assert first["goal"]["id"]=="floor172_mark" and first["goal"]["target"]=="rune_door172"
    assert first["progress"]["done"]==1 # communal construction does not grant personal progress
    raw["floor172"]["marked"]=True
    assert view(raw,butchery172={**floor_view,"open":False})["goal"]["id"]=="floor172_unlock"
    assert view(raw,butchery172=floor_view)["goal"]["id"]=="floor172_enter"
    raw["floor172"]["visited"]=True
    raw["room"]="butchery_2"
    assert view(raw,butchery172=floor_view)["goal"]["target"]=="ledger172"
    raw["floor172"]["ledger"]=True
    assert view(raw,butchery172=floor_view)["goal"]["id"]=="floor172_decide"
    raw["floor172"]["decision"]="preserve"
    assert view(raw,butchery172=floor_view)["goal"]["target"]=="up2"
    raw["room"]="cellar_1"
    assert view(raw,butchery172=floor_view)["goal"]["target"]=="stairs"
    raw["room"]="izba"
    assert view(raw,butchery172=floor_view)["goal"]["id"]=="floor172_report"
    raw["floor172"]["reported"]=True
    book=view(raw,butchery172=floor_view)
    assert book["chapter"]["id"]=="ridge" and book["goal"]["id"]=="ridge"
    assert len([r for r in book["steps"] if r["id"].startswith("2-floor:")])==6
    # In-progress Ridge is never displaced by the new optional room.
    del raw["floor172"]
    raw[ridge067.KEY]=ridge067.initial("restore")
    raw[ridge067.KEY].update(step="markers",away=True,visited=["ascent","markers"])
    book=view(raw)
    assert book["chapter"]["id"]=="ridge" and book["goal"]["action"]==ridge067.GOALS["markers"]
    raw[ridge067.KEY].update(step="complete",away=False,rewardGranted=True)
    book=view(raw)
    assert book["chapter"]["id"]=="butchery" and not book["complete"]
    raw["floor172"]={k:True for k in ("briefed","marked","visited","ledger","reported")}
    raw["floor172"]["decision"]="share"
    assert view(raw)["complete"]


@pytest.mark.parametrize("decision,label",[
    ("preserve","Сохранить страницу нетронутой"),
    ("share","Сделать копию для общины"),
    ("question","Отметить несходящуюся дату")])
def test_floor172_facts_remain_private_and_visible_after_flag_disabled(decision,label):
    raw=mire_finished()
    raw["floor172"]={"briefed":True,"marked":True,"visited":True,"ledger":True,"decision":decision}
    # The fixture has disabled the flag. Existing facts remain truthful and
    # archived; no new goal or room access is projected.
    book=view(raw,butchery172={"enabled":False,"open":True,"eligible":True})
    assert book["chapter"]["id"]=="ridge"
    assert label in [d["text"] for d in book["decisions"]]
    assert campaign.floor172.LEDGER in [row["text"] for row in book["clues"]]
    assert len([r for r in book["steps"] if r["id"].startswith("2-floor:")])==5


def grave_prereq():
    raw=mire_finished()
    r=ridge067.initial('restore')
    r.update(step='complete',away=False,bossDefeated=True,choice='silent',rewardGranted=True)
    raw[ridge067.KEY]=r
    raw['floor172']={k:True for k in ('briefed','marked','visited','ledger','reported')}
    raw['floor172']['decision']='preserve'
    raw['room']='izba'
    return raw


@pytest.mark.parametrize('missing',['ridge_report','ridge_boss','floor_ledger','floor_report'])
def test_grave173_never_starts_before_both_personal_reports(missing,monkeypatch):
    monkeypatch.setattr(campaign.grave173,'enabled',lambda:True)
    monkeypatch.setattr(campaign.floor172,'enabled',lambda:True)
    raw=grave_prereq()
    if missing=='ridge_report': raw[ridge067.KEY]['rewardGranted']=False
    if missing=='ridge_boss': raw[ridge067.KEY]['bossDefeated']=False
    if missing=='floor_ledger': raw['floor172']['ledger']=False
    if missing=='floor_report': raw['floor172']['reported']=False
    assert not campaign.grave173.eligible(raw)
    book=view(raw)
    assert book['chapter']['id']!='graveyard'
    assert not any(s['chapter']==4 for s in book['steps'])
    assert 'Ермил' not in repr(book)


def test_grave173_automatically_replaces_completed_old_campaign_not_side_trip(monkeypatch):
    monkeypatch.setattr(campaign.grave173,'enabled',lambda:True)
    monkeypatch.setattr(campaign.floor172,'enabled',lambda:True)
    raw=grave_prereq()
    assert campaign.grave173.eligible(raw)
    book=view(raw)
    assert book['chapter']=={'id':'graveyard','number':4,'title':'Железо погоста'}
    assert not book['complete'] and book['goal']
    assert book['progress']['total']>=10 and book['progress']['done']==0
    assert 'Ермил' not in repr(book['clues'])
    # Personal completion and secret record do not change during an unrelated road.
    raw['edge']={'region':0,'solved':['some_event']}
    away=view(raw,edge={'area':'overgrown_edge'})
    assert away['goal']==book['goal'] and away['progress']==book['progress']
    del raw['edge']
    raw['room']='butchery_2'
    lower=view(raw)
    assert lower['goal']['target']=='up2' and lower['goal']['mapId']=='shelter'
    monkeypatch.setattr(campaign.grave173,'enabled',lambda:False)
    assert view(raw)['complete']

def smeltery_ready(ending="open"):
    raw=grave_prereq()
    raw[campaign.grave173.KEY]={"step":"complete","rewarded":True,"smelteryRight":True,
                                "ending":ending,"away":False,"completedStages":[f"s{i:02}" for i in range(1,13)]}
    return raw


@pytest.mark.parametrize("ending",["open","sealed","release"])
def test_smeltery_epilogue_starts_from_real_personal_right_not_shared_room(ending,monkeypatch):
    monkeypatch.setattr(campaign.floor174,"enabled",lambda:True)
    monkeypatch.setattr(campaign.grave173,"enabled",lambda:True)
    raw=smeltery_ready(ending)
    assert campaign.floor174.eligible(raw)
    book=view(raw,smeltery174={"enabled":True,"open":True,"restored":True})
    assert book["chapter"]["id"]=="smeltery" and book["progress"]=={"done":0,"total":11}
    assert book["goal"]["id"]=="floor174_brief" and book["goal"]["target"]=="elder"
    assert not book["complete"] and not any(c["title"]=="Незаконченный клинок" for c in book["clues"])
    # Shared unlock cannot substitute for personal completion of the prior story.
    raw[campaign.grave173.KEY]["smelteryRight"]=False
    book=view(raw,smeltery174={"enabled":True,"open":True,"restored":True})
    assert book["chapter"]["id"]!="smeltery"


def test_smeltery_goal_sequence_and_toggle_preserve_discovered_facts(monkeypatch):
    monkeypatch.setattr(campaign.floor174,"enabled",lambda:True)
    raw=smeltery_ready()
    state={}
    raw[campaign.floor174.KEY]=state
    def goal_at(room,id_,target):
        raw["room"]=room
        book=view(raw,smeltery174={"enabled":True,"open":False})
        assert (book["goal"]["id"], book["goal"]["target"])==(id_,target)
        return book
    goal_at("izba","floor174_brief","elder")
    state["briefed"]=True
    goal_at("cellar_1","floor174_down","rune_door172")
    goal_at("butchery_2","floor174_inspect","lower_hatch174")
    state["inspected"]=True
    goal_at("butchery_2","floor174_mark","lower_hatch174")
    state["marked"]=True
    goal_at("butchery_2","floor174_unlock","lower_hatch174")
    state.update(opened=True,visited=True)
    goal_at("smeltery_3","floor174_survey","forge174")
    state["surveyed"]=True
    goal_at("smeltery_3","floor174_restore","forge174")
    state["fired"]=True
    goal_at("smeltery_3","floor174_produce","forge174")
    state["produced"]=True
    goal_at("smeltery_3","floor174_clue","anvil174")
    state["clue"]=True
    book=goal_at("smeltery_3","floor174_decide","anvil174")
    assert any(c["text"]==campaign.floor174.CLUE for c in book["clues"])
    state["decision"]=next(iter(campaign.floor174.DECISIONS))
    goal_at("smeltery_3","floor174_up","up3")
    goal_at("izba","floor174_report","elder")
    off=view(raw,smeltery174={"enabled":False,"open":True})
    assert off["goal"] is None and not off["complete"] and off["progress"]["done"]==10
    state["reported"]=True
    result=view(raw,smeltery174={"enabled":True,"open":True})
    assert result["complete"] and result["goal"] is None and result["progress"]=={"done":11,"total":11}
    assert any("4-floor:" in step["id"] for step in result["steps"])

def memory_ready(decision="keep"):
    raw=smeltery_ready()
    raw["floor174"]={k:True for k in ("briefed","inspected","marked","opened","visited","surveyed","fired","produced","clue","reported")}
    raw["floor174"]["decision"]=decision
    return raw


@pytest.mark.parametrize("decision",["keep","share","question"])
def test_memory_personal_admission_and_no_previous_replay(decision,monkeypatch):
    monkeypatch.setattr(campaign.memory175,"enabled",lambda:True)
    monkeypatch.setattr(campaign.floor174,"enabled",lambda:True)
    raw=memory_ready(decision)
    assert campaign.memory175.eligible(raw)
    book=view(raw)
    assert book["chapter"]=={"id":"memory","number":5,"title":"Чужая память"}
    assert book["progress"]["done"]==0 and book["progress"]["total"]>=14
    assert book["goal"]["kind"]=="memory175"
    assert not book["complete"] and not any(x["chapter"]==5 for x in book["steps"])
    assert "relic" not in book
    known=deepcopy(raw)
    known[campaign.memory175.KEY]={**campaign.memory175.initial(raw),"clues":["blade_mark"],"step":"s05"}
    assert view(known)["relic"]["id"]=="unfinished_blade"
    raw["room"]="smeltery_3"
    assert view(raw)["goal"]["target"]=="up3"
    raw["room"]="butchery_2"
    assert view(raw)["goal"]["target"]=="up2"
    raw["room"]="cellar_1"
    assert view(raw)["goal"]["target"]=="stairs"
    raw["floor174"]["reported"]=False
    assert not campaign.memory175.eligible(raw)
    assert view(raw)["chapter"]["id"]!="memory"


def test_memory_room_routing_uses_existing_waypoints():
    from app.domains.world import memory175
    active={"id":"memory175_example","kind":"memory175","room":"smeltery_3","mapId":"shelter","where":"Старая плавильня","action":"Осмотреть клинок","why":"Улика"}
    for room,target in [("izba","hatch_stand"),("cellar_1","rune_door172"),("butchery_2","lower_hatch174")]:
        result=campaign._memory_goal({"room":room},{},active)
        assert result["kind"]=="floor174" and result["target"]==target
    assert campaign._memory_goal({"room":"smeltery_3"},{},active)==active
    field=dict(active,room="izba",mapId=memory175.REGION)
    assert campaign._memory_goal({"room":"smeltery_3"},{},field)["target"]=="up3"
    assert campaign._memory_goal({"room":"izba"},{},field)==field

@pytest.mark.parametrize("reaction",["trust","question","hide","investigate"])
def test_starosta_requires_own_completed_herbalist_report_and_preserves_flags(reaction,monkeypatch):
    from app.domains.world import starosta177, floor176, memory175
    monkeypatch.setattr(starosta177,"enabled",lambda:True)
    monkeypatch.setattr(floor176,"enabled",lambda:True)
    monkeypatch.setattr(memory175,"enabled",lambda:True)
    raw=memory_ready()
    raw[memory175.KEY]={**memory175.initial(raw),"step":"complete","rewarded":True,"herbalistRight":True,
                         "ending":"keep","completedStages":list(memory175.scenes()),
                         "clues":memory175.catalogue()["required_clues"]}
    raw[floor176.KEY]={k:True for k in floor176.FLAGS}|{"decision":reaction,"reported":False}
    assert not starosta177.eligible(raw)
    assert view(raw)["chapter"]["id"]=="herbalist"
    raw[floor176.KEY]["reported"]=True
    before=deepcopy(raw)
    book=view(raw)
    assert book["chapter"]=={"id":"starosta","number":6,"title":"Тот, кто запер двери"}
    assert book["goal"]["kind"]=="starosta177" and book["progress"]["done"]==0 and book["progress"]["total"]>=15
    assert raw==before and book["relic"]["id"]=="unfinished_blade"
    assert book["relic"]["decision"]=="keep"
    assert starosta177.KEY not in raw
    raw["room"]="herbalist_4"
    assert view(raw)["goal"]["target"]=="up4"


def test_starosta_path_all_rooms():
    from app.domains.world import starosta177
    active={"id":"starosta177_test","kind":"starosta177","room":"herbalist_4","mapId":"shelter","where":"Чулан","action":"Осмотреть","why":"Улика"}
    for room,target in [("izba","hatch_stand"),("cellar_1","rune_door172"),("butchery_2","lower_hatch174"),("smeltery_3","lower_hatch176")]:
        result=campaign._starosta_goal({"room":room},{},active)
        assert result["kind"]=="floor176" and result["target"]==target
    assert campaign._starosta_goal({"room":"herbalist_4"},{},active)==active
    field=dict(active,room="izba",mapId=starosta177.REGION)
    for room,target in [("herbalist_4","up4"),("smeltery_3","up3"),("butchery_2","up2"),("cellar_1","stairs")]:
        assert campaign._starosta_goal({"room":room},{},field)["target"]==target

@pytest.mark.parametrize("enabled,eligible,opened,finished,expected",[
    (True,True,False,True,"Осмотреть нижнюю печать"),
    (True,True,True,True,"Посетить капище"),
    (True,False,True,True,None),
    (False,True,True,True,None),
    (True,True,False,False,None),
])
def test_217_post_ix_known_destination_is_not_a_new_quest_or_debit(monkeypatch,enabled,eligible,opened,finished,expected):
    rune=campaign.rune193
    monkeypatch.setattr(rune,"enabled",lambda:True)
    raw={"leshy179":{"step":"complete","rewarded":True,"guardianVictory":True,
                      "encounterResolved":True,"runeInquiryRight":True,"ending":"protect"}}
    s=rune.initial(raw)
    if finished:
        rune.finish_fields(s,rune.endings()["custodian"])
    raw[rune.KEY]=s
    # Public fields supplied by existing floor194 admission, never an action.
    book=view(raw,sanctum194={"enabled":enabled,"eligible":eligible,"open":opened})
    assert book["chapter"]["id"]=="rune"
    assert book["complete"] is finished
    if expected:
        assert book["goal"] is None
        assert book["destination"]["action"]==expected
        assert book["destination"]["where"]=="Знахарский чулан"
        assert book["progress"]["done"]==book["progress"]["total"]
        assert s["futureKeyCredit"]=={"kind":"personal_verification","quantity":1,"used":False}
    else:
        assert "destination" not in book

def test_217_post_ix_destination_inside_does_not_send_player_back_through_open_gate(monkeypatch):
    rune=campaign.rune193
    monkeypatch.setattr(rune,"enabled",lambda:True)
    raw={"leshy179":{"step":"complete","rewarded":True,"guardianVictory":True,
                      "encounterResolved":True,"runeInquiryRight":True,"ending":"protect"}}
    s=rune.initial(raw)
    rune.finish_fields(s,rune.endings()["custodian"])
    raw[rune.KEY]=s
    f5={"enabled":True,"eligible":True,"open":True}
    assert view(raw,room="sanctum_5",sanctum194=f5)["destination"]["action"]=="Осмотреть каменный алтарь"
    raw["floor194AltarSeen"]=True
    assert view(raw,room="sanctum_5",sanctum194=f5)["destination"]["action"]=="Капище открыто"

    first=view(raw,room="sanctum_5",sanctum194=f5)
    assert "запечатана" in first["destination"]["text"]
    assert "войди из" not in first["recap"]
    outside=view(raw,room="izba",sanctum194=f5)
    assert outside["destination"]["action"]=="Перечитать запись у алтаря"
    assert outside["destination"]["where"]=="Знахарский чулан"
    assert "запечатана" in outside["destination"]["text"]
    locked=view(raw,room="izba",sanctum194={**f5,"open":False})
    assert locked["destination"]["action"]=="Осмотреть нижнюю печать"
    assert "ладоней" not in locked["destination"]["text"]
