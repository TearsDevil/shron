"""Closed R2 art bindings. Directed synthetic stage admissions; real choices."""
import hashlib
import json
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.core.config import settings
from app.domains.world import adventure164 as adv, adventure_art165, adventure_art239, adventure_art243 as art, content235236
from app.models.game import Character
from .test_content232 import direct_fixture, PROFILES
from .test_mire060 import command, game_view, ok
from .test_package5_integration import test_client, fresh_hut_per_test
from .test_prose239 import stage

BASE = Path(__file__).resolve().parents[2]

@pytest.fixture(autouse=True)
def enabled(monkeypatch):
    for flag in ("enable_adventure164", "enable_road_content232", "five_sparks153_enabled",
                 "enable_fate201", "enable_decision_memory196", "enable_content235236"):
        monkeypatch.setattr(settings, flag, True)
    monkeypatch.setattr(settings, "app_env", "development")


def test_exact_derivatives_and_closed_scene_selectors():
    manifest = json.loads((BASE/"qa/art243/scenes.json").read_text())["files"]
    files = BASE/"frontend/public/assets/art243-scenes-private"
    assert {p.name for p in files.iterdir()} == {Path(r["file"]).name for r in manifest}
    assert len(manifest) == 7
    for item in manifest:
        data = (BASE/"frontend/public/assets"/item["file"]).read_bytes()
        assert data[:4] == b"RIFF" and data[8:12] == b"WEBP"
        assert hashlib.sha256(data).hexdigest() == item["sha256"]
        assert len(data) == item["bytes"]
    expected = {art.ROOT+Path(r["file"]).name for r in manifest}
    assert expected == {art.ROOT+x+".webp" for x in [
        *art.SCENES.values(), *(v[2] for v in art.CONDITIONAL.values()), *art.FINALS.values()]}
    source = adv.catalogue({})[art.DEVILS]
    char = SimpleNamespace(id=uuid4(), narrative={}, skills={}, appearance={})
    for node in source["scenes"]:
        stage_id = node["id"]
        previous = art.CONDITIONAL.get(stage_id)
        decisions = [] if not previous else [{"stageId":previous[0],"choiceId":previous[1]}]
        saved = {"stage":stage_id, "flags":[], "decisions":decisions}
        edge = {adv.SCENE:{"id":source["id"],"stage":stage_id}}
        before = deepcopy((node, saved, edge))
        event, meta = adv.present(char, edge, (source,saved,node))
        chosen = art.scene(source["id"],stage_id,decisions)
        assert before == (node,saved,edge)
        if chosen:
            assert meta["art165"] == {"src":chosen,"effects":[],"roadScene":True}
            assert meta["art"] == event["art"] and meta["art"] != chosen
            assert (BASE/"frontend/public"/event["art"].lstrip("/")).is_file()
        else:
            assert not meta.get("art165",{}).get("src","").startswith(art.ROOT)
        assert art.scene("other-story",stage_id,decisions) is None
    for node_id, (prev,cid,_) in art.CONDITIONAL.items():
        good = {"stageId":prev,"choiceId":cid}
        assert art.scene(art.DEVILS,node_id,[good])
        assert art.scene(art.DEVILS,node_id) is None
        assert art.scene(art.DEVILS,node_id,[{**good,"stageId":"S01"}]) is None
        assert art.scene(art.DEVILS,node_id,[good,{"stageId":"S01","choiceId":"other"}]) is None
        assert art.scene(art.DEVILS,node_id,[{**good,"choiceId":"other"}]) is None
    assert art.scene(art.DEVILS,"S68") is None
    assert art.scene(art.DEVILS,"F26") is None


def test_f26_only_after_matching_committed_receipt():
    row=content235236.manuscript()["S68"]
    choice=next(x for x in row["choices"] if x["id"]=="C68_A")
    receipt={"id":"road:243","text":"Событие завершено.","eventId":art.DEVILS+":S68","choice":choice["label"],"changes":[]}
    assert adventure_art165.project_receipt(receipt)==receipt
    committed={**receipt,"endingId":"F26"}
    assert adventure_art165.project_receipt(committed)["art165"]=={"src":art.result(art.DEVILS,"S68","C68_A","F26"),"effects":[],"roadScene":True}
    assert "art165" not in committed
    for wrong in ({**committed,"eventId":art.DEVILS+":S01"},{**committed,"eventId":"different:S68"},{**committed,"choice":"Другое действие"},{**committed,"endingId":"F08"}):
        assert not adventure_art165.project_receipt(wrong).get("art165",{}).get("src","").startswith(art.ROOT)


@pytest.mark.asyncio
async def test_native_transition_and_resume_for_all_seven_r2(test_client,fresh_hut_per_test):
    client,sessions=test_client
    story=adv.catalogue({})[art.DEVILS]
    transitions=[
        ("S02","C02_A","S07","devils_05_yerofey_contract_r2"),
        ("S59","C59_A","S61","devils_07_kuzma_inspection_r2"),
        ("S67","C67_C","S81","devils_11_speaking_shard_r2"),
        ("S32","C32_B","S39","devils_13_felix_treasure_r2"),
        ("S70","C70_B","S71","devils_02_buran_door_r2"),
        ("S35","C35_B","S41","devils_09_broken_seal_r2"),
        ("S70","C70_A","S71",None),
        ("S61","C61_A","S41",None),
        ("S36","C36_B","S41",None),
        ("S37","C37_B","S41",None),
    ]
    for prev,action,target,name in transitions:
        hero,h,_=await direct_fixture(client,sessions,story,PROFILES[0])
        async with sessions() as db:
            await stage(db,hero,story,prev)
            await db.commit()
        state=await game_view(client,h)
        expected = art.ROOT+name+".webp" if name else None
        if expected: assert expected not in json.dumps(state,ensure_ascii=False)
        after=await ok(client,h,state,adv.PREFIX+story["id"]+":"+prev+":"+action)
        assert after["edge"]["adventure164"]["stage"]==target
        resumed=await game_view(client,h)
        selected=after["edge"]["adventure164"]["art165"]["src"]
        assert selected==resumed["edge"]["adventure164"]["art165"]["src"]
        if name:
            assert selected==expected
            assert after["edge"]["adventure164"]["art"]!=selected
        else:
            assert not selected.startswith(art.ROOT)
            if target=="S71":
                assert selected==adventure_art239.scene(art.DEVILS,"S71")
        async with sessions() as db:
            char=await db.get(Character,hero)
            last=char.narrative[adv.STATE][story["id"]]["decisions"][-1]
            assert (last["stageId"],last["choiceId"])==(prev,action)

    hero,h,_=await direct_fixture(client,sessions,story,PROFILES[0])
    async with sessions() as db:
        await stage(db,hero,story,"S68")
        await db.commit()
    state=await game_view(client,h)
    expected=art.ROOT+"devils_16_puppy_boot_r2.webp"
    assert expected not in json.dumps(state,ensure_ascii=False)
    cmd=adv.PREFIX+story["id"]+":S68:C68_A"
    complete=await ok(client,h,state,cmd)
    receipt=complete["edge"]["decisionResult163"]
    assert receipt["endingId"]=="F26" and receipt["art165"]["src"]==expected
    assert "щенок" in receipt["text"]
    assert receipt==(await game_view(client,h))["edge"]["decisionResult163"]
    duplicate=await command(client,h,state["revision"],cmd)
    assert duplicate.status_code==200 and duplicate.json()["edge"]["decisionResult163"]==receipt
