"""Spoiler-safe server projection, without a write/reward surface."""
from types import SimpleNamespace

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
    assert row()["encounters"] == row()["wins"] == 1 and "lore" in row() and "guide" not in row()
    assert row()["trophy"]["owned"] is True
    for _ in range(2):
        observe(character, "story_gatekeeper", {}, won=True)
    assert row()["wins"] == 3 and "guide" in row() and not row()["studied"]
    for _ in range(2):
        observe(character, "story_gatekeeper", {}, won=True)
    assert row()["studied"] is True
    assert row()["wins"] == row()["encounters"] == 5
