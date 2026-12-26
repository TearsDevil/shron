"""Directed causal facts and native dialogue acceptance for 215; never live data."""
from copy import deepcopy
from types import SimpleNamespace
import pytest

from app.core.config import settings
from app.domains.narrative import npc_reactions215 as n, residents124
from app.domains.world import felix212, relic209, fate201
from .test_fate203_recovery_transport import local_recovery, actor, state, call, command, choose, sid


@pytest.fixture(autouse=True)
def candidate(monkeypatch):
    for name in ("enable_fate201","enable_fate209","enable_fate212","enable_fate213",
                 "enable_fate210_last_ferry","five_sparks153_enabled"):
        monkeypatch.setattr(settings,name,True)


def fact_run(story,**kw):
    return {"story":story,**kw}


def test_bounded_read_model_precise_old_archives_and_replay():
    raw={};before={"flags":["prior_wolf_companion_saved"],"metrics":{"rescued":["unknown"]},"story":n.FERRY}
    run=fact_run(n.WOLF,flags=["marena_safe","companion_saved"],metrics={"rescued":["marena"]},
                 decisions=[{"stageId":"S04","choiceId":"C04_C"}])
    archive=fact_run(n.FUNERAL,ending="END_212_F_JUSTICE",flags=["funeral_buried"])
    state={"run":before,"archives":{n.FUNERAL:archive}};snapshot=deepcopy(state)
    n.record_tales(raw,state,run);saved=deepcopy(raw)
    assert n.saved(raw)=={"wolf_marena","wolf_companion","wolf_onisim_threat","funeral_justice","funeral_buried"}
    n.record_tales(raw,state,run);assert raw==saved and state==snapshot
    assert n.tale_text(raw,run,{"speaker":"Марена"})
    assert not n.tale_text(raw,run,{"speaker":"Гордей"})
    assert "грозил выдать" in n.tale_text(raw,run,{"speaker":"Онисим"})
    assert "Из Погоста дошли вести" in n.resident_text(raw,"velta") or "Из Погоста принесли слух" in n.resident_text(raw,"velta")
    assert n.saved({n.KEY:{"version":1,"facts":["wolf_marena","arbitrary",None]}})=={"wolf_marena"}
    assert n.saved({n.KEY:{"version":999,"facts":["wolf_marena"]}})==set()


def test_hidden_future_facts_never_exposed():
    raw={}
    run=fact_run(n.MAP,flags=["scribe_battle_available213","scribe_request213","scribe_victory213","map_captured"],
                 choices=[{"id":"hypothetical"}],metrics={"rescued":[]})
    assert not n.run_facts(run) and not n.resident_text(raw,"elder")
    assert not n.tale_text(raw,run,{"speaker":"Старый Писарь"})
    # A hypothetical choice or stale base rescue flag isn't an observed rescue.
    assert "wolf_marena" not in n.run_facts(fact_run(n.WOLF,flags=["marena_safe"]))
    assert not n.tale_text(raw,fact_run(n.WOLF,flags=["prior_wolf_companion_saved"]),{"speaker":"Марена"})
    n.record_tales(raw,{},run);assert raw=={}


def test_scribe_actual_result_only_and_witness_attribution():
    raw={}
    win=fact_run(n.MAP,scribeWin213={"battle":"scribe213","startRevision":10,"wonRevision":20},
                 scribe213Result={"foe":"scribe213","status":"victory","enemyHp":0,"startRevision":10,"revision":9})
    assert n.run_facts(win)=={"scribe_won"}
    n.record_tales(raw,{},win);assert not n.resident_text(raw,"elder") # no witness
    win["scribe213"]={"felixOutcome":"help"};n.record_tales(raw,{},win)
    assert "говорят" in n.resident_text(raw,"elder")
    assert not n.tale_text(raw,win,{"speaker":"Старый Писарь"})
    assert n.tale_text(raw,win,{"speaker":"Феликс"})
    bad=deepcopy(win);bad["scribe213Result"]["enemyHp"]=1
    assert not n.run_facts(bad)
    bad=deepcopy(win);bad["scribeWin213"]["wonRevision"]=10
    assert not n.run_facts(bad)


def test_felix_living_memory_death_and_no_revive():
    raw={};scene={"id":"felix212_pole"};run=fact_run(n.FUNERAL)
    assert not n.road_text(raw,scene)
    felix212.apply_raw(raw,["felix_saved:one"]);assert "Благодаря тебе мне уже доводилось выбраться из беды" in n.road_text(raw,scene)
    felix212.apply_raw(raw,["felix_betrayed:two"]);assert "побывать в чужих руках по твоей воле" in n.road_text(raw,scene)
    assert "Благодаря тебе мне уже доводилось выбраться из беды" not in n.road_text(raw,scene)
    felix212.apply_raw(raw,["felix_dead:three"]);before=deepcopy(raw)
    assert not n.road_text(raw,scene) and not n.road_text(raw,{**scene,"ghost":True})
    assert not n.tale_text(raw,run,{"speaker":"Феликс"}) and raw==before
    felix212.apply_raw(raw,["felix_saved:future"]);assert raw==before


