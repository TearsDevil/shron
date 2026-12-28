from types import SimpleNamespace
import uuid

import pytest
from sqlalchemy.engine import make_url

from app.domains.world import hunt087, map_presence154 as presence, mire063, ridge067
from app.models.game import CharacterGender, CharacterStatus


def character(raw=None, *, status=CharacterStatus.IDLE, step=5):
    return SimpleNamespace(
        id=uuid.uuid4(), status=status, onboarding_step=step, narrative=raw or {}, avatar_variant=0,
        gender=CharacterGender.FEMALE, name="Тест", biography_log=[],
        appearance={"preset": "preset_f_scout_0", "origin": "hunter", "motive": "private"},
    )


@pytest.mark.parametrize(("raw", "status", "expected"), [
    ({}, CharacterStatus.IDLE, ("shelter", None, None)),
    ({"bed_sleep_until": 161}, CharacterStatus.IDLE, ("shelter", "rest", 161)),
    ({"bed_sleep_until": 100}, CharacterStatus.IDLE, ("shelter", "rest", None)),
    ({"recover_until": 161}, CharacterStatus.INFIRMARY, ("shelter", "wounded", None)),
    ({"edge": {"area": "overgrown_edge"}}, CharacterStatus.EXPEDITION, ("overgrown_edge", "explore", None)),
    ({"edge": {"area": "overgrown_edge", "foe": 1}}, CharacterStatus.EXPEDITION, ("overgrown_edge", "combat", None)),
    ({hunt087.KEY: {"status": "active", "region": "ridge"}}, CharacterStatus.EXPEDITION, ("belltower", "combat", None)),
    ({mire063.KEY: {"atHut": False, "status": "combat"}}, CharacterStatus.EXPEDITION, ("swamp_gate", "combat", None)),
    ({ridge067.KEY: {"away": True, "step": "tracks"}}, CharacterStatus.EXPEDITION, ("belltower", "explore", None)),
    ({"edge": {"area": "unpublished"}}, CharacterStatus.EXPEDITION, (None, None, None)),
    ({"edge": {"region": -1}}, CharacterStatus.EXPEDITION, (None, None, None)),
])
def test_projection_only_confirmed(raw, status, expected):
    assert presence.position(character(raw, status=status), stamp=100) == expected


def test_recipient_location_gates_and_profile_allowlist():
    url = make_url("postgresql://test:test@localhost:5432/test")
    player = character()
    visible = presence.allowed_locations(player, 1, url)
    assert {"shelter", "overgrown_edge", "REG_045_BLACKWOODS"} <= visible
    assert not visible.intersection({"belltower", "swamp_gate", "rotting_marsh", "REG_045_ROOT_RIFT"})
    assert not presence.allowed_locations(character(step=4), 4, url)
    profile = presence.public_player(player, ("shelter", None, None))
    assert set(profile) == {"id", "name", "gender", "avatar_variant", "appearance", "profession", "activity", "location"}
    assert profile["appearance"] == {"preset": "preset_f_scout_0"}
    assert profile["profession"] == {"id": "hunter", "name": "Охотник"}
    assert "private" not in repr(profile)


@pytest.mark.asyncio
async def test_personalized_wire_lists_hide_unopened_territory_and_away_players(monkeypatch):
    from unittest.mock import AsyncMock
    from app.domains.world import expedition

    locked_index = next(i for i, region in enumerate(expedition.regions) if region["id"] == "REG_045_ROOT_RIFT")
    hidden = character({"edge": {"region": locked_index}}, status=CharacterStatus.EXPEDITION)
    viewer = character()
    offline = character()
    for obj in (hidden, viewer, offline):
        obj.season_chapter = 1
    manager = SimpleNamespace(
        get_online_char_ids=AsyncMock(return_value=[str(c.id) for c in (hidden, viewer, offline)]),
        away=lambda hut, key: str(key) == str(offline.id),
        send_map=AsyncMock(),
    )
    monkeypatch.setattr(presence, "ws_manager", manager)
    url = make_url("postgresql://test:test@localhost:5432/test")
    db = SimpleNamespace(
        execute=AsyncMock(return_value=SimpleNamespace(all=lambda: [hidden, viewer, offline])),
        get_bind=lambda: SimpleNamespace(url=url),
    )
    await presence.publish(db, uuid.uuid4())
    sent = {args[1]: args[2] for args, _ in manager.send_map.await_args_list}
    assert sent[viewer.id] == []
    assert len(sent[hidden.id]) == 1 and sent[hidden.id][0]["id"] == str(viewer.id)
    assert sent[hidden.id][0]["location"] == "shelter"
    assert offline.id not in sent
    assert db.execute.await_count == 1
