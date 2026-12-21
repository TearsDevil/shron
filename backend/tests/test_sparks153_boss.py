"""Existing story flows, with only the Five Sparks switch varied."""
import asyncio

import pytest

from app.core.config import settings
from app.domains.world import life153, mire063
from app.models.game import Character
from tests.test_package5_integration import test_client
from tests.test_ridge067_integration import isolated, prepare, get, go, post
from tests.test_mire063 import get as mire_get, post as mire_post, player, run, until_bolotnik, win


@pytest.mark.asyncio
@pytest.mark.parametrize("move,sparks", [("attack",4),("guard",5)])
async def test_live_bellringer_death_replays_and_keeps_checkpoint(isolated, monkeypatch, move, sparks):
    client, sessions = isolated
    monkeypatch.setattr(settings, "five_sparks153_enabled", True)
    cid, headers, old = await prepare(client, sessions, "burn")
    v = await get(client, headers)
    for act in ("talk","read_signal_track","depart","ridge_low","ridge_low","avoid","check_marks",
                "avoid","trace_tracks","avoid","read_ledger","avoid","inspect_tower","prepare_boss"):
        v = await go(client, headers, v, act)
    clues = v["clues"]
    assert v["battle"]["enemy"]["id"] == "deaf_bellringer"
    for _ in range(30):
        if v["step"] != "battle":
            break
        res = await asyncio.gather(post(client,headers,v,move), post(client,headers,v,move))
        assert all(r.status_code == 200 for r in res)
        assert sum(r.json()["applied"] for r in res) == 1
        assert res[0].json()["sparks153"]["sparks"] == res[1].json()["sparks153"]["sparks"]
        v = res[0].json()
    assert v["step"] == "return" and v["clues"] == clues
    assert v["sparks153"]["sparks"] == sparks
    if sparks == 4:
        assert v["lifeOutcome153"]["enemyId"] == "deaf_bellringer"
        assert (await get(client, headers))["lifeOutcome153"]["id"] == v["lifeOutcome153"]["id"]
    else:
        assert "lifeOutcome153" not in v
    saved = await go(client, headers, v, "home")
    assert saved["step"] == "paused" and saved["clues"] == clues
    async with sessions() as db:
        character = await db.get(Character, cid)
        assert character.narrative[mire063.KEY] == old
        assert len(character.narrative.get(life153.REMAINS, [])) == 5 - sparks


@pytest.mark.asyncio
async def test_mire_preserves_tutorial_side_and_starts_marked_battle(isolated, monkeypatch):
    client, sessions = isolated
    monkeypatch.setattr(settings, "five_sparks153_enabled", True)
    monkeypatch.setattr(settings, "mire063_mode", "on")
    monkeypatch.setattr(life153, "randbelow", lambda _: 0)
    cid, headers = await player(client,sessions,hp=20)
    v = await until_bolotnik(client,headers,await mire_get(client,headers))
    assert v["sparks153"]["sparks"] == 5
    for _ in range(16):
        if v["status"] != "combat":
            break
        res = await asyncio.gather(mire_post(client,headers,v,"attack"), mire_post(client,headers,v,"attack"))
        assert all(r.status_code == 200 for r in res), [r.text for r in res]
        assert sum(r.json()["commandApplied"] for r in res) == 1
        v = res[0].json()
    assert v["status"] == "return" and v["lifeOutcome153"]["severity"] == "death"
    assert v["sparks153"]["sparks"] == 4
    home = await run(client,headers,v,"home")
    assert home["atHut"] and "patrol_track" in home["clues"]
