"""R1: versioned danger receipts and a shadow-only life projection.

No model updates, inventory calls, permission checks or network dependencies.
The caller owns the character lock, the transaction and the authoritative result.
"""
from copy import deepcopy
from dataclasses import dataclass
from enum import StrEnum
import os
import time

from app.core.config import settings
from app.domains.world import mire063

KEY = "_sparks090_shadow"
MARK = "_sparks090"
VERSION = 1
POLICY = "sparks-r1-24h"
MAX_SPARKS = 5
FREE_DELAY = 24 * 3600
EXTRA_COSTS = {2: 2, 3: 3, 4: 5, 5: 8}
TEST_DATABASE = "shron_mire063_ridge067"


class Outcome(StrEnum):
    VICTORY = "victory"
    DEFEAT = "defeat"
    RETREAT = "retreat"
    NO_CONTACT = "no_contact"
    DISCONNECTED = "disconnected"
    TECHNICAL_ERROR = "technical_error"
    REPLAY = "replay"


NON_TERMINAL = frozenset({Outcome.DISCONNECTED, Outcome.TECHNICAL_ERROR, Outcome.REPLAY})


@dataclass(frozen=True)
class Result:
    """A trusted adapter uses a monotonic encounter ID per character and source."""
    source: str
    encounter_id: int
    finish_revision: int
    occurred_at: int  # UTC Unix seconds, supplied by the server
    outcome: Outcome
    reason: str
    lethal: bool = False
    protected: bool = False
    eligible: bool = True


def server_now() -> int:
    return int(time.time())


def enabled(url) -> bool:
    # Accidental flag activation cannot opt a Render or remote DB into the experiment.
    return (settings.sparks090_shadow_enabled
            and not any(os.getenv(k) for k in ("RENDER", "RENDER_SERVICE_ID", "RENDER_GIT_COMMIT"))
            and getattr(url, "database", None) == TEST_DATABASE
            and mire063.binding_scope(url) == "isolated")


def initial() -> dict:
    return dict(v=VERSION, sparks=MAX_SPARKS, asOf=0, readyAt=None, safeCompleted=False,
                zeroCycle=0, freeRestored=0, extraRestored=0, extraSequence=0, sources={})


def _integer(value, minimum=0):
    return type(value) is int and value >= minimum


def _validate(current):
    if (not isinstance(current, dict) or type(current.get("v")) is not int or current["v"] != VERSION
        or not _integer(current.get("sparks")) or current["sparks"] > MAX_SPARKS
        or not all(_integer(current.get(k)) for k in
                   ("asOf", "zeroCycle", "freeRestored", "extraRestored", "extraSequence"))
        or type(current.get("safeCompleted")) is not bool
        or not isinstance(current.get("sources"), dict)
        or (current["sparks"] == 0 and not _integer(current.get("readyAt"), 1))
        or (current["sparks"] > 0 and current.get("readyAt") is not None)):
        raise ValueError("unrecognized shadow state")
    for entry in current["sources"].values():
        if not isinstance(entry, dict) or not _integer(entry.get("encounterId"), 1):
            raise ValueError("unrecognized source watermark")


def read(raw):
    saved = raw.get(KEY, initial())
    _validate(saved)
    return saved


def project(current, now):
    """Read-only forecast: elapsed UTC gives exactly one free spark per zero cycle."""
    _validate(current)
    if not _integer(now):
        raise ValueError("not server time")
    projected = deepcopy(current)
    now = max(current["asOf"], now)
    if projected["sparks"] == 0 and now >= projected["readyAt"]:
        projected.update(sparks=1, readyAt=None, freeRestored=current["freeRestored"] + 1)
    return projected


