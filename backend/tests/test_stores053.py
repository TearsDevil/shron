from datetime import datetime
from types import SimpleNamespace

from app.domains.hut.stores import allowance, MSK
from app.domains.hut.hearth import COST


def test_allowance_midnight_and_old_save():
    char = SimpleNamespace(id="one", status=SimpleNamespace(value="IDLE"),
                           room_location="izba", narrative=None)
    stock = {"dry_branch": COST+2}
    flags = {"issued053": {"one": "2026-12-15"}}
    before = datetime(2026, 12, 15, 23, 59, tzinfo=MSK)
    after = datetime(2026, 12, 16, tzinfo=MSK)
    assert allowance({}, stock, char, before)["available"] == 1
    assert allowance(flags, stock, char, before)["reason"]
    assert not allowance(flags, stock, char, after)["reason"]
    char.room_location = "cellar_1"
    assert allowance({}, stock, char, after)["reason"]
    char.room_location = "izba"
    char.status.value = "EXPEDITION"
    assert allowance({}, stock, char, after)["reason"]
