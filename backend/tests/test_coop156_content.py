import json
from pathlib import Path

import pytest

from app.domains.world.coop156_content import catalogue, destination, validate


@pytest.fixture
def story():
    return json.loads((Path(__file__).parent / "fixtures" / "coop156_pilot.json").read_text())


def test_test_story_all_endings_and_flag_variant(story):
    assert story["id"] not in catalogue(), "Do not load the test fixture into the live catalogue"
    assert validate(story) is story
    choices = story["stages"][1]["transitions"]
    route = choices["cross_together|keep_light"]
    other = story["stages"][0]["transitions"]["mark_stable|lift_lamp"]
    _, flags = destination(other, ())
    assert destination(route, flags)[0]["ending"] == "END_CROSSING"
    assert destination(route, ())[0]["ending"] == "END_DETOUR"
    assert destination(choices["turn_back|douse"], ())[0]["ending"] == "END_RETREAT"


@pytest.mark.parametrize("defect", ("missing", "default", "swapped"))
def test_no_pair_inference(story, defect):
    options = story["stages"][0]["transitions"]
    rule = options.pop("mark_stable|lift_lamp")
    if defect == "default":
        options["default"] = rule
    elif defect == "swapped":
        options["lift_lamp|mark_stable"] = rule
    with pytest.raises(ValueError, match="explicit ordered pairs"):
        validate(story)


def test_no_legacy_ids_or_mechanical_effects(story):
    actual = story["regions"]
    story["regions"] = ["dry_ridge"]
    with pytest.raises(ValueError, match="canonical map"):
        validate(story)
    story["regions"] = actual
    ending = story["endings"]["END_CROSSING"]
    ending["id_hash"] = "END_CROSSING"
    with pytest.raises(ValueError, match="unsupported fields"):
        validate(story)
    del ending["id_hash"]
    ending["loot"] = [{"id": "test", "quantity": 5}]
    with pytest.raises(ValueError, match="unsupported fields"):
        validate(story)


def test_no_unreachable_ending_or_stage(story):
    story["endings"]["END_NEVER"] = {"title": "Недостижимый финал", "text": "Сюда нельзя попасть."}
    with pytest.raises(ValueError, match="unreachable ending"):
        validate(story)
    del story["endings"]["END_NEVER"]
    from copy import deepcopy
    story["stages"].append(deepcopy(story["stages"][1]))
    with pytest.raises(ValueError, match="unreachable stage"):
        validate(story)


def test_unreachable_variant_from_locally_known_flag(story):
    stage = story["stages"][1]
    # "spray" is only awarded on a terminal pair after that other pair
    # would be processed. It cannot reach the requiring pair.
    stage["transitions"]["turn_back|douse"]["flags"] = ["spray"]
    stage["transitions"]["cross_together|douse"]["variants"] = [
        {"requires": ["spray"], "ending": "END_CROSSING"}
    ]
    with pytest.raises(ValueError, match="unreachable variant"):
        validate(story)


def test_reachable_cycle_rejected(story):
    stage = story["stages"][1]["transitions"]
    stage["turn_back|douse"] = {"next": 1}
    with pytest.raises(ValueError, match="cycle"):
        validate(story)


def test_expanded_defaults_do_not_make_choice_real(story):
    story["stages"][0]["transitions"] = {
        pair: {"next": 1, "flags": ["rail_seen"]}
        for pair in story["stages"][0]["transitions"]
    }
    with pytest.raises(ValueError, match="unreachable ending|identical consequences"):
        validate(story)
