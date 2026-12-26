"""Cross-candidate coverage, no private artwork or live saves required."""
from types import SimpleNamespace
from app.domains.world import adventure164 as adv
from app.core.config import settings
import pytest


@pytest.mark.parametrize("expanded,count",[(False,431),(True,623)])
def test_all_13_adventures_prechoice_projection_has_no_outcome_or_requirement_hint(monkeypatch,expanded,count):
    monkeypatch.setattr(settings,"enable_world_stories227",expanded)
    # Every real scene and choice is projected with availability both ways.
    # This checks the transport contract, not eligibility formulas.
    catalog = adv.catalogue()
    assert len(catalog) == 13
    counts = [0, 0]
    for blocked in (False, True):
        monkeypatch.setattr(adv, "requirement", lambda *_: "hidden condition" if blocked else "")
        for story in catalog.values():
            assert set(adv.public_offer(story)) == {"id", "name"}
            for scene in story["scenes"]:
                view, meta = adv.present(SimpleNamespace(), {}, (story, {"decisions":[]}, scene))
                assert set(view) == {"id", "title", "description", "art", "choices"}
                assert len(view["choices"]) == (0 if blocked else len(scene["choices"]))
                for row, actual in zip(view["choices"], scene["choices"]):
                    assert row == {
                        "id":adv.action_id(story,scene,actual),
                        "label":actual["label"], "stamina_cost":0,
                    }
                    counts[blocked] += 1
                assert not ({"endings","flags","rewards","warning","requirements","effects"} & set(meta))
    assert counts == [count, 0]
