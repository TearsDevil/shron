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
    observe(character, "sandbox_pressure", won=True)
    assert character.bestiary084 is None
    observe(character, "story_gatekeeper")
    encounter = next(row for row in view(character.bestiary084, set())["entries"] if row["known"])
    assert encounter["encountered"] and not encounter["victory"] and "trophy" not in encounter
    observe(character, "story_gatekeeper", won=True)
    snapshot = character.bestiary084
    observe(character, "story_gatekeeper")
    observe(character, "story_gatekeeper", won=True)
    assert character.bestiary084 is snapshot
    result = view(snapshot, {"mire_gatekeeper_sign"})
    assert next(row for row in result["entries"] if row["known"])["trophy"]["owned"] is True
