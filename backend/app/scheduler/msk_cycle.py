from __future__ import annotations
import logging
from datetime import datetime
from zoneinfo import ZoneInfo
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from sqlalchemy import select
from app.bot.notifier import notify_hut_players
from app.core.config import settings
from app.core.database import AsyncSessionLocal
from app.core.game_data import game_data_manager
from app.domains.combat.service import resolve_siege_wave_for_hut
from app.domains.hut.service import compute_msk_cycle, synchronize_hut_phase
from app.models.game import Hut, HutPhase
from app.ws.manager import ws_manager
logger = logging.getLogger("skhron.scheduler")
MSK_TZ = ZoneInfo(settings.tz)
async def process_midnight_phase_switch(*, notify: bool = True) -> None:
    async with AsyncSessionLocal() as db:
        hut_ids = (await db.scalars(select(Hut.id))).all()
    for hut_id in hut_ids:
        async with AsyncSessionLocal() as db:
            hut = await db.scalar(select(Hut).where(Hut.id == hut_id).with_for_update())
            if hut is None:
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


async def process_siege_wave(wave_hour_msk: int, *, notify: bool = True) -> None:
    from app.domains.hut import siege226
    if siege226.enabled():
        # A restarted/missed midnight job must not apply a wave to yesterday's hut.
        await process_midnight_phase_switch(notify=False)
        if compute_msk_cycle()[0] != HutPhase.NIGHT:
            return
    async with AsyncSessionLocal() as db:
        hut_ids = (await db.scalars(select(Hut.id).where(Hut.phase == HutPhase.NIGHT))).all()
    for hut_id in hut_ids:
        async with AsyncSessionLocal() as db:
            result = await resolve_siege_wave_for_hut(db, hut_id, wave_hour_msk)
            if result.get("skipped") or not notify or (siege226.enabled() and not result.get("active")):
                continue
            summary = "\n".join(result["chronicle_pages"][:3])
            await notify_hut_players(db, hut_id, f"⚔️ Ночная волна ({wave_hour_msk:02d}:00 МСК)\n{summary}")


async def restore_msk_cycle() -> None:
    await process_midnight_phase_switch(notify=False)
    phase, _, _ = compute_msk_cycle()
    if phase == HutPhase.NIGHT:
        for hour in game_data_manager.current.monsters_bosses.siege_waves.wave_hours_msk:
            if hour <= datetime.now(MSK_TZ).hour:
                await process_siege_wave(hour, notify=False)


class MskCycleScheduler:
    def __init__(self) -> None:
        self.scheduler = AsyncIOScheduler(timezone=MSK_TZ)
    def start(self) -> None:
        self.scheduler.add_job(
            process_midnight_phase_switch,
            CronTrigger(hour=0, minute=0, timezone=MSK_TZ),
            id="msk_midnight_phase_switch",
            replace_existing=True,
        )
        for hour in game_data_manager.current.monsters_bosses.siege_waves.wave_hours_msk:
            self.scheduler.add_job(
                process_siege_wave,
                CronTrigger(hour=hour, minute=0, timezone=MSK_TZ),
                args=[hour],
                id=f"msk_siege_wave_{hour}",
                replace_existing=True,
            )
        self.scheduler.add_job(
            process_settlement_expiry,
            IntervalTrigger(minutes=5, timezone=MSK_TZ),
            id="settlement170_expiry", replace_existing=True, max_instances=1,
        )
        self.scheduler.start()
        logger.info("Планировщик цикла МСК запущен (00:00 смена фаз; волны 03:00, 13:00, 21:00 МСК)")
    def stop(self) -> None:
        if self.scheduler.running:
            self.scheduler.shutdown(wait=False)
msk_scheduler = MskCycleScheduler()
