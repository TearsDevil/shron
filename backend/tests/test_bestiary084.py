"""Spoiler-safe server projection, without a write/reward surface."""
from dataclasses import replace
from types import SimpleNamespace

from app.domains.narrative import bestiary084

from app.domains.narrative.bestiary084 import PROFILE_LIST, observe, view


def test_bestiary084_projection_and_monotonic_observations():
    blank = view(None, {"ridge_cracked_clapper"})
    assert len(blank["entries"]) == len(PROFILE_LIST) == 12
    assert len({row["id"] for row in blank["entries"]}) == 12
    assert all(row["id"].startswith("unknown-") and set(row) == {"id", "known"}
               for row in blank["entries"])
    character = SimpleNamespace(bestiary084=None)
    attempt = {}
    observe(character, "sandbox_pressure", {}, won=True)
    assert character.bestiary084 is None
    observe(character, "story_gatekeeper", attempt)
    def row():
        return next(row for row in view(character.bestiary084, {"mire_gatekeeper_sign"})["entries"] if row["known"])
    assert row()["encounters"] == 1 and row()["wins"] == 0
    assert "lore" not in row() and "guide" not in row() and "trophy" not in row()
    observe(character, "story_gatekeeper", attempt, won=True)
    snapshot = character.bestiary084
    observe(character, "story_gatekeeper", dict(attempt))
    observe(character, "story_gatekeeper", dict(attempt), won=True)
    assert character.bestiary084 is snapshot
    assert row()["encounters"] == row()["wins"] == 1
    assert row()["repeatable"] is False and row()["guideAt"] == row()["studyAt"] == 1
    assert row()["studied"] is True and "lore" in row() and "guide" in row()
    assert row()["trophy"]["owned"] is True
    assert all(not profile.repeatable for profile in PROFILE_LIST)


def test_repeatable_profile_remains_progressive(monkeypatch):
    # Synthetic profile solely in this unit test, not a new game enemy.
    repeatable = replace(PROFILE_LIST[0], repeatable=True)
    monkeypatch.setattr(bestiary084, "PROFILE_LIST", (repeatable,))
    char = SimpleNamespace(bestiary084=None)
    def row():
        return view(char.bestiary084, set())["entries"][0]
    for wins in range(1, 6):
        observe(char, repeatable.id, {}, won=True)
        assert row()["repeatable"] and row()["guideAt"] == 3 and row()["studyAt"] == 5
        assert row()["wins"] == row()["encounters"] == wins
        assert ("guide" in row()) is (wins >= 3)
        assert row()["studied"] is (wins >= 5)