def test_custody_oath_and_actual_curse_expiry():
    raw={}
    run=fact_run(n.WOLF,custody={"item":{"state":"left","holder":"stockade"},"item2":{"state":"returned","holder":"stockade"}})
    n.record_tales(raw,{},run);assert {"custody_stockade_left","custody_stockade_returned"}<=n.saved(raw)
    assert "описи" in n.tale_text(raw,run,{"speaker":"Твердята"})
    assert not n.resident_text(raw,"elder") # not public
    oath=fact_run(n.FERRY,flags=["ferry_oath_cleared209"],decisions=[{"stageId":"S21","choiceId":"V3_S21_4"}])
    assert "ferry_oath_cleared" not in n.run_facts(oath)
    oath["metrics"]={"cures":["dead_grip"]};assert "ferry_oath_cleared" in n.run_facts(oath)
    n.record_tales(raw,{},oath)
    raw["ferry209Oath"]=True
    assert "обет" in n.tale_text(raw,oath,{"speaker":"Ерофей"})
    assert "кисть" in n.resident_text(raw,"elder")
    raw.pop("ferry209Oath")
    assert "развязали" in n.tale_text(raw,oath,{"speaker":"Ерофей"})
    raw["fate201Conditions"]={"step":4,"curses":{"cold_blood":{"until_step":5,"until_at":1000}}}
    assert "visible_cold_blood" in n.visible_facts(raw,now=999)
    assert "visible_cold_blood" not in n.visible_facts(raw,now=1000)
    raw["sparks153"]={"sparks":0};assert not n.resident_text(raw,"elder") and not n.tale_text(raw,oath,{"speaker":"Ерофей"})


def test_same_dialogue_choices_unchanged_gate_and_catalogue(monkeypatch):
    raw={};base=residents124.view(raw)
    n.record_tales(raw,{},fact_run(n.FUNERAL,ending="END_212_F_JUSTICE"))
    projected=residents124.view(raw)
    assert base[0]["scene"]["choices"]==projected[0]["scene"]["choices"]
    assert projected[0]["scene"]["text"]!=base[0]["scene"]["text"]
    assert "дошли вести" in projected[0]["scene"]["text"]
    stable=deepcopy(raw);assert residents124.view(raw)==projected and raw==stable
    monkeypatch.setattr(settings,"enable_fate212",False);assert residents124.view(raw)==base
    monkeypatch.setattr(settings,"enable_fate201",False);assert residents124.view(raw)==base
    all_lines=[row for local in n.DIRECT.values() for rows in local.values() for row in rows]+list(n.FELIX)+[row for rows in n.RESIDENT.values() for row in rows]
    assert len(all_lines)>=30 and len({row[1] for row in all_lines})==len(all_lines)


@pytest.mark.asyncio
async def test_real_native_rescue_changes_same_later_dialogue_not_unselected_choice(local_recovery):
    client,ss=local_recovery
    out=[]
    for save in (True,False):
        cid,h=await actor(client,ss)
        v=await call(client,h,"/v201/tale")
        v,_=await command(client,h,v,"start")
        v,_=await choose(client,h,v,"CP01_A")
        assert sid(v)=="P02" and "твоя помощь уберегла меня" not in v["stage"]["description"]
        v,_=await choose(client,h,v,"CP02_A" if save else "CP02_E")
        if sid(v)=="P03":
            v,_=await choose(client,h,v,"CP03_D")
        v,body=await choose(client,h,v,"CP04_D")
        assert sid(v)=="N08" and ("твоя помощь уберегла меня" in v["stage"]["description"]) is save
        stored=await state(ss,cid);assert ("wolf_marena" in n.saved(stored["raw"])) is save
        assert await call(client,h,"/v201/tale/choice",body)==v
        assert await call(client,h,"/v201/tale")==v and await state(ss,cid)==stored
        out.append(v["stage"]["description"])
    assert out[0]!=out[1]


def test_relic_requires_actual_worn_available_instance_and_debt_private():
    import uuid
    char=SimpleNamespace(id=uuid.uuid4(),hut_id=uuid.uuid4(),narrative={})
    oar=relic209.new_item(char)
    char.narrative[relic209.DEBT]={"itemId":str(oar.id),"status":"owed","story":n.FERRY,"claim":relic209.LEDGER}
    scene={"speaker":"Мирон"};run=fact_run(n.FERRY)
    assert not n.tale_text(char.narrative,run,scene,char=char,items=[oar])
    oar.equipped_slot="MAIN_HAND"
    assert "Узнаю Весло" in n.tale_text(char.narrative,run,scene,char=char,items=[oar])
    run["custody"]={str(oar.id):{"state":"left","holder":"ferry"}}
    assert not n.tale_text(char.narrative,run,scene,char=char,items=[oar])
    run.pop("custody")
    char.narrative["lastFerry210"]={"version":1,"status":"owed","uses":1,"paid":0}
    assert "изрядно поработало" in n.tale_text(char.narrative,run,scene,char=char,items=[oar])
    assert not n.resident_text(char.narrative,"savvana") # never divulge a private debt
