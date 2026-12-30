"""Five Sparks state machine. Callers own server time, randomness and DB transactions.

The authenticated game command must apply this after its authoritative, revision-checked
outcome and commit the outcome and narrative together. The bounded receipts are a
second line of defence, not a substitute for checking encounter identity and revision.
"""
from __future__ import annotations

import json
import math
from copy import deepcopy
from functools import lru_cache

from app.core.config import settings

KEY = "sparks153"
_HOUR = 3600
_MAX_RECEIPTS = 128
_MESSAGES = {
    "wound": "Ранение. Искра не угасла.",
    "heavy_wound": "Тяжёлая рана. Следующее поражение до выздоровления погасит искру.",
    "death": "Одна искра угасла.",
    "spirit": "Последняя искра угасла. Теперь ты в Нави.",
}


@lru_cache(maxsize=1)
def _config() -> dict:
    return json.loads((settings.game_data_dir / "sparks153.json").read_text(encoding="utf-8"))


def ritual_cost(target: int) -> dict[str, int]:
    return dict(_config()["rituals"].get(str(target), {})) if type(target) is int else {}


def _roll(value: int) -> int:
    if type(value) is not int or not 0 <= value <= 99:
        raise ValueError("A server roll must be an integer in [0,99]")
    return value


def wear_percent() -> int:
    return _config()["wear_percent"]


