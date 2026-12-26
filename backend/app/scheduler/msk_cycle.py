from __future__ import annotations
import logging
from datetime import datetime
from zoneinfo import ZoneInfo
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from sqlalchemy import or_, select
from app.bot.notifier import notify_hut_players
from app.core.config import settings
from app.core.database import AsyncSessionLocal
from app.core.game_data import game_data_manager
from app.domains.combat.service import resolve_siege_wave_for_hut
from app.domains.hut.service import compute_msk_cycle, synchronize_hut_phase, phase_may_advance
from app.models.game import Hut, HutPhase
from app.ws.manager import ws_manager
logger = logging.getLogger("skhron.scheduler")
MSK_TZ = ZoneInfo(settings.tz)
async def process_midnight_phase_switch(*, notify: bool = True, stale_only: bool = False) -> None:
    async with AsyncSessionLocal() as db:
        query = select(Hut.id)
        if stale_only:
            phase, day, _ = compute_msk_cycle()
            query = query.where(Hut.day_number <= day, or_(Hut.phase != phase, Hut.day_number != day))
        hut_ids = (await db.scalars(query)).all()
    for hut_id in hut_ids:
        async with AsyncSessionLocal() as db:
            hut = await db.scalar(select(Hut).where(Hut.id == hut_id).with_for_update())
            if hut is None:
                continue
            phase, day, _ = compute_msk_cycle()
            if not phase_may_advance(hut, phase, day):
                logger.warning("Skipping phase advancement: persisted hut/ledger is ahead of MSK clock (hut %s)", hut.id)
                continue
            phase_changed = synchronize_hut_phase(hut)
            from app.domains.hut import needs170
            needs_changed = await needs170.advance(db,hut,needs170.now())
            if not phase_changed and not needs_changed:
                continue
            await db.commit()
            if needs_changed:
                await needs170.broadcast(hut.id)
            if not phase_changed:
                continue
            await ws_manager.broadcast_hut(
                hut.id,
                "PHASE_CHANGED",
                {
                    "phase": hut.phase.value,
                    "day_number": hut.day_number,
                    # Personal regional/trust view is fetched through the snapshot.
                },
            )
            if notify:
                phase_name = "День" if hut.phase == HutPhase.DAY else "Ночь"
                await notify_hut_players(db, hut.id, f"{phase_name} в «{hut.name}». Проверьте избу в игре.")


async def process_settlement_expiry() -> None:
    from app.domains.hut import needs170
    if not needs170.enabled():
        return
    stamp=needs170.now()
    async with AsyncSessionLocal() as db:
        event=Hut.world_flags[needs170.KEY]["event"]
        hut_ids=(await db.scalars(select(Hut.id).where(
            event["status"].astext=="active", event["deadline"].as_integer()<=stamp))).all()
    for hut_id in hut_ids:
        async with AsyncSessionLocal() as db:
            hut=await db.get(Hut,hut_id,with_for_update=True)
            if hut and await needs170.advance(db,hut,stamp):
                await db.commit()
                await needs170.broadcast(hut.id)


def elapsed_wave_hours(now: datetime, hours: list[int] | tuple[int, ...]) -> list[int]:
    """Only already elapsed slots in the current MSK night, in order."""
    return sorted({int(hour) for hour in hours if int(hour) <= now.astimezone(MSK_TZ).hour})


