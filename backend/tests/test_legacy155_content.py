from itertools import product

from app.domains.world.legacy155_content import narration


def say(**changes):
    args = dict(salt="stable-fixture", region="mire", weather="fog", period="night",
                cause="Поражение от противника: Шишига", age_hours=3,
                viewer_gender="FEMALE", deceased_gender="MALE", status="offered")
    return narration(**(args | changes))


def test_confirmed_cause_beats_generic_scenery():
    assert "когтями" in say()["description"]
    assert "когтями" in say(region="REG_045_ROTTEN_MIRE")["description"]
    assert "когтями" not in say(cause="неизвестно")["description"]
    assert "когтями" not in say(age_hours=25)["description"]
    assert "когтями" not in say(weather="rain")["description"]
    assert "когтями" not in say(period="dawn")["description"]
    assert "когтями" not in say(region="dry_ridge")["description"]


def test_reload_stable_no_templates_or_effects():
    for weather, period, status in product(
        ("clear", "rain", "fog", "wind", "storm", ""),
        ("day", "dusk", "dawn", "night", ""),
        ("offered", "passed", "claimed", "empty", "full", "expired"),
    ):
        args = dict(weather=weather, period=period, status=status, region="unknown")
        text = say(**args)
        assert text == say(**args)
        assert set(text) <= {"description", "detail", "chronicle"}
        assert all("{" not in line and "}" not in line for line in text.values())
        if status in {"full", "expired"}:
            assert not text["chronicle"]


def test_gender_forms():
    assert "Обнаружила" in say()["chronicle"]
    assert "Обнаружила останки путника" in say()["chronicle"]
    assert "Обнаружил останки путницы" in say(viewer_gender="MALE", deceased_gender="FEMALE")["chronicle"]
    assert "Обнаружил " in say(viewer_gender="MALE")["chronicle"]
    assert "путницы" in say(viewer_gender="", deceased_gender="female")["chronicle"]
    assert "путника" in say(viewer_gender="", deceased_gender="male")["chronicle"]
    assert "прошла" in say(status="passed")["chronicle"]