def loot_fraction(roll: int) -> float:
    bounds = _config()["loot_loss_percent"]
    return (bounds["minimum"] + _roll(roll) * (bounds["maximum"] - bounds["minimum"]) // 99) / 100


def _state(raw: dict | None, now: int | float) -> tuple[dict, int]:
    if type(now) not in (int, float) or not math.isfinite(now) or now < 0:
        raise ValueError("Expected server UTC epoch seconds")
    cfg = _config()
    saved = deepcopy((raw or {}).get(KEY) or {})
    if saved.get("version") not in (None, cfg["version"]):
        raise ValueError("Unknown Five Sparks save version")
    now = max(int(now), int(saved.get("updated_at", 0)))
    saved.setdefault("version", cfg["version"])
    saved.setdefault("sparks", cfg["max_sparks"])
    if saved["sparks"] and saved["sparks"] < cfg["natural_regen_cap"] and (due := saved.get("regen_at")):
        if now >= due:
            step = cfg["natural_regen_hours"] * _HOUR
            gained = min(cfg["natural_regen_cap"] - saved["sparks"], 1 + (now - due) // step)
            saved["sparks"] += gained
            if saved["sparks"] < cfg["natural_regen_cap"]:
                saved["regen_at"] = due + gained * step
            else:
                saved.pop("regen_at", None)
    # Eliminate vestigial timers on legacy saves already at/above the cap.
    if saved["sparks"] == 0 or saved["sparks"] >= cfg["natural_regen_cap"]:
        saved.pop("regen_at", None)
    if saved.get("heavy_wound_until", 0) <= now:
        saved.pop("heavy_wound_until", None)
    return saved, now


def _public(saved: dict, now: int) -> dict:
    cfg = _config()
    spirit = saved["sparks"] == 0
    return {
        "version": saved["version"], "sparks": saved["sparks"], "maxSparks": cfg["max_sparks"], "spirit": spirit,
        "returnAt": saved.get("return_at"), "regenAt": saved.get("regen_at"), "now": now,
        "naturalRegenCap": cfg["natural_regen_cap"], "naturalRegenHours": cfg["natural_regen_hours"],
        "returnHours": cfg["return_hours"], "minimumReturnHours": cfg["minimum_return_hours"],
        "heavyWoundUntil": saved.get("heavy_wound_until"), "lastOutcome": saved.get("last"),
        "commandRev": saved.get("command_rev", 0),
        "actions": [
            {"id": key, **action, "done": key in saved.get("done_actions", ())}
            for key, action in cfg["actions"].items()
        ] if spirit else [],
        "rituals": [
            {"target": int(target), "cost": dict(cost), "available": saved["sparks"] == int(target) - 1}
            for target, cost in cfg["rituals"].items()
        ],
    }


def public(raw: dict | None, *, now: int | float) -> dict:
    """Read-only projection of elapsed time; legacy saves remain sparse."""
    return _public(*_state(raw, now))


def _return(raw, saved, now, reason, *, applied=False, **fields):
    if applied:
        saved["command_rev"] = saved.get("command_rev", 0) + 1
    result = {"applied": applied, "reason": reason, "state": _public(saved, now), **fields}
    if not applied:
        return dict(raw or {}), result
    saved["updated_at"] = now
    updated={**(raw or {}), KEY: saved}
    if settings.enable_author356t:
        from app.domains.world import wisdom266
        if fields.get("lost_spark"):wisdom266.mark(updated,"spark_loss396")
        if reason in ("ritual_done","story_restored","returned"):wisdom266.mark(updated,"spark_restore396")
    return updated, result


def resolve_defeat(raw, *, now, outcome_id, encounter, roll, tutorial=False, deep_wound=False, preserve_by_ferry=False, preserve_by_buffy=False):
    """Classify a final, accepted defeat. Never call for a failed or repeated request."""
    cfg = _config()
    if encounter not in cfg["death_chance"]:
        raise ValueError("Unknown encounter risk")
    if not isinstance(outcome_id, str) or not 1 <= len(outcome_id) <= 144:
        raise ValueError("Expected an authoritative encounter or outcome key")
    roll = _roll(roll)
    saved, now = _state(raw, now)
    receipts = saved.get("outcomes", [])
    source, _, seq = outcome_id.partition(":")
    finish_revision = seq.rsplit(":", 1)[-1]
    # R1 monotonic per-source watermark: evicting old display receipts never
    # makes an old accepted terminal action eligible for a second debit.
    clocked = source in {"hunt", "mire", "ridge", "road"} and finish_revision.isdigit()
    if clocked and int(finish_revision) <= saved.get("source_watermarks", {}).get(source, -1):
        return _return(raw, saved, now, "duplicate", severity=None, lost_spark=False)
    prior = next((severity for key, severity in receipts if key == outcome_id), None)
    if prior is not None:
        # lost_spark describes this call's effect, not the previous receipt.
        return _return(raw, saved, now, "duplicate", severity=prior, lost_spark=False)
    if tutorial or encounter == "retreat":
        return _return(raw, saved, now, "protected", severity=None, lost_spark=False)
    if not saved["sparks"]:
        return _return(raw, saved, now, "spirit", severity=None, lost_spark=False)
    chance = 100 if deep_wound or saved.get("heavy_wound_until", 0) > now else cfg["death_chance"][encounter]
    if roll < chance and (preserve_by_ferry or (preserve_by_buffy and saved["sparks"] == 1)) and encounter in {"normal", "elite"}:
        # Only the paid server-side native adapter may request this. Keep the
        # original roll, authoritative receipt/watermark and the heavy-wound clock.
        severity = "heavy_wound"
        saved["heavy_wound_until"] = now + cfg["heavy_wound_hours"] * _HOUR
    elif roll < chance:
        severity = "death"
        saved["sparks"] -= 1
        saved.pop("heavy_wound_until", None)
        if saved["sparks"] == 0:
            saved["spirit_since"] = now
            saved["return_at"] = now + cfg["return_hours"] * _HOUR
            saved["done_actions"] = []
            saved.pop("regen_at", None)
        elif saved["sparks"] < cfg["natural_regen_cap"] and not saved.get("regen_at"):
            saved["regen_at"] = now + cfg["natural_regen_hours"] * _HOUR
    elif roll < chance + cfg["heavy_wound_chance_after_death_band"]:
        severity = "heavy_wound"
        saved["heavy_wound_until"] = now + cfg["heavy_wound_hours"] * _HOUR
    else:
        severity = "wound"
    saved["outcomes"] = [*receipts, [outcome_id, severity]][-_MAX_RECEIPTS:]
    if clocked:
        saved.setdefault("source_watermarks", {})[source] = int(finish_revision)
    saved["last"] = {
        "message": _MESSAGES["spirit" if not saved["sparks"] else severity],
        "dead": severity == "death", "severity": severity, "encounter": encounter, "at": now, "id": outcome_id,
    }
    return _return(raw, saved, now, severity, applied=True, severity=severity, lost_spark=severity == "death")



CITY_LOSS_KEY = "city268"


def _city_key(attempt, step):
    # Identities are minted from the server's admission and accepted
    # decision sequence, never a client-supplied arbitrary receipt.
    if (type(attempt) is not int or type(step) is not int
            or not 1 <= attempt <= 2**63-1 or not 0 <= step <= 2**63-1):
        raise ValueError("Expected monotonic city attempt and step")
    return f"city268:{attempt}:{step}"


def resolve_city_loss(raw, *, now, attempt, step):
    """One authored lethal city outcome, already revision-checked by caller.

    Reuse the native Five Sparks death and regeneration transition, not a
    second roll. The latest-attempt watermark is durable independently of
    the bounded legacy outcome display. Caller must provide monotonically
    increasing admission IDs for the character (including after re-entry).
    A fresh attempt may follow any accepted closure, but stale old attempts
    cannot debit even after resurrection, regeneration or receipt eviction.
    """
    key = _city_key(attempt, step)
    saved, stamp = _state(raw, now)
    ledger = saved.get(CITY_LOSS_KEY, {})
    previous_attempt = ledger.get("attempt", 0)
    previous_step = ledger.get("step", -1)
    same = attempt == previous_attempt
    losses = ledger.get("losses", 0) if same else 0
    if attempt < previous_attempt or (same and step <= previous_step):
        return _return(raw, saved, stamp, "duplicate", lost_spark=False,
                       city_losses=losses, city_terminal=bool(ledger.get("terminal")))
    if same and ledger.get("terminal"):
        return _return(raw, saved, stamp, "city_terminal", lost_spark=False,
                       city_losses=losses, city_terminal=True)
    if not saved["sparks"]:
        return _return(raw, saved, stamp, "spirit", lost_spark=False,
                       city_losses=losses, city_terminal=True)
    # An authored fatal outcome has already resolved all uncertain checks.
    # A fixed deep-wound transition is the native guaranteed fatal branch;
    # no Buffy/Ferry save or second combat roll is permitted from this adapter.
    updated, result = resolve_defeat(raw, now=stamp, outcome_id=key,
                                    encounter="story", roll=0, deep_wound=True)
    if not result["applied"] or not result["lost_spark"]:
        return {**updated}, {**result, "city_losses": losses,
                             "city_terminal": bool(ledger.get("terminal"))}
    losses += 1
    terminal = result["state"]["sparks"] == 0 or losses >= 3
    saved = updated[KEY]
    saved[CITY_LOSS_KEY] = {"attempt": attempt, "step": step, "losses": losses,
                           "terminal": terminal, "returned": False, "id": key}
    if not terminal:
        saved["last"]["message"] = "Одна искра угасла. Ты выжил и можешь продолжить путь."
    saved["last"]["cityLosses"] = losses
    saved["last"]["cityTerminal"] = terminal
    return updated, {**result, "state": _public(saved, stamp),
                     "city_losses": losses, "city_terminal": terminal}


def claim_city_terminal(raw, *, attempt, step):
    """Claim the one return after a committed city loss, without a debit.

    Return a copied raw state only once. The caller commits journey finish
    in the same transaction; on rollback the claim rolls back with it.
    """
    key = _city_key(attempt, step)
    saved = deepcopy((raw or {}).get(KEY) or {})
    ledger = saved.get(CITY_LOSS_KEY, {})
    if not (ledger.get("terminal") and not ledger.get("returned")
            and ledger.get("id") == key and ledger.get("attempt") == attempt
            and ledger.get("step") == step):
        return dict(raw or {}), None
    ledger["returned"] = True
    # Stored adapter outcome is ideal. The native last death is safe fallback
    # for the direct pure-state transition (no separate UI or clock advance).
    outcome = deepcopy(ledger.get("outcome") or saved.get("last") or {})
    if outcome.get("id") != key:
        return dict(raw or {}), None
    return {**(raw or {}), KEY: saved}, outcome

def spirit_action(raw, *, now, action):
    saved, now = _state(raw, now)
    cfg = _config()
    if action not in cfg["actions"]:
        return _return(raw, saved, now, "unknown_action")
    if saved["sparks"]:
        return _return(raw, saved, now, "not_spirit")
    done = saved.get("done_actions", [])
    if action in done:
        return _return(raw, saved, now, "duplicate")
    if now >= saved["return_at"]:
        return _return(raw, saved, now, "ready")
    saved["done_actions"] = [*done, action]
    earliest = saved["spirit_since"] + cfg["minimum_return_hours"] * _HOUR
    saved["return_at"] = max(earliest, saved["return_at"] - cfg["actions"][action]["hours"] * _HOUR)
    return _return(raw, saved, now, "action_done", applied=True)


def resurrect(raw, *, now):
    saved, now = _state(raw, now)
    cfg = _config()
    if saved["sparks"]:
        return _return(raw, saved, now, "not_spirit")
    if now < saved["return_at"]:
        return _return(raw, saved, now, "too_early")
    saved["sparks"] = 1
    saved["last"] = {"message": "Очаг вернул тебя к живым.", "dead": False, "at": now}
    saved["regen_at"] = now + cfg["natural_regen_hours"] * _HOUR
    for key in ("spirit_since", "return_at", "done_actions", "heavy_wound_until"):
        saved.pop(key, None)
    return _return(raw, saved, now, "resurrected", applied=True)


def ritual(raw, *, now, target):
    """A proposal for the caller: debit these costs atomically before persisting."""
    saved, now = _state(raw, now)
    cost = ritual_cost(target)
    if not cost or saved["sparks"] != target - 1:
        return _return(raw, saved, now, "ritual_unavailable")
    saved["sparks"] = target
    return _return(raw, saved, now, "ritual_done", applied=True, cost=cost)


def story_restore(raw, *, now):
    """One already-authorized story reward; the caller owns its durable claim.

    Only the living natural-regeneration band may be replenished. Existing
    pending regeneration isn't accelerated to a fourth spark and no spirit
    is resurrected by a reward. No additional public command or ritual.
    """
    saved, now = _state(raw, now)
    cfg = _config()
    if not 0 < saved["sparks"] < cfg["natural_regen_cap"]:
        return _return(raw,saved,now,"story_cap")
    saved["sparks"] += 1
    if saved["sparks"] >= cfg["natural_regen_cap"]:
        saved.pop("regen_at",None)
    else:
        saved.setdefault("regen_at", now + cfg["natural_regen_hours"] * _HOUR)
    return _return(raw,saved,now,"story_restored",applied=True)

def story_pay(raw, *, now, outcome_id):
    """Accepted explicit story sacrifice. One living spark, never final life.
    The same native save, regeneration clock and receipt fence as defeat;
    it is payment, not a fictional combat death. Caller owns operation lock."""
    saved, now = _state(raw, now)
    receipts=saved.get("outcomes",[])
    if not isinstance(outcome_id,str) or not 1<=len(outcome_id)<=144:raise ValueError("payment outcome")
    if any(key==outcome_id for key,_ in receipts):return _return(raw,saved,now,"duplicate",lost_spark=False)
    if saved["sparks"]<=1:return _return(raw,saved,now,"last_spark",lost_spark=False)
    saved["sparks"]-=1
    cfg=_config()
    if saved["sparks"]<cfg["natural_regen_cap"]:saved.setdefault("regen_at",now+cfg["natural_regen_hours"]*_HOUR)
    saved["outcomes"]=[*receipts,[outcome_id,"sacrifice"]][-_MAX_RECEIPTS:]
    saved["last"]={"message":"Одна искра отдана в уплату.","dead":False,"severity":"sacrifice","encounter":"story","at":now,"id":outcome_id}
    return _return(raw,saved,now,"sacrifice",applied=True,lost_spark=True,severity="sacrifice")
