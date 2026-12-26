"""QA fixture for pre-QA045 isolation contracts, not game runtime.

A previously uninitialized, enrolled resident obtains an authoritative home
anchor on first snapshot. Freeze the gameplay clock (not monotonic transport
sample ordering) so unrelated view tests don't attribute elapsed recovery to
an appearance repair, training arena or craft receipt.
"""
import time
from types import SimpleNamespace
import pytest
from app.domains.world import state223


@pytest.fixture
def fixed_home_clock229(monkeypatch):
    now = int(time.time())
    monkeypatch.setattr(state223, "time", SimpleNamespace(time=lambda: now, time_ns=time.time_ns))
    return now


def initialized_legacy_home229(before, now, *, empty_legacy=False):
    """Only the exact first canonical recovery fields are expected additions."""
    return {**before, **({"resident":True} if empty_legacy else {}),
            "rest":now, "rest_h":0, "rest_s":0, "warm_fraction":0}
