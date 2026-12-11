from __future__ import annotations
import logging
from zoneinfo import ZoneInfo
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy import select
from app.bot.notifier import notify_hut_players
from app.core.config import settings
from app.core.database import AsyncSessionLocal
from app.core.game_data import game_data_manager
from app.domains.combat.service import resolve_siege_wave_for_hut
from app.models.game import Hut, HutPhase
from app.ws.manager import ws_manager
logger = logging.getLogger("skhron.scheduler")
MSK_TZ = ZoneInfo(settings.tz)
async def process_midnight_phase_switch() -> None:
    peddler_cfg = game_data_manager.current.monsters_bosses.peddler_day_pool
    async with AsyncSessionLocal() as db:
        huts = (await db.execute(select(Hut).with_for_update())).scalars().all()
        for hut in huts:
            if hut.phase == HutPhase.DAY:
                hut.phase = HutPhase.NIGHT
                hut.peddler_stock = {}
                msg = (
                    f"🌑 Наступила Ночь в «{hut.name}» (День {hut.day_number}). "
                    "Бродячий Коробейник ушёл до рассвета. Проверьте ночное дежурство до первой волны в 03:00 МСК!"
                )
            else:
                hut.phase = HutPhase.DAY
                hut.day_number = int(hut.day_number or 1) + 1
                hut.peddler_stock = {
                    offer.template_code: {
                        "name": offer.name,
                        "stock": offer.stock,
                        "price_code": offer.price_code,
                        "price_qty": offer.price_qty,
                    }
                    for offer in peddler_cfg
                }
                msg = (
                    f"☀️ Рассвет над «{hut.name}» — наступил День {hut.day_number}! "
                    "К крыльцу подъехал Бродячий Коробейник с ограниченным пулом дефицитного товара."
                )
            await db.commit()
            await ws_manager.broadcast_hut(
                hut.id,
                "PHASE_CHANGED",
                {
                    "phase": hut.phase.value,
                    "day_number": hut.day_number,
                    "peddler_stock": hut.peddler_stock,
                },
            )
            await notify_hut_players(db, hut.id, msg)
async def process_siege_wave(wave_hour_msk: int) -> None:
    async with AsyncSessionLocal() as db:
        night_huts = (await db.execute(select(Hut).where(Hut.phase == HutPhase.NIGHT))).scalars().all()
        for hut in night_huts:
            result = await resolve_siege_wave_for_hut(db, hut.id, wave_hour_msk)
            if result.get("skipped"):
                continue
            summary = "\n".join(result["chronicle_pages"][:3])
            await notify_hut_players(
                db,
                hut.id,
                f"⚔️ Ночная волна ({wave_hour_msk:02d}:00 МСК) в «{hut.name}»:\n{summary}",
            )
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
        for hour in (3, 13, 21):
            self.scheduler.add_job(
                process_siege_wave,
                CronTrigger(hour=hour, minute=0, timezone=MSK_TZ),
                args=[hour],
                id=f"msk_siege_wave_{hour}",
                replace_existing=True,
            )
        self.scheduler.start()
        logger.info("Планировщик цикла МСК запущен (00:00 смена фаз; волны 03:00, 13:00, 21:00 МСК)")
    def stop(self) -> None:
        if self.scheduler.running:
            self.scheduler.shutdown(wait=False)
msk_scheduler = MskCycleScheduler()
