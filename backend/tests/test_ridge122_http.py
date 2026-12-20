"""Single-step request checks in the existing explicit disposable Ridge DB."""
import asyncio

import pytest

from app.domains.world import ridge067 as ch, ridge_weather067 as weather
from app.models.game import Character, CharacterStatus, Item, ItemCategory
from .test_ridge067_integration import get, isolated, items_by_code, post, prepare, test_client  # noqa: F401


@pytest.mark.asyncio
async def test_real_wolf_detour_debits_once_and_keeps_later_progress(isolated):
    client, sessions = isolated
    hero, headers, _ = await prepare(client, sessions, "restore")
    async with sessions() as db:
        character = await db.get(Character, hero)
        wx = weather.step_weather(weather.initial_weather(), "ridge_high")
        saved = ch.initial("restore")
        saved.update(step="markers", away=True, weather=wx, encounter="slope_wolf")
        character.narrative = {**character.narrative, ch.KEY:saved}
        character.status = CharacterStatus.EXPEDITION
        db.add(Item(owner_char_id=hero, hut_id=character.hut_id, template_code="trail_ration",
                    category=ItemCategory.CONSUMABLE, quantity=1))
        await db.commit()
    before = await get(client, headers)
    assert before["encounter"]["id"] == "slope_wolf" and before["discovery"] is None
    assert {"avoid", "distract_wolf"} <= {a["id"] for a in before["choices"]}
    replies = await asyncio.gather(post(client, headers, before, "distract_wolf"),
                                   post(client, headers, before, "distract_wolf"))
    assert [r.status_code for r in replies] == [200, 200]
    assert sum(r.json()["applied"] for r in replies) == 1
    assert not (await items_by_code(sessions, hero))["trail_ration"]
    settled = await get(client, headers)
    assert settled["revision"] == before["revision"] + 1
    assert settled["encounter"] is None and settled["battle"] is None
    assert settled["weather"]["heat"] == before["weather"]["heat"]
    assert "check_marks" in {a["id"] for a in settled["choices"]}
    clue = await post(client, headers, settled, "check_marks")
    assert clue.status_code == 200 and clue.json()["discovery"] == ch.FIELD_NOTES[0][1]
    assert "Звонарь" not in clue.json()["discovery"]
