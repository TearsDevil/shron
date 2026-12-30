"""Authoritative custody gate for the existing Item inventory, not a second inventory.

All ordinary ORM reads (including relationship and column/aggregate selects) exclude
unavailable UUIDs. The database's independent triggers are the mutation backstop,
including old code and already-loaded/stale ORM objects. The trusted narrative command
is the only code that receives an explicit all-owned-items view. It synchronizes
the custody ledger in the SAME database transaction as the decision/receipt.

Install ops/shron201_custody.sql on isolated 201 DB **before** starting this runtime;
the guard does not depend on the story feature flag. Never turn off protection as
part of disabling a story. Rolling back to a runtime without the guard is forbidden
while any custody row is blocked, including permanent loss tombstones.
"""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
from typing import Any
from uuid import UUID

from sqlalchemy import (
    CheckConstraint, Column, ForeignKey, String, Table, delete, event, exists,
    inspect, select, update,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID as PG_UUID
from sqlalchemy.orm import Session, attributes, with_loader_criteria

from app.core.database import Base

BLOCKED = frozenset(("held", "left", "lost"))
STATES = BLOCKED | {"returned"}
TABLE_NAME = "shron_item_custody090"
ledger = Table(
    TABLE_NAME,
    Base.metadata,
    Column("item_id", PG_UUID(as_uuid=True), ForeignKey("items.id", ondelete="CASCADE"), primary_key=True),
    Column("owner_char_id", PG_UUID(as_uuid=True), nullable=False, index=True),
    Column("hut_id", PG_UUID(as_uuid=True), nullable=False),
    Column("state", String(8), nullable=False),
    Column("payload", JSONB, nullable=False),
    CheckConstraint("state IN ('held','left','lost','returned')", name="custody090_state"),
    CheckConstraint("jsonb_typeof(payload) = 'object' AND COALESCE(payload->>'state','') = state", name="custody090_payload"),
)

# Opaque internal identity (not a string or a user-provided execution option). No
# ordinary endpoint may opt out by sending a query field or request JSON.
_TOKEN = object()
_OPTION = "_trusted_custody201_access"
_item_model = None


class CustodyError(ValueError):
    """The staged authoritative outcome is inconsistent; caller must roll back."""


def available_item_predicate(cls):
    """Correlated predicate, usable in SQLAlchemy custom queries as well."""
    return ~exists(select(ledger.c.item_id).where(
        ledger.c.item_id == cls.id,
        ledger.c.state.in_(tuple(sorted(BLOCKED))),
    ))


def _filter_items(state):
    if (
        state.is_select
        and state.is_orm_statement
        and state.execution_options.get(_OPTION) is not _TOKEN
    ):
        # The ORM annotates columns such as Item.template_code, not just
        # select(Item), and includes alias and relationship-loader entities.
        # Applying also on relationship loads is intentional and fail closed.
        state.statement = state.statement.options(
            with_loader_criteria(
                _item_model, available_item_predicate(_item_model),
                include_aliases=True,
            )
        )


def install_orm_guard(item_model):
    """Called once at the end of models/game.py; applies to all Session factories."""
    global _item_model
    if _item_model is None:
        _item_model = item_model
        event.listen(Session, "do_orm_execute", _filter_items)
    elif _item_model is not item_model:
        raise RuntimeError("custody guard registered for different Item model")


def protected_item(item) -> bool:
    cat = getattr(item.category, "value", item.category)
    genetics = item.genetics or {}
    return (
        cat in ("QUEST", "RIDDLE")
        or item.template_code in {"rune_key", "starosta_key", "ancient_heartwood"}
        or bool(genetics.get("unique") or genetics.get("storyReward") or genetics.get("protected"))
        or bool((genetics.get("equipment160Meta") or {}).get("protected"))
        or bool(genetics.get("concealed"))
        or item.template_code == "wire"
    )


async def owned_items_for_custody(db, char, *, lock: bool = True):
    """Trusted server command only. Lock order: hut (if needed), char, run, Item UUIDs, ledger.

    The returned list includes unavailable own UUIDs solely so authored returns/loss
    resolve the *same* Item row. Do not use it in ordinary inventory DTOs/consumers.
    """
    Item = _item_model
    q = select(Item).where(
        Item.owner_char_id == char.id, Item.hut_id == char.hut_id,
    ).order_by(Item.id).execution_options(populate_existing=True, **{_OPTION: _TOKEN})
    if lock:
        q = q.with_for_update()
    return list((await db.scalars(q)).all())


async def _entries(db, char, *, lock: bool = True):
    q = select(ledger).where(
        ledger.c.owner_char_id == char.id,
        ledger.c.hut_id == char.hut_id,
    ).order_by(ledger.c.item_id)
    if lock:
        q = q.with_for_update()
    return {str(row["item_id"]): dict(row) for row in (await db.execute(q)).mappings()}


async def load_custody(db, char, *, lock: bool = True) -> dict[str, dict]:
    """Use after loading ordered personal item locks. Persisted ledger is authoritative."""
    return {k: deepcopy(row["payload"]) for k, row in (await _entries(db, char, lock=lock)).items()}


def _step(value: Any, field: str) -> int:
    if type(value) is not int or not 0 <= value <= 2**63 - 1:
        raise CustodyError(f"invalid custody {field}")
    return value


def _payload(source: Any) -> dict:
    if not isinstance(source, dict) or source.get("state") not in STATES:
        raise CustodyError("invalid custody state")
    slot = source.get("slot")
    if slot is not None and (not isinstance(slot, str) or len(slot) > 32):
        raise CustodyError("invalid former slot")
    code = source.get("code")
    if not isinstance(code, str) or not 1 <= len(code) <= 64:
        raise CustodyError("invalid item code")
    quantity = _step(source.get("quantity"), "quantity")
    if quantity <= 0:
        raise CustodyError("capture quantity must be positive")
    payload = {
        "state": source["state"], "slot": slot, "code": code, "quantity": quantity,
        "capture_step": _step(source.get("capture_step"), "capture step"),
        "holder": source.get("holder", "stockade"),
    }
    if payload["holder"] not in {"stockade","ferry","felix_funeral","felix_map","felix_debt"}:
        raise CustodyError("unknown holder")
    for field in ("return_step", "loss_step"):
        if field in source:
            slot_step = _step(source[field], field)
            if slot_step < payload["capture_step"]:
                raise CustodyError("custody step moved backwards")
            payload[field] = slot_step
    if payload["state"] == "lost" and "loss_step" not in payload:
        raise CustodyError("permanent loss without authored step")
    if payload["state"] == "returned" and "return_step" not in payload:
        raise CustodyError("return without authored step")
    return payload


def _legal_transition(previous: dict | None, payload: dict) -> None:
    if previous is None:
        return  # Multiple effects of one accepted action may capture then leave/return.
    old, new = previous["state"], payload["state"]
    if old == "lost" and previous != payload:
        raise CustodyError("permanently lost item cannot be changed or returned")
    if old == "left" and new not in {"left", "lost", "returned"}:
        raise CustodyError("left item must first be recovered")
    if old in BLOCKED:
        for name in ("slot", "code", "quantity", "capture_step", "holder"):
            if previous.get(name) != payload.get(name):
                raise CustodyError("blocked item's identity or capture metadata changed")
    elif payload["capture_step"] < previous["capture_step"]:
        raise CustodyError("recapture step moved backwards")


async def sync_custody(db, char, items, run_map: dict[str, dict]) -> None:
    # Returning an existing blocked UUID must write its release ledger first.
    # Protect the ordering even in another AsyncSession with autoflush enabled.
    with db.no_autoflush:
        await _sync_custody(db,char,items,run_map)


async def _sync_custody(db, char, items, run_map: dict[str, dict]) -> None:
    """Commit no data here; caller commits the accepted decision and receipt.

    * Canonical Item rows remain in place; no duplicate/synthetic gear is made.
    * DB release is written before flushing restoration, so the mutation trigger
      permits exactly returned rows; new confiscations are recorded after their
      slot was cleared and flushed.
    * Lost and left rows stay inaccessible through all ordinary readers.
    * Existing blocked rows cannot silently disappear from the supplied map.
    """
    if not isinstance(run_map, dict):
        raise CustodyError("invalid custody map")
    existing = await _entries(db, char)
    by_id = {str(i.id): i for i in items if i.id is not None}
    if any(k not in run_map for k, v in existing.items() if v["state"] in BLOCKED):
        raise CustodyError("blocked item omitted from custody map")
    transitions = []
    for raw_id, source in sorted(run_map.items()):
        try:
            ident = UUID(raw_id)
        except (ValueError, TypeError, AttributeError) as exc:
            raise CustodyError("custody requires exact item UUID") from exc
        if str(ident) != raw_id:
            raise CustodyError("noncanonical item UUID")
        payload = _payload(source)
        item = by_id.get(raw_id)
        prior = existing.get(raw_id)
        previous = prior["payload"] if prior else None
        _legal_transition(previous, payload)
        if item is None or item.owner_char_id != char.id or item.hut_id != char.hut_id:
            # Historical returned rows can be legitimately sold/salvaged after
            # a previous adventure; they are not recreated or blocked again.
            if payload["state"] == "returned" and (prior is None or prior["state"] == "returned"):
                continue
            raise CustodyError("item no longer belongs to this character and hut")
        if payload["state"] in BLOCKED:
            if protected_item(item) or item.equipped_slot is not None:
                raise CustodyError("protected or equipped item cannot be blocked")
            if item.template_code != payload["code"] or item.quantity != payload["quantity"]:
                raise CustodyError("capture does not match exact Item row")
        if previous == payload:
            continue
        transitions.append((ident, prior, payload, item))

    # A legitimate return must not overwrite a currently occupied slot; legacy
    # duplicates irrelevant to a return are not silently normalized here.
    final_blocked = {k for k, row in run_map.items() if row["state"] in BLOCKED}
    slots = Counter(i.equipped_slot for i in items
                    if i.owner_char_id == char.id and i.hut_id == char.hut_id
                    and i.quantity > 0 and str(i.id) not in final_blocked and i.equipped_slot)
    for ident, prior, payload, item in transitions:
        if prior and prior["state"] in BLOCKED and payload["state"] == "returned":
            if item.equipped_slot and slots[item.equipped_slot] > 1:
                raise CustodyError("returned slot is already occupied")

    def values(ident, payload):
        return dict(item_id=ident, owner_char_id=char.id, hut_id=char.hut_id,
                    state=payload["state"], payload=payload)

    for ident, prior, payload, _ in transitions:
        if prior and prior["state"] in BLOCKED and payload["state"] == "returned":
            await db.execute(update(ledger).where(ledger.c.item_id == ident).values(**values(ident, payload)))

    # SQLAlchemy autoflush may be disabled; explicitly flush Item updates/new
    # rows before marking an available UUID as unavailable. Old blocked UUID
    # modifications not authorized by a return are rejected by the DB trigger.
    await db.flush()

    for ident, prior, payload, _ in transitions:
        if prior and prior["state"] in BLOCKED and payload["state"] == "returned":
            continue
        if prior:
            await db.execute(update(ledger).where(ledger.c.item_id == ident).values(**values(ident, payload)))
        else:
            await db.execute(ledger.insert().values(**values(ident, payload)))

    # A same-session Character.items relationship may have been preloaded before
    # a narrative capture. Avoid stale reads without issuing orphan cascades.
    if inspect(char).attrs["items"].loaded_value is not attributes.NO_VALUE:
        attributes.set_committed_value(
            char, "items", [i for i in items if i.owner_char_id == char.id and i.hut_id == char.hut_id
                            and str(i.id) not in final_blocked],
        )


async def assert_legacy_rollback_safe(db) -> None:
    """No legacy startup/downgrade when even one unavailable UUID exists."""
    blocked = await db.scalar(select(ledger.c.item_id).where(ledger.c.state.in_(tuple(sorted(BLOCKED)))).limit(1))
    if blocked is not None:
        raise CustodyError("legacy rollback forbidden: unavailable Item UUIDs remain")
