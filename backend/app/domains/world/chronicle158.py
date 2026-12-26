"""Transactional, server-only projection. No client writes and no save migration."""

from __future__ import annotations

import asyncio
import json
import re
from collections.abc import Sequence

from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

from app.core.config import settings
from app.domains.world.chronicle158_lines import LINES, line
from app.models.game import Character
from app.ws.manager import ws_manager

KINDS = frozenset(LINES)
_PROFILE = re.compile(r"preset_[mf]_[a-z_]{1,25}_[0-9]{1,2}\Z")
_NOTIFY = "chronicle158_changed_huts"
_tasks: set[asyncio.Task] = set()


def actor(char: Character) -> dict:
    # Legacy accounts can still carry a Telegram first name in Character.name.
    # Only the name deliberately chosen in the character editor is public here.
    if not char.customization_completed:
        return {"id":str(char.id),"name":"Выживший","gender":None,"appearance":{}}
    from app.domains.combat.appearance_120 import combat_appearance
    preset = combat_appearance(char).get("preset")
    from app.domains.world import curse202
    gender = curse202.appearance(char)["gender"]
    display = "".join(c for c in str(char.name)[:64] if c.isprintable()).strip() or "Выживший"
    return {
        "id": str(char.id),
        "name": display,
        "gender": gender if gender in {"MALE", "FEMALE"} else None,
        "appearance": {"preset": preset} if isinstance(preset, str) and _PROFILE.fullmatch(preset) else {},
    }


@event.listens_for(Session, "after_commit")
def _published(session: Session) -> None:
    if session.in_nested_transaction():
        return
    for hut in session.info.pop(_NOTIFY, ()):
        task = asyncio.get_running_loop().create_task(ws_manager.broadcast_hut(hut, "chronicle158:update", {}))
        _tasks.add(task)
        task.add_done_callback(_tasks.discard)


@event.listens_for(Session, "after_rollback")
def _discard(session: Session) -> None:
    if not session.in_nested_transaction():
        session.info.pop(_NOTIFY, None)


async def record(db: AsyncSession, kind: str, actors: Sequence[Character], source: str, *,
                 landmark: str | None = None, subject: str | None = None, _settlement_prose: str | None = None) -> bool:
    """Write from a successful action before committing that action. No raw action text."""
    if not settings.enable_chronicle158:
        return False
    if (kind not in KINDS or not 1 <= len(actors) <= 10 or not 1 <= len(source) <= 220
            or len({c.id for c in actors}) != len(actors)):
        return False
    hut = actors[0].hut_id
    if not hut or any(c.hut_id != hut for c in actors):
        return False
    if landmark and not (
        kind in {"return","rescue"} and landmark == kind
        or kind in {"boss","victory"} and re.fullmatch(r"boss:[a-z0-9_]{1,64}", landmark)
        or kind == "rare" and re.fullmatch(r"rare:[a-z0-9_]{1,64}", landmark)
    ):
        landmark = None
    stamps = [actor(c) for c in actors]
    p = {"hut": hut, "kind": kind, "source": source, "landmark": landmark}
    await db.execute(text("""
        INSERT INTO public.shron_chronicle_state158(hut_id) VALUES (:hut) ON CONFLICT DO NOTHING
    """), p)
    # Serialize only writers for this hut, after authoritative game locks. A
    # later visible page cannot hide a prior uncommitted lower cursor.
    row = (await db.execute(text("""
        SELECT head,tallies FROM public.shron_chronicle_state158 WHERE hut_id=:hut FOR UPDATE
    """), p)).mappings().one()
    if await db.scalar(text("""
        SELECT 1 FROM public.shron_chronicle_entry158
        WHERE hut_id=:hut AND kind=:kind AND source_key=:source
    """), p):
        return False
    if landmark and await db.scalar(text("""
        SELECT 1 FROM public.shron_chronicle_entry158 WHERE hut_id=:hut AND landmark_key=:landmark
    """), p):
        p["landmark"] = None
    count = int(row["tallies"].get(kind, 0))
    # Do not publish native boss/region/item/choice IDs or arbitrary subject fields.
    inscription = (_settlement_prose if _settlement_prose is not None else
                   line(kind, count % len(LINES[kind]), [a["name"] for a in stamps], stamps[0]["gender"] or "", None))
    p.update(id=row["head"] + 1, inscription=inscription, actors=json.dumps(stamps),
             tallies=json.dumps({**row["tallies"], kind:count + 1}))
    await db.execute(text("""
        INSERT INTO public.shron_chronicle_entry158(hut_id,id,kind,source_key,landmark_key,inscription,actors)
        VALUES (:hut,:id,:kind,:source,:landmark,:inscription,CAST(:actors AS jsonb))
    """), p)
    await db.execute(text("""
        UPDATE public.shron_chronicle_state158 SET head=:id,tallies=CAST(:tallies AS jsonb) WHERE hut_id=:hut
    """), p)
    db.info.setdefault(_NOTIFY,set()).add(hut)
    return True


