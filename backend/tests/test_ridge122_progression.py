"""Short Dry Ridge clue/privacy and encounter policy checks (no database)."""
from copy import deepcopy
from types import SimpleNamespace

import pytest

from app.api.ridge_067 import available_choices, view, wolf_ration
from app.domains.combat import ridge_067 as fight
from app.domains.world import ridge067 as ch, ridge_weather067 as weather
from app.models.game import ItemCategory


def state():
    wx = weather.step_weather(weather.initial_weather(), "ridge_high")
    s = ch.initial("restore")
    s.update(step="markers", away=True, weather=wx, encounter="slope_wolf")
    return s, wx


def ration(category=ItemCategory.CONSUMABLE, slot=None, qty=1):
    return SimpleNamespace(template_code="trail_ration", category=category, equipped_slot=slot, quantity=qty)


def test_reward_and_region_not_inferred_from_clue_copy():
    s = ch.initial("restore")
    assert ch.bell_discovery122(s) is None
    assert ch.bell_discovery122({"clues": ["not_a_clue"]}) is None
    assert ch.bell_discovery122({}) is None
    assert ch.bell_discovery122(None) is None
    assert ch.bell_discovery122({"clues": "watch_ledger"}) is None
    for i, (key, text) in enumerate(ch.FIELD_NOTES):
        ch.remember(s, "clues", key)
        assert ch.bell_discovery122(s) == text
        assert all(future != ch.bell_discovery122(s) for _, future in ch.FIELD_NOTES[i + 1:])
        assert s["revision"] == 0 and not s["rewardGranted"]
    assert ch.branch({"dry_ridge067": s}) is None


@pytest.mark.parametrize("kind", ["nothing", "held", "empty", "wrong", "cloak", "cold", "already_sheltered", "raven"])
def test_wolf_ration_not_visible_if_free_detour_or_no_actual_ration(kind):
    s, wx = state()
    items = {
        "nothing": [],
        "held": [ration(slot="MAIN_HAND")],
        "empty": [ration(qty=0)],
        "wrong": [ration(category=ItemCategory.RESOURCE)],
    }.get(kind, [ration()])
    if kind == "cold":
        wx["heat"] = 0
    if kind == "already_sheltered":
        wx["sheltered"] = True
    if kind == "raven":
        s["encounter"] = "bell_raven"
    choices = available_choices(s, wx, items, burdened=False, windproof=kind == "cloak")
    assert "distract_wolf" not in {row["id"] for row in choices}
    assert {"face", "avoid", "home"} <= {row["id"] for row in choices}


def test_wolf_alternative_is_a_real_sensible_trade():
    s, wx = state()
    food = ration()
    valid = available_choices(s, wx, [food], burdened=False, windproof=False)
    assert wolf_ration(s, wx, [food], windproof=False) is food
    alt = next(row for row in valid if row["id"] == "distract_wolf")
    assert "−1 паёк" in alt["note"]
    assert "Схватка необязательна" in ch.objective(s, valid)
    assert weather.detour(wx)["heat"] < wx["heat"]
    assert weather.detour(wx, windproof=True)["heat"] == wx["heat"]
    s.update(encounter=None)
    assert ch.objective(s, available_choices(s, wx, [food], burdened=False, windproof=False)) == ch.GOALS["markers"]


def test_active_old_battle_is_not_rewritten_and_notes_stay_private(monkeypatch):
    s = ch.initial("secret")
    s.update(step="battle", away=True, battle=fight.start(fight.BOSS, hp=44))
    clone = deepcopy(s)
    monkeypatch.setattr("app.api.ridge_067.story_vitals", lambda _char: {})
    old = view(s, [], char=SimpleNamespace(hp=44, stamina=40))
    assert old["battle"] == fight.view(clone["battle"])
    assert old["choices"] == []
    assert old["discovery"] is None
    assert s == clone
