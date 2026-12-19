"""Repeatable hunts do not alter one-time story records, guides or trophy ownership."""
from copy import deepcopy
from types import SimpleNamespace

import pytest

from app.domains.narrative import bestiary084 as book
from app.domains.combat import hunt_tactics_088
from app.domains.world import hunt_trophies088, mire063


def known(character, foe, owned=None):
    return next(row for row in book.view(character.bestiary084, owned or set())["entries"]
                if row["known"] and row["id"] == foe)


def test_hunt_start_discloses_only_that_monster_and_duplicate_result_is_idempotent():
    char = SimpleNamespace(bestiary084=None)
    fight = {}
    book.observe_hunt(char, "slope_wolf", fight)
    snapshot = deepcopy(char.bestiary084)
    book.observe_hunt(char, "slope_wolf", deepcopy(fight))
    book.observe_hunt(char, "bell_raven", deepcopy(fight), won=True)
    assert char.bestiary084 == snapshot
    row = known(char, "slope_wolf")
    assert row["hunt"] == {"encounters": 1, "wins": 0, "milestone": None,
                           "nextMilestone": 1, "milestones": [1, 3, 5, 10, 25], "notes": []}
    assert row["wins"] == 0
    assert not ({"guide", "lore", "trophy"} & row.keys())
    book.observe_hunt(char, "slope_wolf", fight, won=True)
    snapshot = char.bestiary084
    book.observe_hunt(char, "slope_wolf", deepcopy(fight), won=True)
    assert char.bestiary084 is snapshot
    assert known(char, "slope_wolf")["hunt"]["wins"] == 1
    assert all(set(r) == {"id", "known"} for r in book.view(char.bestiary084, set())["entries"] if not r["known"])


@pytest.mark.parametrize("wins,achieved,following", [(1, 1, 3), (2, 1, 3), (3, 3, 5), (5, 5, 10),
                                                     (10, 10, 25), (25, 25, None), (26, 25, None)])
def test_hunt_milestones_are_win_based_and_story_progress_is_unchanged(wins, achieved, following):
    char = SimpleNamespace(bestiary084={"bog_wraith": {"encounters": 2, "wins": 1}})
    original = known(char, "bog_wraith")
    book.observe_hunt(char, "bog_wraith", {})  # A separate loss/withdrawal updates encounters only.
    for _ in range(wins):
        attempt = {}
        book.observe_hunt(char, "bog_wraith", attempt)
        book.observe_hunt(char, "bog_wraith", attempt, won=True)
    row = known(char, "bog_wraith")
    hunt = row.pop("hunt")
    original.pop("hunt")
    assert row == original and row["wins"] == 1 and row["guide"]
    assert hunt["encounters"] == wins + 1 and hunt["wins"] == wins
    assert (hunt["milestone"], hunt["nextMilestone"]) == (achieved, following)
    notes = hunt["notes"]
    assert [n["at"] for n in notes] == [n for n in [1, 3, 5, 10, 25] if n <= wins]
    assert [n["kind"] for n in notes] == ["acquaintance", "behavior", "tactic", "loot", "mastery"][:len(notes)]
    assert all(set(n) == {"at", "kind", "text"} and n["text"] for n in notes)
    if wins >= 3:
        assert notes[1]["text"] == book.PROFILES["bog_wraith"].lore
    if wins >= 5:
        assert notes[2]["text"] == hunt_tactics_088.PROFILES["bog_wraith"][2]
        assert row["guide"] == book.PROFILES["bog_wraith"].guide
    if wins >= 10:
        trophy = hunt_trophies088.TROPHIES["bog_wraith"]
        assert trophy.name in notes[3]["text"] and f"{trophy.chance}%" in notes[3]["text"]
    if wins >= 25:
        assert "25 побед" in notes[4]["text"]


def test_story_boss_trophy_facts_unchanged_and_not_hunt_eligible():
    char = SimpleNamespace(bestiary084={mire063.BOSS: {"encounters": 1, "wins": 1}})
    original = char.bestiary084
    for foe in (mire063.BOSS, "deaf_bellringer", "shishiga", "unknown"):
        book.observe_hunt(char, foe, {}, won=True)
    assert char.bestiary084 is original
    row = known(char, mire063.BOSS, {mire063.TROPHY["code"]})
    assert row["wins"] == row["encounters"] == 1 and row["trophy"]["owned"]
    assert not {"hunt"} & row.keys()
