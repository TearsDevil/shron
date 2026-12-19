from copy import deepcopy

from app.domains.world import mire063, ridge067
from app.domains.world.chronicle097 import public_chronicle


def test_private_chapters_are_not_disclosed_by_unknown_or_partial_saves():
    raw = {mire063.KEY: {"status": "pending", "rewardStatus": "pending"},
           ridge067.KEY: {"step": "complete", "rewardGranted": False}}
    before = deepcopy(raw)
    assert public_chronicle(raw, {"roads": {"completed": 0}}) == {
        "chapters": [{"id": "hearth", "state": "complete"}],
        "objective": "forest",
    }
    assert raw == before


def test_open_routes_and_current_intent_follow_confirmed_projection():
    assert public_chronicle({}, {
        "mireStory": {"canOpen": True, "mustResume": True},
    }) == {"chapters": [{"id": "hearth", "state": "complete"}, {"id": "mire", "state": "open"}],
           "objective": "mire_resume"}
    assert public_chronicle({}, {"edge": {"mire": "return"}})["objective"] == "return"
    assert public_chronicle({}, {"edge": {"title": "Гнилая Топь"}})["objective"] == "travelling"
    assert public_chronicle({}, {"recover": 20})["objective"] == "recover"


def test_finished_book_uses_awarded_trophies_not_claimable_rewards():
    raw = {mire063.KEY: {"status": "complete", "rewardStatus": "granted"},
           ridge067.KEY: {"step": "report", "rewardGranted": False}}
    view = {"ridgeStory": {"canOpen": True, "mustResume": False}}
    assert public_chronicle(raw, view)["objective"] == "ridge_report"
    assert public_chronicle(raw, view)["chapters"][-1] == {"id": "ridge", "state": "open"}
    raw[ridge067.KEY] = {"step": "complete", "rewardGranted": True}
    assert [row["state"] for row in public_chronicle(raw, view)["chapters"]] == ["complete"] * 3
