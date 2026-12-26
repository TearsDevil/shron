from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException

from app.api.routers import shron_030_router as router
from app.domains.narrative import residents124 as npc
from app.domains.narrative.models_030 import Command
from app.domains.world import choices123
from app.models.game import CharacterStatus


def row(raw, who):
    return next(s for s in npc.view(raw) if s["id"] == who)


def act(who, scene, choice):
    return f"{npc.PREFIX}{who}:{scene}:{choice}"


def test_catalogue_and_legacy_data():
    assert set(npc.catalogue) == set(npc.PEOPLE)
    for who, resident in npc.catalogue.items():
        for scene, ids in {"intro": {"listen", "reserve"}, "errand": {"share", "private", "mediate"}, "trusted": {"listen"}}.items():
            record = resident[scene]
            assert all(record[key] for key in ("title", "text"))
            assert {c["id"] for c in record["choices"]} == ids
            assert all(c["label"] and c["response"] and len(act(who, scene, c["id"])) <= 64 for c in record["choices"])
        last_choices = {c["id"] for c in choices123.by_id[npc.ROUTES[who]]["scenes"][-1]["choices"]}
        assert resident["errand"]["replies"].keys() <= last_choices
    raw = {"resident": True, "road_turn": 12, "trust_delta": 4, "voices072": {"old": 1}}
    assert [s["name"] for s in npc.view(raw)] == ["Борислав"]
    assert row(raw, "elder")["marker"]
    previous = deepcopy(raw)
    written = npc.apply(raw, act("elder", "intro", "reserve"))
    assert raw == previous and written["voices072"] == previous["voices072"]
    assert not row(written, "elder")["marker"]
    with pytest.raises(ValueError):
        npc.apply(written, act("elder", "intro", "reserve"))
    assert row(npc.apply(written, act("elder", "intro", "listen")), "elder")["scene"]["id"] == "elder:waiting"
    future = {npc.KEY: {"version": 2, "people": {}}}
    assert npc.view(future) == []
    with pytest.raises(ValueError):
        npc.apply(future, act("elder", "intro", "listen"))


def test_elder_waits_for_a_new_ordinary_return_and_has_two_endings():
    raw = npc.apply({"road_turn": 9, "road_count": 11, "trust_delta": 4}, act("elder", "intro", "listen"))
    assert "вернись" in row(raw, "elder")["task"].lower()
    with pytest.raises(ValueError):
        npc.apply(raw, act("elder", "errand", "private"))
    raw["road_turn"] = 10
    cautious = npc.apply(raw, act("elder", "errand", "private"))
    candid = npc.apply(raw, act("elder", "errand", "share"))
    assert row(cautious, "elder")["relation"] == "Доверяет"
    assert row(cautious, "elder")["scene"]["id"] == "elder:trusted"
    assert row(candid, "elder")["scene"]["id"] == "elder:done"
    assert not row(candid, "elder")["scene"]["choices"]
    finished = npc.apply(cautious, act("elder", "trusted", "listen"))
    assert finished["road_count"] == 11 and finished["trust_delta"] == 4
    assert row(finished, "elder")["scene"]["id"] == "elder:done"
    with pytest.raises(ValueError):
        npc.apply(finished, act("elder", "trusted", "listen"))


def test_guests_require_actual_world_history_and_mediation_requires_other():
    raw = {choices123.STATE: {"borrowed_boards": {"stage": 2, "last": "share_boards"},
                             "mill_impressions": {"stage": 1, "last": "lift_records"}}}
    assert [r["id"] for r in npc.view(raw)] == ["elder", "savvana"]
    with pytest.raises(ValueError):
        npc.apply(raw, act("velta", "intro", "listen"))
    raw = npc.apply(raw, act("savvana", "intro", "listen"))
    assert row(raw, "savvana")["scene"]["id"] == "savvana:waiting"
    raw[choices123.STATE]["borrowed_boards"] = {"stage": 3, "last": "keep_two_routes"}
    savvana = row(raw, "savvana")["scene"]
    assert savvana["id"] == "savvana:errand" and "Благодаря тебе укреплены обе тропы" in savvana["text"]
    with pytest.raises(ValueError):
        npc.apply(raw, act("savvana", "errand", "mediate"))
    raw[choices123.STATE]["mill_impressions"] = {"stage": 3, "last": "leave_with_velta"}
    raw = npc.apply(raw, act("velta", "intro", "reserve"))
    assert not any(c["id"].endswith(":mediate") for c in row(raw, "savvana")["scene"]["choices"])
    raw = npc.apply(raw, act("velta", "intro", "listen"))
    raw = npc.apply(raw, act("velta", "errand", "private"))
    assert "Вельта просит оставить разговор у очага." in row(raw, "savvana")["scene"]["text"]
    before = deepcopy(raw[choices123.STATE])
    raw = npc.apply(raw, act("savvana", "errand", "mediate"))
    assert row(raw, "savvana")["relation"] == "Союзник"
    assert row(raw, "savvana")["scene"]["id"] == "savvana:trusted"
    assert raw[choices123.STATE] == before
    assert len(npc.relationships(npc.view(raw))) == 3


@pytest.mark.parametrize("done,room,active,status", [
    (False, "izba", None, CharacterStatus.IDLE),
    (True, "cellar_1", None, CharacterStatus.IDLE),
    (True, "izba", {"area": "overgrown_edge"}, CharacterStatus.IDLE),
    (True, "izba", None, CharacterStatus.EXPEDITION),
])
def test_residents_are_local_to_completed_tutorial_safe_hut(done, room, active, status):
    assert not npc.can_talk(SimpleNamespace(status=status), {}, done=done, room=room, active=active)


@pytest.mark.asyncio
async def test_real_route_checks_same_revision_and_hut_state(monkeypatch):
    hero = SimpleNamespace(narrative={}, status=CharacterStatus.IDLE, room_location="izba", onboarding_step=5)
    home = {"done": True, "room": "izba", "position": [185, 765], "edge": None}
    db = SimpleNamespace(get_bind=lambda: SimpleNamespace(url=None), commit=AsyncMock())
    load = AsyncMock(return_value=hero)
    monkeypatch.setattr(router, "load_character", load)
    monkeypatch.setattr(router.state223, "settle_home", AsyncMock(return_value=False))
    monkeypatch.setattr(router, "restore", lambda _hero: SimpleNamespace(prologue_space=None))
    monkeypatch.setattr(router.floor172, "public", AsyncMock(return_value={"enabled": True, "eligible": False}))
    monkeypatch.setattr(router, "view", lambda *_args, **_kwargs: {**home, "revision": hero.narrative.get("revision", 0)})
    body = Command(revision=0, action=act("elder", "intro", "listen"))
    assert (await router.command(body, user_id="fixture", db=db))["revision"] == 1
    assert (await router.command(body, user_id="fixture", db=db))["revision"] == 1
    assert db.commit.await_count == 1
    assert all(call.kwargs == {"lock": True} for call in load.await_args_list)
    home["room"] = hero.room_location = "cellar_1"
    with pytest.raises(HTTPException) as error:
        await router.command(Command(revision=1, action=act("elder", "errand", "private")), user_id="fixture", db=db)
    assert error.value.status_code == 409 and db.commit.await_count == 1
