"""Canonical routes and combat remain authoritative; 145 only records testimony."""
from copy import deepcopy

import pytest

from app.domains.world import mire060, mire063, mire145, ridge067
from .test_mire063 import isolated, player, get, post, run
from .test_mire060 import items_by_code
from .test_package5_integration import test_client


def test_prelude_milestones_no_hard_requirement():
    assert mire145.overview({}, {}) is None
    talks = mire145.overview({}, {"mire": {"stage": "brief"}})
    assert talks["current"]["number"] == 1
    assert len(talks["tasks"]) == 8
    assert len(talks["clues"]) == 5
    assert not any(c["found"] for c in talks["clues"])
    for stage in ("prepare", "debrief"):
        assert mire145.overview({}, {"mire": {"stage": stage}})["current"]["number"] == 2


def test_all_eight_milestones_and_five_clues_reachable_without_extra_dialogues():
    raw = {}
    s = mire063.initial()
    assert mire145.project(raw, s)["current"]["number"] == 3
    for action in ("investigate", "follow", "read_tracks", "inspect_patrol"):
        assert action in mire063.allowed(s)
        mire063.change(s, action)
    assert mire145.project(raw, s)["current"]["number"] == 4
    # The existing route earns this result through the existing battle engine.
    s["defeated"].append("bog_wraith")
    mire063.change(s, "read_marks")
    assert mire145.project(raw, s)["current"]["number"] == 5
    assert mire063.may_discover(s)
    mire063.change(s, "discover")
    v = mire145.project(raw, s)
    assert v["current"]["number"] == 6 and all(c["found"] for c in v["clues"])
    assert "secret" not in mire063.allowed({**s, "status": "decision"})
    mire063.change(s, "prepare_boss")
    assert mire145.project(raw, s)["current"]["number"] == 7
    s.update(status="decision", rewardStatus="earned")
    assert mire145.project(raw, s)["current"]["number"] == 8
    assert mire063.allowed(s) == ("restore", "burn")


def test_lore_does_not_change_fight_gates_and_respects_drain():
    s = mire063.initial()
    mire063.change(s, "investigate")
    allowed = mire063.allowed(s)
    before = deepcopy(s)
    assert set(mire145.options(s)) == {"lore_boots","lore_lantern"}
    assert mire145.options(s, draining=True) == ()
    with pytest.raises(ValueError):
        mire145.select(s, "lore_boots", True)
    mire145.select(s, "lore_boots")
    assert mire063.allowed(s) == allowed
    assert set(s.keys())-set(before.keys()) == {"testimony145"}
    assert all(v==s[k] for k,v in before.items() if k != "chronicle")
    with pytest.raises(ValueError):
        mire145.select(s, "lore_lantern")
    mire063.change(s, "home")
    mire063.change(s, "resume")
    assert mire145.read_dialogue(s, False)["answer"]
    assert mire145.options(s) == ()
    assert mire145.options({**s, "status":"combat"}) == ()
    assert mire145.options({**s, "episode":"sluice", "discovered":True}) == (), "name dialogue remains native-gated"


@pytest.mark.parametrize("decision", ["restore","burn","secret"])
def test_completed_or_pending_archive_never_changes_ridge_or_rewards(decision):
    old = {**mire063.initial(), "status":"complete", "rewardStatus":"granted", "readyForNext":True,
           "decision":decision, "defeated":[mire063.BOSS]}
    raw = {mire063.KEY: old}
    snapshot = deepcopy(raw)
    assert ridge067.branch(raw) == decision
    archive = mire145.overview(raw, {})
    assert archive["completed"] and archive["archive"]
    assert len([x for x in archive["tasks"] if x["status"]=="complete"]) == 8
    assert all(x["found"] for x in archive["clues"])
    assert raw == snapshot and mire063.allowed(old) == ()
    old.update(status="pending",rewardStatus="waiting")
    assert ridge067.branch(raw) == decision
    assert mire063.allowed(old) == ("claim",)


@pytest.mark.asyncio
async def test_real_testimony_command_idempotence_and_cold_reentry(isolated):
    client,sessions = isolated
    hero,headers = await player(client,sessions)
    first = await get(client,headers)
    assert (await items_by_code(sessions,hero))["mire_gatekeeper_sign"] == 0
    assert (await post(client,headers,first,"lore_boots")).status_code == 409
    active = await run(client,headers,first,"investigate")
    after = await run(client,headers,active,"lore_boots")
    assert after["choices"] == active["choices"]
    assert after["clues"] == active["clues"]
    assert after["optional"] == active["optional"]
    assert after["vitals"] == active["vitals"]
    assert after["chapter145"]["dialogue"]["answer"]
    retry = await post(client,headers,active,"lore_boots")
    assert retry.status_code == 200 and retry.json()["revision"] == after["revision"]
    assert retry.json()["chapter145"] == after["chapter145"]
    assert (await get(client,headers))["chapter145"] == after["chapter145"]
    assert (await items_by_code(sessions,hero))["mire_gatekeeper_sign"] == 0