def register(current, event: Result):
    """Return (new shadow projection, receipt); duplicate/stale events are no-ops.

    A bounded watermark retains the latest receipt per registered source. Old
    replays never debit, even after their original receipt is no longer retained.
    Nonterminal transport observations must never replace a terminal receipt.
    """
    _validate(current)
    if not isinstance(event.outcome, Outcome):
        raise ValueError("unknown danger outcome")
    last = current["sources"].get(event.source)
    if event.outcome in NON_TERMINAL:
        return current, None
    if (not _integer(event.encounter_id, 1) or not _integer(event.finish_revision, event.encounter_id + 1)
            or not _integer(event.occurred_at)):
        raise ValueError("invalid authoritative event")
    if last and event.encounter_id <= last["encounterId"]:
        return current, last if event.encounter_id == last["encounterId"] else None
    next_ = project(current, event.occurred_at)
    at = max(event.occurred_at, current["asOf"])
    before = next_["sparks"]
    lethal = event.outcome is Outcome.DEFEAT and event.lethal
    debit = bool(lethal and not event.protected and event.eligible and before)
    if debit:
        next_["sparks"] -= 1
        if next_["sparks"] == 0:
            next_["readyAt"] = at + FREE_DELAY
            next_["zeroCycle"] += 1
    if event.protected and event.outcome in {Outcome.VICTORY, Outcome.DEFEAT}:
        next_["safeCompleted"] = True
    receipt = dict(v=VERSION, policy=POLICY, source=event.source, encounterId=event.encounter_id,
                   finishRevision=event.finish_revision, occurredAt=event.occurred_at, settledAt=at,
                   outcome=event.outcome.value, reason=event.reason, lethal=lethal,
                   protected=event.protected, eligible=event.eligible, debit=debit,
                   sparksBefore=before, sparksAfter=next_["sparks"], readyAt=next_["readyAt"])
    next_.update(asOf=at)
    next_["sources"][event.source] = receipt
    return next_, receipt


def restore_extra(current, *, sequence, available_units, now):
    """Synthetic additive action; no HTTP route and no real item or currency debit.

    A trusted simulator supplies monotonic action sequence and abstract budget.
    It debits only the returned synthetic cost, exactly once per accepted action.
    """
    if not _integer(sequence, 1) or not _integer(available_units):
        raise ValueError("invalid synthetic restoration")
    next_ = project(current, now)
    cost = EXTRA_COSTS.get(next_["sparks"] + 1)
    if (current["sparks"] == 0 or sequence <= current["extraSequence"] or cost is None
            or available_units < cost):
        return current, 0
    next_.update(sparks=next_["sparks"] + 1, extraSequence=sequence,
                 extraRestored=next_["extraRestored"] + 1, asOf=max(now, current["asOf"]))
    return next_, cost


def hunt_start(raw, next_revision, now):
    current = project(read(raw), now)
    return dict(v=VERSION, encounterId=next_revision, protected=not current["safeCompleted"],
                eligible=current["sparks"] > 0)


def hunt_result(raw, saved, status, now, previous_hp=None):
    """Adapt only the confirmed terminal branch, never HTTP/WS errors or client HP."""
    mark = saved.get(MARK)
    if not isinstance(mark, dict) or type(mark.get("v")) is not int or mark["v"] != VERSION:
        return None
    if type(mark.get("protected")) is not bool or type(mark.get("eligible")) is not bool:
        raise ValueError("invalid versioned hunt mark")
    hp = (saved.get("battle") or {}).get("hp")
    lethal = (status == "defeat" and type(hp) is int and hp == 0 and
              type(previous_hp) is int and previous_hp > 0 and
              saved["battle"].get("status") == "defeat")
    outcome, reason = {
        "victory": (Outcome.VICTORY, "battle_won"),
        "defeat": (Outcome.DEFEAT, "combat_hp_zero" if lethal else "nonlethal_defeat"),
        "retreated": (Outcome.RETREAT, "retreat"),
        "lost": (Outcome.NO_CONTACT, "trail_lost"),
        "found": (Outcome.NO_CONTACT, "trail_found"),
    }[status]
    current = read(raw)
    next_, _ = register(current, Result(
        "hunt087", mark.get("encounterId"), saved["revision"] + 1, now, outcome, reason,
        lethal=lethal, protected=mark["protected"], eligible=mark["eligible"],
    ))
    if next_ is not current:
        return next_
    return None


def hunt_view(raw, now):
    current = project(read(raw), now)
    return dict(v=VERSION, policy=POLICY, sparks=current["sparks"], spirit=current["sparks"] == 0,
                readyAt=current["readyAt"], last=current["sources"].get("hunt087"))
