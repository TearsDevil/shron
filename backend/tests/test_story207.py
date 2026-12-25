"""Read-only continuation projection: never expose undiscovered paths."""
from copy import deepcopy
from app.core.config import settings
from app.domains.world import adventure164 as adv

def test_pending_adventure_has_exact_known_location_and_stage(monkeypatch):
    monkeypatch.setattr(settings, "enable_decision_memory196", True)
    story = adv.catalogue()["ADV_164_03_LIVING_FUNERAL"]
    raw = {adv.STATE:{story["id"]:{"firstSeenAt":1,"stage":"S02","flags":["FLAG_TEST"],"decisions":[{"stage":"Процессия","choice":"Идти рядом","result":"Слышен стук."}]}}}
    before = deepcopy(raw)
    record, = adv.chronicle(raw)
    assert record["resume"]["stage"] == next(s["title"] for s in story["scenes"] if s["id"]=="S02")
    assert record["resume"]["place"] and not record["resume"]["place"].startswith("REG_")
    assert record["ending"] is None and record["endings"] == []
    assert "totalEndings" not in record and "flags" not in record and "choices" not in record
    assert adv.public_offer(story,raw)["name"] == "Продолжить: "+story["title"]
    assert adv.public_offer(story,{})["name"] == adv.CUES[story["id"]]
    assert raw == before
    raw[adv.STATE][story["id"]].pop("stage")
    assert adv.chronicle(raw)[0]["resume"] is None
