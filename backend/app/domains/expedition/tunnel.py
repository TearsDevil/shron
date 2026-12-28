from __future__ import annotations

from app.domains.world import grave173
import random
import uuid
from datetime import datetime, timezone
from typing import Any, Literal
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.game_data import game_data_manager
from app.core.redis import redis_lock
from app.domains.combat.service import grant_item_to_character
from app.models.game import Character, CharacterStatus, Hut, HutPhase, HutRoom, Item, NightDuty
from app.ws.manager import ws_manager
TunnelAction = Literal["FORAGE_NIGHT", "SABOTAGE_LEADER"]
async def execute_night_tunnel_sortie(
    db: AsyncSession,
    char_id: uuid.UUID,
    action: TunnelAction,
    *, operation_id: uuid.UUID | None = None, expected_day: int | None = None,
) -> dict[str, Any]:
    tunnel_cfg = game_data_manager.current.monsters_bosses.tunnel
    char = (await db.execute(select(Character).where(Character.id == char_id))).scalar_one_or_none()
    if not char:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Персонаж не найден")
    async with redis_lock(f"hut:tunnel:{char.hut_id}", ttl_ms=5000) as acquired:
        if not acquired:
            raise HTTPException(409, "Вылазка уже рассчитывается")
        hut = (await db.execute(select(Hut).where(Hut.id == char.hut_id).with_for_update())).scalar_one_or_none()
        if not hut or hut.phase != HutPhase.NIGHT:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Тайный Подкоп используют только под покровом Ночи",
            )
        char = await db.scalar(select(Character).where(Character.id == char_id).with_for_update()
                               .execution_options(populate_existing=True))
        if char is None or char.hut_id != hut.id:
            raise HTTPException(409,"Состав избы изменился")
        from app.domains.hut import siege226
        from app.domains.world import decision_memory196 as memory
        from sqlalchemy import text
        durable = siege226.enabled() or siege226.marked(hut)
        if durable:
            from app.domains.hut.service import compute_msk_cycle
            phase,day,_=compute_msk_cycle()
            if operation_id is None or expected_day != hut.day_number or day != hut.day_number or phase != HutPhase.NIGHT:
                raise HTTPException(409,"Ночная вылазка относится к другой смене. Обнови общину.")
            digest=memory.digest(["tunnel226",str(hut.id),day,action])
            previous=(await db.execute(text("""SELECT digest,response FROM public.shron_fate201_operation
                WHERE character_id=:c AND operation=:o"""),{"c":char.id,"o":operation_id})).mappings().first()
            if previous:
                if previous["digest"]!=digest:raise HTTPException(409,"Команда не совпадает")
                return previous["response"]
        cellar = (
            await db.execute(
                select(HutRoom).where(HutRoom.hut_id == hut.id, HutRoom.room_code == "cellar_1")
            )
        ).scalar_one_or_none()
        if not cellar or not cellar.is_unlocked:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Сначала отоприте люк в Сырую клеть",
            )
        from app.domains.world import life153, mire063, state223, fate201
        fate201.require_awake251(char)
        await state223.settle_home(db, char, house=hut, force=True)
        life153.ensure_alive(char.narrative or {})
        if mire063.away(char.narrative or {}) or grave173.any_away(char.narrative or {}):
            raise HTTPException(409,"Сначала вернись из расследования на старой гати")
        if (char.narrative or {}).get("edge") or char.status != CharacterStatus.IDLE or char.hp <= 20:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="С такими ранами в узкий земляной лаз не пролезть",
            )
        if char.stamina < tunnel_cfg.min_stamina:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Недостаточно выносливости (нужно минимум {tunnel_cfg.min_stamina})",
            )
        equipped = (
            await db.execute(
                select(Item).where(Item.owner_char_id == char.id, Item.equipped_slot.is_not(None))
            )
        ).scalars().all()
        forbidden_tags = set(tunnel_cfg.forbidden_weapon_tags + tunnel_cfg.forbidden_armor_tags)
        for eq in equipped:
            tags = set((eq.genetics or {}).get("tags") or [])
            if tags & forbidden_tags:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Снаряжение слишком громоздкое для Тайного Подкопа — снимите тяжёлую броню и двуручное оружие",
                )
        char.stamina = max(0, char.stamina - tunnel_cfg.stamina_cost)
        traits = char.traits or {}
        cautious_pts = int(traits.get("CAUTIOUS", 0))
        daring_pts = int(traits.get("DARING", 0))
        tunnel_lvl = max(1, int(hut.tunnel_level or 1))
        success_chance = (
            tunnel_cfg.base_success_chance
            + (tunnel_lvl - 1) * tunnel_cfg.level_bonus_per_tier
            + (tunnel_cfg.cautious_trait_bonus if cautious_pts >= 2 else 0.0)
            + (tunnel_cfg.daring_sabotage_bonus if action == "SABOTAGE_LEADER" and daring_pts >= 2 else 0.0)
        )
        succeeded = random.random() <= min(0.92, success_chance)
        bio = list(char.biography_log or [])
        loot_out: list[dict[str, Any]] = []
        sabotage_pct = 0.0
        now_iso = datetime.now(timezone.utc).isoformat()
        if succeeded:
            if action == "SABOTAGE_LEADER":
                sabotage_pct = round(
                    random.uniform(tunnel_cfg.sabotage_wave_reduction_min, tunnel_cfg.sabotage_wave_reduction_max),
                    2,
                )
                flags = dict(hut.world_flags or {})
                prev = float(flags.get("wave_sabotage_pct", 0.0))
                flags["wave_sabotage_pct"] = min(0.5, round(prev + sabotage_pct, 2))
                flags["wave_saboteur_name"] = char.name
                from app.domains.hut import siege226
                if siege226.enabled() or siege226.marked(hut):
                    # Only the actual added reduction counts, not a capped
                    # repeated sortie or a hypothetical sabotage.
                    siege226.record_sabotage(flags,hut.day_number,char,flags["wave_sabotage_pct"]-prev)
                hut.world_flags = flags
                narrative = f"{char.name} совершил ночную диверсию через подкоп и ослабил вожака волны на {int(sabotage_pct * 100)}%!"
                bio.append({"ts": now_iso, "text": "Совершил ночную диверсию через Тайный Подкоп."})
            else:
                weights = [entry.weight for entry in tunnel_cfg.night_loot_pool]
                chosen = random.choices(tunnel_cfg.night_loot_pool, weights=weights, k=1)[0]
                qty = random.randint(chosen.min_qty, chosen.max_qty)
                await grant_item_to_character(
                    db=db,
                    char_id=char.id,
                    hut_id=hut.id,
                    template_code=chosen.template_code,
                    category=chosen.category,
                    quantity=qty,
                    display_name=chosen.name,
                )
                loot_out.append({"template_code": chosen.template_code, "name": chosen.name, "quantity": qty})
                narrative = f"{char.name} вернулся из ночного подкопа с добычей: {chosen.name} ×{qty}."
                bio.append({"ts": now_iso, "text": f"Добыл в ночном подкопе: {chosen.name} ×{qty}."})
        else:
            hp_loss = random.randint(tunnel_cfg.fail_hp_loss_min, tunnel_cfg.fail_hp_loss_max)
            char.hp = max(1, char.hp - hp_loss)
            char.status = CharacterStatus.INFIRMARY
            char.night_duty = NightDuty.SLEEP
            narrative = f"У выхода из подкопа {char.name} попал в засаду (−{hp_loss} ОЗ) и угодил в лазарет."
            bio.append({"ts": now_iso, "text": "Попал в засаду у Тайного Подкопа и лёг в лазарет."})
        char.biography_log = bio[-30:]
        import time
        state223.reset_character_anchor(char, int(time.time()), interrupt_sleep=True)
        result = {
            "action": action,
            "success": succeeded,
            "narrative": narrative,
            "sabotage_pct": sabotage_pct,
            "loot": loot_out,
            "hp": char.hp,
            "stamina": char.stamina,
            "status": char.status.value,
        }
        if durable:
            await db.execute(text("""INSERT INTO public.shron_fate201_operation(character_id,operation,digest,response)
                VALUES(:c,:o,:d,CAST(:r AS jsonb))"""),{"c":char.id,"o":operation_id,"d":digest,"r":memory.canonical(result)})
        await db.commit()
        await ws_manager.broadcast_hut(hut.id, "TUNNEL_SORTIE_RESOLVED", {"char_id": str(char.id), **result})
        return result