async def process_siege_wave(wave_hour_msk: int, *, notify: bool = True,
                             expected_day: int | None = None) -> None:
    from app.domains.hut import siege226
    if siege226.enabled():
        # Fence the actual night, including a cron job which started before
        # midnight but had to wait for connection/hut locks.
        await process_midnight_phase_switch(notify=False, stale_only=True)
        phase, day, _ = compute_msk_cycle()
        if phase != HutPhase.NIGHT or (expected_day is not None and day != expected_day):
            return
        if wave_hour_msk not in elapsed_wave_hours(datetime.now(MSK_TZ), siege226.HOURS):
            return
        expected_day = day
    published = 0
    async with AsyncSessionLocal() as db:
        query = select(Hut.id).where(Hut.phase == HutPhase.NIGHT)
        if expected_day is not None:
            resolved = Hut.world_flags["resolved_waves"][str(wave_hour_msk)].as_integer()
            stored_day = Hut.world_flags[siege226.KEY]["day"].as_integer()
            query = query.where(Hut.day_number == expected_day,
                                or_(stored_day.is_(None), stored_day <= expected_day),
                                or_(resolved.is_(None), resolved != expected_day))
        hut_ids = (await db.scalars(query)).all()
    for hut_id in hut_ids:
        async with AsyncSessionLocal() as db:
            # Keep existing resolver's committed once-per-night/hour receipt.
            kwargs = {"expected_day": expected_day} if expected_day is not None else {}
            result = await resolve_siege_wave_for_hut(db, hut_id, wave_hour_msk, **kwargs)
            if result.get("skipped"):
                continue
            published += 1
            if not notify or (siege226.enabled() and not result.get("active")):
                continue
            summary = "\n".join(result["chronicle_pages"][:3])
            await notify_hut_players(db, hut_id, f"⚔️ Ночная волна ({wave_hour_msk:02d}:00 МСК)\n{summary}")
    if published:
        logger.info("MSK wave %02d reconciled for %d huts (cycle %s)", wave_hour_msk, published, expected_day)


async def restore_msk_cycle() -> None:
    # Startup may happen after several hours of Render suspension. Reconcile
    # only the actual current night; never invent an overnight loadout or
    # hand out retroactive rewards for a night which ended while suspended.
    await process_midnight_phase_switch(notify=False)
    phase, day, _ = compute_msk_cycle()
    if phase == HutPhase.NIGHT:
        for hour in elapsed_wave_hours(datetime.now(MSK_TZ), game_data_manager.current.monsters_bosses.siege_waves.wave_hours_msk):
            await process_siege_wave(hour, notify=False, expected_day=day)


async def reconcile_current_night() -> None:
    """Retry missed/failed elapsed slots while awake, including after a stall.

    No external keepalive, no paid worker. Fully missed nights are represented
    by missingHours in the morning report, rather than imaginary damage/loot.
    """
    from app.domains.hut import siege226
    if not siege226.enabled():
        return
    await process_midnight_phase_switch(notify=False, stale_only=True)
    phase, day, _ = compute_msk_cycle()
    if phase != HutPhase.NIGHT:
        return
    for hour in elapsed_wave_hours(datetime.now(MSK_TZ), siege226.HOURS):
        await process_siege_wave(hour, notify=False, expected_day=day)


class MskCycleScheduler:
    def __init__(self) -> None:
        self.scheduler = AsyncIOScheduler(timezone=MSK_TZ)
    def start(self) -> None:
        self.scheduler.add_job(
            process_midnight_phase_switch,
            CronTrigger(hour=0, minute=0, timezone=MSK_TZ),
            id="msk_midnight_phase_switch",
            replace_existing=True, coalesce=True, misfire_grace_time=300, max_instances=1,
        )
        for hour in game_data_manager.current.monsters_bosses.siege_waves.wave_hours_msk:
            self.scheduler.add_job(
                process_siege_wave,
                CronTrigger(hour=hour, minute=0, timezone=MSK_TZ),
                args=[hour],
                id=f"msk_siege_wave_{hour}",
                replace_existing=True, coalesce=True, misfire_grace_time=300, max_instances=1,
            )
        self.scheduler.add_job(
            process_settlement_expiry,
            IntervalTrigger(minutes=5, timezone=MSK_TZ),
            id="settlement170_expiry", replace_existing=True, max_instances=1,
        )
        self.scheduler.add_job(
            reconcile_current_night, IntervalTrigger(minutes=5, timezone=MSK_TZ),
            id="msk_reconcile230", replace_existing=True, coalesce=True, max_instances=1,
            misfire_grace_time=300,
        )
        self.scheduler.start()
        logger.info("Планировщик цикла МСК запущен (00:00 смена фаз; волны 03:00, 13:00, 21:00 МСК)")
    def stop(self) -> None:
        if self.scheduler.running:
            self.scheduler.shutdown(wait=False)
msk_scheduler = MskCycleScheduler()
