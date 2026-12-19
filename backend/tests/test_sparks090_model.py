from dataclasses import replace
from datetime import UTC, datetime

import pytest

from app.domains.world import sparks090 as s

T0 = int(datetime(2032, 1, 25, 20, 59, 59, tzinfo=UTC).timestamp())


def result(encounter=1, **change):
    return replace(s.Result("hunt087", encounter, encounter + 1, T0, s.Outcome.DEFEAT,
                            "combat_hp_zero", lethal=True), **change)


@pytest.mark.parametrize("kind", [s.Outcome.DISCONNECTED, s.Outcome.TECHNICAL_ERROR, s.Outcome.REPLAY])
def test_transport_does_not_create_life_or_terminal_receipt(kind):
    current = s.initial()
    assert s.register(current, result(outcome=kind)) == (current, None)
    current, receipt = s.register(current, result())
    observed, ignored = s.register(current, result(3, outcome=kind))
    assert observed is current and ignored is None
    assert observed["sources"]["hunt087"] == receipt and observed["sparks"] == 4


@pytest.mark.parametrize("kind", [s.Outcome.VICTORY, s.Outcome.NO_CONTACT, s.Outcome.RETREAT])
def test_nonfatal_terminal_receipt_even_if_lethal_evidence_mislabelled(kind):
    current, receipt = s.register(s.initial(), result(outcome=kind))
    assert current["sparks"] == 5 and not receipt["debit"] and not receipt["lethal"]
    assert receipt["outcome"] == kind.value and receipt["v"] == 1


def test_old_and_duplicate_event_watermark_prevents_any_debit():
    start = s.initial()
    first, first_receipt = s.register(start, result())
    assert first["sparks"] == 4 and start["sparks"] == 5
    again, replay = s.register(first, result(occurred_at=T0 + 1))
    assert again is first and replay == first_receipt
    second, _ = s.register(first, result(4))
    assert second["sparks"] == 3
    unchanged, stale = s.register(second, result())
    assert unchanged is second and stale is None
    other, _ = s.register(second, result(source="synthetic_future_adapter"))
    assert other["sparks"] == 2  # separate source namespace, never globally deduplicate
    assert len(other["sources"]) == 2


def test_first_decisive_combat_protected_not_consumed_by_abort_and_no_backfill():
    raw = {}
    mark = s.hunt_start(raw, 32, T0)
    assert mark == {"v":1, "encounterId":32, "protected":True, "eligible":True}
    old = {"revision":31, "battle":{"hp":0,"status":"defeat"}}
    assert s.hunt_result(raw, old, "defeat", T0, 7) is None
    abort = s.hunt_result(raw, {s.MARK:mark, "revision":32}, "retreated", T0)
    assert abort["sparks"] == 5 and not abort["safeCompleted"]
    state = s.hunt_result({s.KEY:abort}, {s.MARK:mark | {"encounterId":34},
                                        "revision":35, "battle":{"hp":0, "status":"defeat"}},
                          "defeat", T0, 7)
    assert state["safeCompleted"] and state["sparks"] == 5
    assert s.hunt_start({s.KEY:state}, 37, T0)["protected"] is False


@pytest.mark.parametrize("hp,previous", [(7,8),(0,0),(None,6),(False,4)])
def test_no_fatal_inference_from_status_without_trusted_health_transition(hp, previous):
    raw = {s.KEY:{**s.initial(), "safeCompleted":True}}
    save = {"revision":2,s.MARK:s.hunt_start(raw,1,T0),"battle":{"hp":hp,"status":"defeat"}}
    state = s.hunt_result(raw, save, "defeat", T0, previous)
    assert state["sparks"] == 5 and state["sources"]["hunt087"]["reason"] == "nonlethal_defeat"


def test_elapsed_utc_exactly_24h_not_moscow_midnight_or_long_offline_bonus():
    current = s.initial()
    for i in [1,3,5,7,9]:
        current, receipt = s.register(current, result(i))
    assert receipt["debit"] and current["sparks"] == 0 and current["zeroCycle"] == 1
    assert current["readyAt"] == T0 + 86400
    assert s.project(current, T0+1)["sparks"] == 0
    assert s.project(current, T0+86399)["sparks"] == 0
    assert s.project(current, T0+86400)["sparks"] == 1
    assert s.project(current, T0+7*86400)["sparks"] == 1
    assert current["freeRestored"] == 0 and current["sparks"] == 0
    # A hunt admitted during the shadow lock does not retroactively get a risk.
    mark = s.hunt_start({s.KEY: current}, 11, T0+5)
    assert not mark["eligible"]
    ended = s.hunt_result({s.KEY:current}, {s.MARK:mark,"revision":12,
                          "battle":{"hp":0,"status":"defeat"}}, "defeat", T0+86400, 5)
    assert ended["sparks"] == 1 and ended["freeRestored"] == 1
    assert not ended["sources"]["hunt087"]["debit"]


def test_extra_cost_is_synthetic_bounded_replay_safe_and_not_a_second_free_return():
    start = {**s.initial(), "sparks":1}
    after, cost = s.restore_extra(start, sequence=4, available_units=2, now=T0)
    assert cost == 2 and after["sparks"] == 2 and start["sparks"] == 1
    assert s.restore_extra(after, sequence=4, available_units=1000, now=T0) == (after, 0)
    assert s.restore_extra(after, sequence=5, available_units=2, now=T0) == (after, 0)
    after2, cost2 = s.restore_extra(after, sequence=5, available_units=3, now=T0)
    assert after2["sparks"] == 3 and cost2 == 3
    cap = {**after2, "sparks":5}
    assert s.restore_extra(cap, sequence=19, available_units=1000, now=T0) == (cap, 0)
    spirit = {**after2, "sparks":0, "readyAt":T0+1}
    assert s.restore_extra(spirit, sequence=19, available_units=1000, now=T0+5) == (spirit, 0)


def test_wrong_save_version_is_not_rewritten_and_clock_cannot_move_backward():
    with pytest.raises(ValueError):
        s.read({s.KEY:{"v":99, "sparks":2}})
    after, _ = s.register(s.initial(), result(1, occurred_at=T0+100))
    next_, receipt = s.register(after, result(3, occurred_at=T0))
    assert next_["asOf"] == receipt["settledAt"] == T0+100
    assert receipt["occurredAt"] == T0


def test_flag_cannot_target_remote_alias_other_database_or_query(monkeypatch):
    from sqlalchemy.engine import make_url

    monkeypatch.setattr(s.settings, "sparks090_shadow_enabled", True)
    monkeypatch.setattr(s.settings, "app_env", "development")
    for marker in ("RENDER", "RENDER_SERVICE_ID", "RENDER_GIT_COMMIT"):
        monkeypatch.delenv(marker, raising=False)
    valid = make_url("postgresql+asyncpg://test@127.0.0.1/shron_mire063_ridge067")
    assert s.enabled(valid)
    for wrong in (
        valid.set(host="192.0.2.10"),
        valid.set(host="localhost"),
        valid.set(database="other"),
        valid.set(drivername="sqlite"),
        valid.update_query_dict({"host":"192.0.2.10"}),
    ):
        assert not s.enabled(wrong)
    monkeypatch.setattr(s.settings, "app_env", "production")
    assert not s.enabled(valid)