async def record_settlement(db, actors, source, prose):
    """Server-authored settlement entry; reuse discovery kind and stable ledger.

    No schema change or arbitrary client prose. All callers construct text from
    the trusted fixed catalogue and measured result.
    """
    if not re.fullmatch(r"needs170:[0-9a-f-]{36}:(?:start|half|finish)", source):
        raise ValueError("Invalid settlement chronicle source")
    return await record(db,"discovery",actors,source,_settlement_prose=prose)


async def page(db: AsyncSession, char: Character, section: str, kind: str | None, before: int | None) -> dict:
    filters = ["e.hut_id=:hut"]
    if section == "great":
        filters.append("e.landmark_key IS NOT NULL")
    elif section == "fallen":
        filters.append("e.kind IN ('death','return')")
    if kind:
        filters.append("e.kind=:kind")
    if before is not None:
        filters.append("e.id<:before")
    where = " AND ".join(filters)
    limit = 16
    p = {"hut": char.hut_id, "kind": kind, "before": before, "limit": limit+1}
    # One statement snapshot, including the watermark. No scans of characters/saves.
    rows = (await db.execute(text(f"""
        WITH heading AS (
          SELECT ep.started_at, coalesce(s.head,0) AS head
          FROM public.shron_chronicle_epoch158 ep
          LEFT JOIN public.shron_chronicle_state158 s ON s.hut_id=:hut
          WHERE ep.singleton
        )
        SELECT heading.started_at,heading.head,q.*
        FROM heading LEFT JOIN LATERAL (
          SELECT e.id,e.kind,e.created_at,e.inscription,e.actors,e.landmark_key,e.landmark_key IS NOT NULL AS landmark
          FROM public.shron_chronicle_entry158 e
          WHERE {where}
          ORDER BY e.id DESC LIMIT :limit
        ) q ON true
        ORDER BY q.id DESC NULLS LAST
    """), p)).mappings().all()
    first = rows[0]
    from app.domains.narrative import bestiary084
    observations = char.bestiary084 or {}
    def recognized(entry):
        key = entry["landmark_key"] or ""
        if not key.startswith("boss:"):
            return {}
        code = key.removeprefix("boss:")
        profile = bestiary084.PROFILES.get(code)
        if profile and (observations.get(code) or {}).get("encounters",0) > 0:
            return {"subject":profile.title}
        return {}

    entries = [{
        "id": str(e["id"]), "kind":e["kind"], "text":e["inscription"],
        "createdAt":e["created_at"].isoformat(), "landmark":e["landmark"], "actors":e["actors"], **recognized(e),
    } for e in rows[:limit] if e["id"] is not None]
    return {"hutId":str(char.hut_id), "startedAt":first["started_at"].isoformat(),
            "headId":str(first["head"]), "entries":entries,
            "nextCursor": entries[-1]["id"] if len(rows)>limit else None}
