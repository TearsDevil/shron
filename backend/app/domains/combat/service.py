from __future__ import annotations

from app.domains.world import grave173
import random
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Literal
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.game_data import game_data_manager
from app.core.redis import redis_lock
from app.models.game import Character, CharacterStatus, Hut, HutPhase, HutRoom, Item, ItemCategory, ItemRarity, NightDuty
from app.ws.manager import ws_manager
NightDutyType = Literal["DOOR_TRAPS", "WATCH_GUARD", "HEARTH_MEDIC", "SLEEP"]
@dataclass
class RaidParticipantResult:
    char_id: str
    name: str
    damage_dealt: int
    damage_taken: int
    hp_left: int
    triggered_skill: str | None
async def set_character_night_duty(
    db: AsyncSession,
    char_id: uuid.UUID,
    duty: NightDutyType,
    expected_day: int | None = None,
    expected_revision: int | None = None,
) -> dict[str, Any]:
    from app.domains.hut import siege226
    # One lock order throughout all community APIs: hut, character, items.
    hut_id = await db.scalar(select(Character.hut_id).where(Character.id == char_id))
    hut = await db.scalar(select(Hut).where(Hut.id == hut_id).with_for_update())
    new_watch = bool(hut and (siege226.enabled() or siege226.marked(hut)))
    if new_watch:
        from app.domains.hut.service import synchronize_hut_phase, compute_msk_cycle, phase_may_advance
        phase, day, _ = compute_msk_cycle()
        if expected_day != day or not phase_may_advance(hut, phase, day):
            raise HTTPException(409, "Смена дозора закончилась. Обнови общину.")
        if not siege226.enabled() and duty != "SLEEP":
            raise HTTPException(409, "Новый дозор на паузе. Можно отменить старое назначение.")
        synchronize_hut_phase(hut)
    char = (await db.execute(select(Character).where(Character.id == char_id).with_for_update().execution_options(populate_existing=True))).scalar_one_or_none()
    if not char:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Персонаж не найден")
    from app.domains.world import mire063, fate201
    fate201.require_awake251(char)
    if mire063.away(char.narrative or {}) or grave173.any_away(char.narrative or {}):
        raise HTTPException(409,"Сначала вернись из расследования на старой гати")
    if char.status == CharacterStatus.INFIRMARY and duty != "SLEEP":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Раненый персонаж в лазарете может выбрать только сон в глубине бункера",
        )
    if new_watch:
        if char.hut_id != hut.id or (duty != "SLEEP" and not siege226.eligible(char)):
            raise HTTPException(409, "Вернись к очагу после обучения и лечения.")
        flags = dict(hut.world_flags or {})
        current = flags.get(siege226.KEY,{})
        role = current.get("members",{}).get(str(char.id),{}).get("role","SLEEP") if current.get("day")==day else "SLEEP"
        rev = flags.get("community_rev", 0)
        if role != duty:
            if expected_revision != rev:
                raise HTTPException(409,"Назначение или припасы изменились. Обнови общину.")
            siege226.designate(flags, day, char, duty)
            hut.world_flags = {**flags, "community_rev": rev + 1}
    char.night_duty = NightDuty.SLEEP if new_watch else NightDuty(duty)
    await db.commit()
    await db.refresh(char)
    duty_cfg = game_data_manager.current.monsters_bosses.night_duties[duty]
    payload = {
        "char_id": str(char.id),
        "night_duty": duty,
        "duty_label": duty_cfg.label,
    }
    await ws_manager.broadcast_hut(char.hut_id, "PLAYER_STATE_CHANGED", payload)
    return payload
async def grant_item_to_character(
    db: AsyncSession,
    char_id: uuid.UUID,
    hut_id: uuid.UUID,
    template_code: str,
    category: str,
    quantity: int,
    display_name: str | None = None,
) -> None:
    if quantity <= 0:
        return
    cat_enum = ItemCategory(category)
    # Equipment variants keep canonical template codes and are independent
    # instances: never run a scalar stack lookup over several gear rows.
    existing = None
    if cat_enum in {ItemCategory.RESOURCE, ItemCategory.CONSUMABLE, ItemCategory.RIDDLE, ItemCategory.QUEST}:
        query=select(Item).where(Item.owner_char_id==char_id,Item.hut_id==hut_id,
            Item.template_code==template_code,Item.category==cat_enum)
        from app.domains.hut.stores import depositable
        from app.domains.world.custody201 import protected_item
        # The new ordinary resource grant must not enlarge an earlier unique,
        # found, rare or personalized item of the same template. Its UUID could
        # be in an independent story ledger. Keep that physical row unchanged.
        probe=Item(template_code=template_code,category=cat_enum,quantity=quantity,
            rarity=ItemRarity.COMMON,genetics={"custom_name":display_name or template_code})
        ordinary=(cat_enum==ItemCategory.RESOURCE and depositable(probe) and not protected_item(probe)
                  and (not template_code.startswith(("story_","hunt_trophy_","quest_","riddle_"))
                       or template_code=="story_buffy_coal"))
        if ordinary:
            rows=(await db.scalars(query.where(Item.rarity==ItemRarity.COMMON,Item.equipped_slot.is_(None))
                                .order_by(Item.id).with_for_update())).all()
            existing=next((row for row in rows if depositable(row) and not protected_item(row)),None)
        else:
            existing=(await db.execute(query.order_by(Item.id).limit(1).with_for_update())).scalar_one_or_none()
    if existing:
        existing.quantity += quantity
    else:
        found = Item(
            owner_char_id=char_id, hut_id=hut_id, template_code=template_code,
            category=cat_enum, quantity=quantity, durability=100,
            max_durability=100, quality_score=50, rarity=ItemRarity.COMMON,
            genetics={"custom_name": display_name or template_code, **({"storyReward":True,"protected":True} if template_code.startswith("story_buffy_") and template_code!="story_buffy_coal" else {})},
        )
        # Individual single-weapon finds only. Legacy stacks are not split or
        # converted; no magic is added to an already-owned item.
        if cat_enum == ItemCategory.WEAPON and quantity == 1:
            from app.domains.combat.fate201_magic import maybe_bind_new_weapon
            maybe_bind_new_weapon(found)
        db.add(found)
def _calc_character_combat_power(char: Character, equipped_items: list[Item], *, strict_damage: bool | None = None) -> tuple[int, str | None]:
    from app.core.config import settings
    from app.domains.world import relic252
    strict_damage = settings.enable_raid_damage249 if strict_damage is None else strict_damage
    skills = char.skills or {}
    blunt_lvl = int(skills.get("blunt_weapons", {}).get("level", 1))
    traits = char.traits or {}
    daring_pts = int(traits.get("DARING", 0))
    power = 12 + blunt_lvl * 3
    active_skill_name: str | None = None
    for item in equipped_items:
        if item.template_code in {"ridge_wind_cloak","story_buffy_swallow"} or (item.durability or 0) <= 0:
            continue
        genetics = item.genetics or {}
        exact=relic252.exact_stats(item)
        if exact is not None and not exact:continue
        from app.domains.crafting import cudgel266
        stats = exact if exact is not None else cudgel266.stats_with_trait(item,genetics.get("stats") or {})
        # A non-damaging accessory is not another weapon. Legacy weapon rows
        # without genetics retain their historical 4–8 fallback; explicit
        # damage on a tool/accessory (e.g. a torch) remains meaningful.
        if (not strict_damage and exact is None) or item.category == ItemCategory.WEAPON or any(int(stats.get(k) or 0) > 0 for k in ("dmg_min", "dmg_max")):
            dmg_min = int(stats.get("dmg_min", 4))
            dmg_max = int(stats.get("dmg_max", 8))
            power += random.randint(dmg_min, max(dmg_min, dmg_max))
        skill=genetics.get("active_skill")
        # A paid 201 seal must never receive the old automatic raid rune bonus.
        # Preserve old native mapping exactly; reject malformed legacy strings safely.
        if isinstance(skill,dict) and skill and "incantation090" not in genetics and not active_skill_name:
            active_skill_name = str(skill.get("code", "Древний заговор"))
    if daring_pts >= 2:
        power = int(power * 1.12)
    return power, active_skill_name
async def resolve_siege_wave_for_hut(
    db: AsyncSession,
    hut_id: uuid.UUID,
    wave_hour_msk: int,
    *, expected_day: int | None = None,
) -> dict[str, Any]:
    from app.domains.world import curse202
    cfg = game_data_manager.current.monsters_bosses
    siege_cfg = cfg.siege_waves
    duties_cfg = cfg.night_duties
    async with redis_lock(f"hut:siege:{hut_id}", ttl_ms=10000) as acquired:
        if not acquired:
            return {"skipped": True}
        hut = (await db.execute(select(Hut).where(Hut.id == hut_id).with_for_update())).scalar_one_or_none()
        if not hut or hut.phase != HutPhase.NIGHT or (expected_day is not None and hut.day_number != expected_day):
            return {"skipped": True}
        if expected_day is not None:
            # Waiting for the hut lock may straddle midnight. A stale persisted
            # phase alone must never authorize an expired wave's new writes.
            from app.domains.hut.service import compute_msk_cycle,phase_may_advance
            actual_phase,actual_day,_=compute_msk_cycle()
            if actual_phase != HutPhase.NIGHT or actual_day != expected_day or not phase_may_advance(hut,actual_phase,actual_day):
                return {"skipped": True}
        rooms = (await db.execute(select(HutRoom).where(HutRoom.hut_id == hut_id))).scalars().all()
        unlocked_count = sum(1 for r in rooms if r.is_unlocked)
        chars = (
            await db.execute(select(Character).where(Character.hut_id == hut_id, Character.onboarding_step >= 5).with_for_update())
        ).scalars().all()
        if not chars:
            return {"skipped": True}
        items = (
            await db.execute(
                select(Item)
                .where(Item.hut_id == hut_id, Item.equipped_slot.is_not(None))
                .with_for_update()
            )
        ).scalars().all()
        items_by_char: dict[uuid.UUID, list[Item]] = {}
        for it in items:
            if it.owner_char_id:
                items_by_char.setdefault(it.owner_char_id, []).append(it)
        from app.domains.world import relic252
        for c in chars:relic252.bind(c,items_by_char.get(c.id,[]))
        mult = siege_cfg.wave_multipliers.get(str(wave_hour_msk), 1.0)
        raw_threat = int((siege_cfg.base_wave_power + unlocked_count * siege_cfg.power_per_unlocked_room) * mult)
        world_flags = dict(hut.world_flags or {})
        resolved = dict(world_flags.get("resolved_waves", {}))
        wave_key = str(wave_hour_msk)
        if resolved.get(wave_key) == hut.day_number:
            return {"skipped": True}
        resolved[wave_key] = hut.day_number
        world_flags["resolved_waves"] = resolved
        sabotage_pct = float(world_flags.pop("wave_sabotage_pct", 0.0))
        saboteur_name = world_flags.pop("wave_saboteur_name", None)
        from app.domains.hut import siege226, night230
        if siege226.enabled() or siege226.marked(hut):
            book = siege226.ensure(world_flags, hut.day_number)
            by_id = {str(c.id): c for c in chars}
            members = {}
            roles = {}
            # Read real medicine stock under the existing actor row locks.
            # It is a preparedness bonus, not an automatic consumable spend.
            medics=[c.id for c in chars if book["members"].get(str(c.id),{}).get("role")=="HEARTH_MEDIC"]
            meds_by_char={}
            if medics:
                medicine=(await db.scalars(select(Item).where(Item.owner_char_id.in_(medics),
                    Item.category==ItemCategory.CONSUMABLE).with_for_update())).all()
                for item in medicine: meds_by_char.setdefault(item.owner_char_id,[]).append(item)
            for cid, record in book["members"].items():
                c = by_id.get(cid)
                if c is None:
                    continue
                # Previously purchased preparations survive a player's departure.
                # Physical duty is performed only by eligible residents, without
                # pretending an absent player consented to a live combat.
                supplies = min(16, 3 * record.get("fuel", 0) + record.get("repair", 0)//3)
                power = siege226.role_score(record["role"], c, items_by_char.get(c.id, []), duties_cfg,
                    supplies=meds_by_char.get(c.id,[]),door=hut.door_hp,maximum=hut.door_max_hp) if await siege226.available_for_role(db,c) else 0
                if power>0: roles[cid]=(record["role"], power)
                members[cid] = {"power": supplies + power}
            report = siege226.wave(book, hour=wave_hour_msk,members=members,door=hut.door_hp,
                                    maximum=hut.door_max_hp,base=siege_cfg.base_wave_power,
                                    rooms=unlocked_count,power_per_room=siege_cfg.power_per_unlocked_room,
                                    multiplier=mult,sabotage=sabotage_pct,population=len(chars))
            if report.get("skipped"):
                return report
            from app.domains.world import buffy245_rewards
            # Existing hut + character locks: finite protection offsets actual
            # structural damage, never creates negative damage or free repair.
            buffy_notes = {}
            for cid in sorted(by_id):
                c=by_id[cid];raw=dict(c.narrative or {});notes=[]
                spared=buffy245_rewards.night_help(raw,hut.day_number,report["damage"]) if cid in roles else 0
                if spared:
                    report["damage"]-=spared;report["doorAfter"]+=spared
                    notes.append(f"Домовые задержали нападавших: дверь сохранила {spared} прочности.")
                if cid in roles:
                    from app.domains.world import buffy246_rewards
                    early,warning=buffy246_rewards.warning(raw,report["damage"])
                    if warning:
                        report["damage"]-=early;report["doorAfter"]+=early
                        notes.append(f"{warning} Дверь сохранила {early} прочности.")
                if buffy245_rewards.consume(raw,"mat_joke"):
                    notes.append("Борислав попросил коврик у двери и сделал вид, что всю ночь сторожил сам.")
                if raw!=(c.narrative or {}):c.narrative=raw
                if notes:
                    buffy_notes[cid]=notes
                    c.biography_log=[*(c.biography_log or []),{"ts":f"{hut.day_number}/{wave_hour_msk}","text":" ".join(notes)}][-30:]
            if buffy_notes:report["buffy245"]=buffy_notes
            hut.door_hp = report["doorAfter"]
            report["resolvedAt"] = datetime.now(timezone.utc).isoformat()
            report["personal"] = {}
            for cid,(role,power) in roles.items():
                from app.core.config import settings
                if not settings.enable_night230:
                    report["personal"][cid] = {"role":role,"power":power,"xp":0,"practice":0,"rewards":{}}
                    continue
                report["personal"][cid] = await night230.settle_role(
                    db,hut,by_id[cid],hut.day_number,wave_hour_msk,role,power,report["held"])
            if not report["active"]:
                summary = f"{report['enemy']}: у стен слышали шорох. Дозор не собран; дверь потеряла {report['damage']} прочности, припасы целы."
            elif report["held"]:
                summary = f"{report['enemy']}: заготовки дозора выручили, огонь под защитой."
            else:
                summary = f"{report['enemy']}: весь натиск не отбит; дверь потеряла {report['damage']} прочности, ларь цел."
            if report["sabotagePercent"]:
                summary += f" Диверсия ослабила натиск на {report['sabotagePercent']}%."
            line=f"Ночь {hut.day_number} · {wave_hour_msk:02d}:00 · {summary}"
            hut.world_flags={**world_flags,"community_rev":world_flags.get("community_rev",0)+1,
                             "chronicle":[line,*world_flags.get("chronicle",[])[:11]]}
            for cid, score in report["scores"].items():
                resident=by_id[cid]
                resident.biography_log=[*(resident.biography_log or []),
                    {"ts":f"{hut.day_number}/{wave_hour_msk}","text":f"{summary} Личный вклад: {score}."}][-30:]
            payload={"wave_hour_msk":wave_hour_msk,"threat":report["threat"],"defense":report["defense"],
                     "damage":report["damage"],"resolvedAt":report["resolvedAt"],
                     "door_hp":hut.door_hp,"door_max_hp":hut.door_max_hp,"plundered":{},
                     "chronicle_pages":[summary],"active":report["active"]}
            await db.commit()
            await ws_manager.broadcast_hut(hut_id,"SIEGE_WAVE_RESOLVED",payload)
            return payload
        hut.world_flags = world_flags
        effective_threat = max(15, int(raw_threat * (1.0 - sabotage_pct)))
        chronicle_lines: list[str] = [
            f"Ночная стража ({wave_hour_msk:02d}:00 МСК). Из чёрного леса к стенам подступила орда (натиск: {effective_threat})."
        ]
        if sabotage_pct > 0 and saboteur_name:
            chronicle_lines.append(
                f"Диверсия через подкоп дала плоды: {saboteur_name} ослабил натиск на {int(sabotage_pct * 100)}%."
            )
        from app.domains.world import hunt087, mire063
        total_defense = 0
        door_repaired = 0
        medics_count = 0
        guards: list[Character] = []
        from app.domains.world import state223
        import time
        wave_stamp = int(time.time())
        before_wave = {}
        for c in chars:
            raw=c.narrative or {}
            if raw.get("edge") or mire063.away(raw) or hunt087.away(raw) or grave173.any_away(raw):
                continue
            await state223.settle_home(db, c, house=hut, now=wave_stamp, force=True)
            before_wave[c.id] = (c.hp, c.stamina)
            raw = c.narrative or {}
            if raw.get("defense") and c.onboarding_step>=5:
                total_defense+=raw["defense"]
                chronicle_lines.append(f"{c.name} подготовил укрепления (+{raw['defense']}).")
                c.narrative={**raw,"defense":0}
            duty: NightDutyType = ("SLEEP" if raw.get("bed_sleep_until") else c.night_duty.value if isinstance(c.night_duty, NightDuty) else str(c.night_duty or "SLEEP"))  # type: ignore[assignment]
            d_cfg = duties_cfg[duty]
            skills = c.skills or {}
            hk_lvl = int(skills.get("housekeeping", {}).get("level", 1))
            if duty == "DOOR_TRAPS":
                repair = int(d_cfg.base_door_repair + hk_lvl * d_cfg.housekeeping_scale)
                trap_dmg = d_cfg.trap_damage_base + hk_lvl * 2
                door_repaired += repair
                total_defense += trap_dmg
                c.stamina = max(0, c.stamina + curse202.stamina(c,-d_cfg.stamina_cost))
                chronicle_lines.append(
                    f"• {c.name} у дубовой двери подпёр засовы (+{repair} прочности) и обварил крыльцо кипятком (−{trap_dmg} натиска)."
                )
            elif duty == "WATCH_GUARD":
                c_power, skill_used = _calc_character_combat_power(c, curse202.suppress_weapon(c,items_by_char.get(c.id, [])), strict_damage=False)
                guard_score = d_cfg.base_defense_power + c_power
                total_defense += guard_score
                guards.append(c)
                c.stamina = max(0, c.stamina + curse202.stamina(c,-d_cfg.stamina_cost))
                for eq in curse202.suppress_weapon(c,items_by_char.get(c.id, [])):
                    if eq.category == ItemCategory.WEAPON and eq.equipped_slot == "MAIN_HAND":
                        eq.durability = max(0, (eq.durability or 0) - curse202.wear(c,d_cfg.weapon_wear_on_wave))
                skill_note = f", пустив в ход «{skill_used}»" if skill_used else ""
                chronicle_lines.append(
                    f"• {c.name} встал в сенях с оружием наперевес{skill_note} (отбил {guard_score} натиска)."
                )
            elif duty == "HEARTH_MEDIC":
                medics_count += 1
                c.stamina = max(0, c.stamina + curse202.stamina(c,-d_cfg.stamina_cost))
                chronicle_lines.append(f"• {c.name} держал жар в печи и грел отвары для раненых дозорных.")
            else:
                c.stamina = min(c.max_stamina, c.stamina + curse202.recover(c,d_cfg.stamina_restore))
                c.hp = min(c.max_hp, c.hp + d_cfg.hp_restore)
                if c.status == CharacterStatus.INFIRMARY and c.hp >= int(c.max_hp * 0.6):
                    c.status = CharacterStatus.IDLE
                chronicle_lines.append(f"• {c.name} проспал волну в глубине схрона.")
        if medics_count > 0 and guards:
            heal_each = duties_cfg["HEARTH_MEDIC"].heal_per_guard * medics_count
            for g in guards:
                g.hp = min(g.max_hp, g.hp + heal_each)
        hut.door_hp = min(hut.door_max_hp, hut.door_hp + door_repaired)
        unblocked_damage = max(0, effective_threat - total_defense)
        plundered: dict[str, int] = {}
        if unblocked_damage == 0:
            chronicle_lines.append("Нечисть обломала когти о дубовые доски и отступила. Изба выстояла!")
        else:
            hut.door_hp = max(0, hut.door_hp - unblocked_damage)
            chronicle_lines.append(
                f"Твари прорвали заслон и разнесли дверь на {unblocked_damage} ед. (осталось {hut.door_hp}/{hut.door_max_hp})."
            )
            for g in guards:
                dmg = max(5, unblocked_damage // max(1, len(guards)))
                g.hp = max(1, g.hp - curse202.damage(g,dmg))
                for eq in items_by_char.get(g.id, []):
                    if eq.category == ItemCategory.ARMOR and eq.equipped_slot == "BODY":
                        eq.durability = max(0, (eq.durability or 0) - curse202.wear(g,duties_cfg["WATCH_GUARD"].weapon_wear_on_wave))
                if g.hp <= 15:
                    g.status = CharacterStatus.INFIRMARY
            if hut.door_hp == 0:
                storage = dict(hut.shared_storage or {})
                for res_code in siege_cfg.plunderable_resources:
                    cur = int(storage.get(res_code, 0))
                    if cur > 0:
                        lost = max(1, int(cur * siege_cfg.breach_plunder_ratio))
                        if len(chars) == 1:
                            lost = min(lost, cur - 1)
                            if not lost:
                                continue
                        storage[res_code] = max(0, cur - lost)
                        plundered[res_code] = lost
                hut.shared_storage = storage
                chronicle_lines.append(
                    "Дверь слетела с петель! Нечисть утащила часть припасов из общего ларя."
                    if plundered
                    else "Дверь выбита. Оставшиеся запасы уцелели."
                )
        for c in chars:
            if c.id in before_wave:
                hp, stamina = before_wave[c.id]
                if c.hp < hp or c.stamina < stamina:
                    state223.reset_character_anchor(c,wave_stamp)
        report = f"Ночь {hut.day_number} · {wave_hour_msk:02d}:00 · защита {total_defense}, натиск {effective_threat} · дверь {hut.door_hp}/{hut.door_max_hp}"
        if plundered:
            report += f" · потеряно из ларя {sum(plundered.values())}"
        hut.world_flags = {**world_flags, "community_rev": world_flags.get("community_rev", 0) + 1,
                           "chronicle": [report, *world_flags.get("chronicle", [])[:11]]}
        for resident in chars:
            resident.biography_log=[*resident.biography_log,{"ts":f"{hut.day_number}/{wave_hour_msk}",
                "text":f"Дозор {wave_hour_msk:02d}:00 · защита {total_defense}, натиск {effective_threat}, дверь {hut.door_hp}."}]
        await db.commit()
        result_payload = {
            "wave_hour_msk": wave_hour_msk,
            "threat": effective_threat,
            "defense": total_defense,
            "door_hp": hut.door_hp,
            "door_max_hp": hut.door_max_hp,
            "plundered": plundered,
            "chronicle_pages": chronicle_lines,
        }
        await ws_manager.broadcast_hut(hut_id, "SIEGE_WAVE_RESOLVED", result_payload)
        return result_payload
async def run_cooperative_raid(
    db: AsyncSession,
    hut_id: uuid.UUID,
    boss_code: str,
    participant_char_ids: list[uuid.UUID],
    *, operation_id: uuid.UUID | None = None, initiator_id: uuid.UUID | None = None,
) -> dict[str, Any]:
    cfg = game_data_manager.current.monsters_bosses
    boss = cfg.raid_bosses.get(boss_code)
    if not boss:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Неизвестный босс рейда")
    unique_ids = list(dict.fromkeys(participant_char_ids))
    if not (boss.min_players <= len(unique_ids) <= boss.max_players):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Для рейда на «{boss.name}» нужно от {boss.min_players} до {boss.max_players} выживших",
        )
    async with redis_lock(f"hut:raid:{hut_id}", ttl_ms=10000) as acquired:
        if not acquired:
            raise HTTPException(409, "Рейд уже рассчитывается")
        hut = (await db.execute(select(Hut).where(Hut.id == hut_id).with_for_update())).scalar_one_or_none()
        if operation_id:
            from sqlalchemy import text
            from app.domains.world import decision_memory196 as memory
            if initiator_id not in unique_ids:raise HTTPException(409,"Инициатор не входит в рейд")
            actor=await db.scalar(select(Character).where(Character.id==initiator_id,Character.hut_id==hut_id).with_for_update())
            if actor is None:raise HTTPException(409,"Инициатор не найден")
            digest=memory.digest(["raid202",str(hut_id),boss_code,sorted(str(k) for k in unique_ids)])
            # Durable operation ledger keyed to the authenticated initiating
            # character. Read before phase, roster readiness, or item charges.
            previous=(await db.execute(text("""SELECT digest,response FROM public.shron_fate201_operation
                WHERE character_id=:c AND operation=:o"""),{"c":initiator_id,"o":operation_id})).mappings().first()
            if previous:
                if previous["digest"]!=digest:raise HTTPException(409,"Команда не совпадает")
                return previous["response"]
            from app.core.config import settings
            if not settings.enable_fate201:raise HTTPException(409,"Новые команды рейда недоступны")
        if not hut or hut.phase != HutPhase.NIGHT:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Кооперативные рейды на логова проводятся только в ночную фазу",
            )
        world_flags = dict(hut.world_flags)
        ready = dict(world_flags.get("raid_ready", {}))
        from app.domains.combat import fate202_raid_magic as magic
        from app.domains.world import curse202
        consent=dict(world_flags.get("raid_magic202",{}))
        from app.core.config import settings
        valid_consent={c:consent.get(str(c)) for c in unique_ids if (consent.get(str(c)) or {}).get("day")==hut.day_number} if settings.enable_fate201 else {}
        magic_used={}
        if valid_consent and operation_id is None:raise HTTPException(409,"Обнови клиент для рейда с наговором")
        if any(ready.get(str(char_id)) != hut.day_number for char_id in unique_ids):
            raise HTTPException(409, "Каждый участник должен подтвердить готовность к рейду")
        req_room = (
            await db.execute(
                select(HutRoom).where(
                    HutRoom.hut_id == hut_id,
                    HutRoom.room_code == boss.required_unlocked_room,
                )
            )
        ).scalar_one_or_none()
        if not req_room or not req_room.is_unlocked:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Тропа закрыта: расчистите ярус «{boss.required_unlocked_room}»",
            )
        chars = (
            await db.execute(
                select(Character)
                .where(Character.hut_id == hut_id, Character.id.in_(unique_ids)).execution_options(populate_existing=True)
                .with_for_update()
            )
        ).scalars().all()
        if len(chars) != len(unique_ids):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Часть участников не найдена в избе")
        from app.domains.world import life153, mire063, fate201, state223
        import time
        costs = {}
        from app.domains.world import relic252
        for c in chars:
            await relic252.load(db,c)
            await state223.settle_home(db,c,house=hut,force=True)
            fate201.ensure_not_away(c)
            fate201.require_awake251(c)
            life153.ensure_alive(c.narrative or {})
            if mire063.away(c.narrative or {}) or grave173.any_away(c.narrative or {}):
                raise HTTPException(409,"Участник расследует события на старой гати")
            if (c.narrative or {}).get("edge") or c.status != CharacterStatus.IDLE or c.hp <= 15:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"{c.name} тяжело ранен и лежит в лазарете",
                )
            cost = costs[c.id] = -curse202.stamina(c, -boss.stamina_cost)
            if c.stamina < cost:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"У {c.name} не хватает выносливости (нужно {cost})",
                )
        conditions=[Item.owner_char_id.in_(unique_ids)]
        if not valid_consent:conditions.append(Item.equipped_slot.is_not(None))
        items = (
            await db.execute(
                select(Item)
                .where(*conditions)
                .with_for_update()
            )
        ).scalars().all()
        items_by_char: dict[uuid.UUID, list[Item]] = {}
        for it in items:
            if it.owner_char_id:
                items_by_char.setdefault(it.owner_char_id, []).append(it)
        all_by_char=items_by_char
        items_by_char={cid:[row for row in rows if row.equipped_slot] for cid,rows in all_by_char.items()}
        for c in chars:relic252.bind(c,all_by_char.get(c.id,[]))
        axes={c.id:relic252.trigger_snapshot(c,curse202.suppress_weapon(c,items_by_char.get(c.id,[])),"250_axe") for c in chars}
        chronicle: list[str] = [boss.chronicle_intro]
        boss_hp = boss.hp
        damage_by_char = {c.id: 0 for c in chars}
        taken_by_char = {c.id: 0 for c in chars}
        skills_triggered: dict[uuid.UUID, str | None] = {c.id: None for c in chars}
        for c in chars:
            c.stamina -= costs[c.id]
        for round_num in range(1, 7):
            if boss_hp <= 0:
                break
            alive = [c for c in chars if c.hp > 10]
            if not alive:
                break
            round_dmg = 0
            for c in alive:
                pwr, active_skill = _calc_character_combat_power(c, curse202.suppress_weapon(c,items_by_char.get(c.id, [])))
                net_dmg = max(4, pwr - boss.armor // 2)
                if active_skill and round_num in (2, 4) and not skills_triggered[c.id]:
                    net_dmg = int(net_dmg * 1.65)
                    skills_triggered[c.id] = active_skill
                    chronicle.append(
                        f"Раунд {round_num}: у {c.name} вспыхнула руна «{active_skill}» — удар на {net_dmg}!"
                    )
                if c.id not in magic_used:
                    proc=await magic.cast(db,c,all_by_char.get(c.id,[]),valid_consent.get(c.id),{"force"})
                    if proc:
                        magic_used[c.id]=proc; net_dmg+=3;chronicle.append(f"{c.name}: {proc['label']}.")
                round_dmg += net_dmg
                damage_by_char[c.id] += net_dmg
            boss_hp = max(0, boss_hp - round_dmg)
            if boss_hp <= 0:
                break
            target = random.choice(alive)
            morok_triggered = "mavka" in boss.adds and random.random() < 0.18
            if morok_triggered and len(alive) > 1:
                ally = random.choice([x for x in alive if x.id != target.id])
                friendly_hit = random.randint(10, 18)
                ally.hp = max(1, ally.hp - friendly_hit)
                taken_by_char[ally.id] += friendly_hit
                chronicle.append(
                    f"Раунд {round_num}: болотный Морок затуманил глаза {target.name} — удар пришёлся по {ally.name} (−{friendly_hit} ОЗ)!"
                )
            else:
                boss_hit = max(8, boss.attack - random.randint(0, 8))
                if target.id not in magic_used:
                    proc=await magic.cast(db,target,all_by_char.get(target.id,[]),valid_consent.get(target.id),{"guard","ward"})
                    if proc:
                        magic_used[target.id]=proc;boss_hit=max(0,boss_hit-4);chronicle.append(f"{target.name}: {proc['label']}.")
                boss_hit=curse202.damage(target,boss_hit)
                target.hp = max(1, target.hp - boss_hit)
                taken_by_char[target.id] += boss_hit
                chronicle.append(f"Раунд {round_num}: {boss.name} зацепил {target.name} на {boss_hit} ОЗ.")
        victory = boss_hp <= 0
        loot_awarded: list[dict[str, Any]] = []
        stamp = int(time.time())
        for c in chars:
            state223.reset_character_anchor(c,stamp,interrupt_sleep=True)
            for eq in items_by_char.get(c.id, []):
                if ((damage_by_char[c.id] and not curse202.no_weapon(c) and eq.category == ItemCategory.WEAPON and eq.equipped_slot == "MAIN_HAND")
                        or (taken_by_char[c.id] and eq.category == ItemCategory.ARMOR and eq.equipped_slot == "BODY")):
                    eq.durability = max(0, (eq.durability or 0) - curse202.wear(c,8 if victory else 14))
            if damage_by_char[c.id] and (relic_note:=relic252.trigger(c,axes[c.id])):chronicle.append(relic_note)
            if c.hp <= 15:
                c.status = CharacterStatus.INFIRMARY
            bio = list(c.biography_log or [])
            bio.append(
                {
                    "ts": datetime.now(timezone.utc).isoformat(),
                    "text": f"{'Одолел' if victory else 'Отступил от'} «{boss.name}» в ночном рейде.",
                }
            )
            c.biography_log = bio[-30:]
        if victory:
            from app.domains.world import xp203
            for char in chars:
                await xp203.award(db,char,"boss","raid:"+boss_code)
            chronicle.append(f"{boss.name} повержен! Отряд собрал трофеи.")
            for idx, drop in enumerate(boss.guaranteed_loot):
                qty = random.randint(drop.qty[0], drop.qty[1])
                recipient = chars[idx % len(chars)]
                await grant_item_to_character(
                    db=db,
                    char_id=recipient.id,
                    hut_id=hut_id,
                    template_code=drop.template_code,
                    category=drop.category,
                    quantity=qty,
                    display_name=drop.name,
                )
                loot_awarded.append(
                    {
                        "recipient": recipient.name,
                        "template_code": drop.template_code,
                        "name": drop.name,
                        "quantity": qty,
                    }
                )
        else:
            chronicle.append("Отряд отступил обратно к избе.")
        for char_id in unique_ids:
            ready.pop(str(char_id), None)
            consent.pop(str(char_id),None)
        from app.domains.hut import siege226
        if siege226.enabled():
            siege226.record_raid(world_flags, hut.day_number, chars, boss.name, victory)
        hut.world_flags = {**world_flags, "raid_ready": ready, **({"raid_magic202":consent} if consent or "raid_magic202" in world_flags else {})}
        if victory:
            from app.domains.world import chronicle158
            # The actual round resolver, membership and every hero's
            # ready flag were checked above. Record this raid boss once
            # per hut, regardless of later repeats or roster changes.
            await chronicle158.record(db, "boss", sorted(chars, key=lambda c: c.id),
                                      f"raid:{boss_code}", landmark=f"boss:raid_{boss_code}")
        payload = {
            "boss_code": boss_code,
            "boss_name": boss.name,
            "victory": victory,
            "boss_hp_left": boss_hp,
            "chronicle_pages": chronicle,
            "loot": loot_awarded,
            **({"magicReceipts202":[{"charId":str(k),**{a:b for a,b in v.items() if a!="itemId"}} for k,v in magic_used.items()]} if magic_used else {}),
            "participants": [
                RaidParticipantResult(
                    char_id=str(c.id),
                    name=c.name,
                    damage_dealt=damage_by_char[c.id],
                    damage_taken=taken_by_char[c.id],
                    hp_left=c.hp,
                    triggered_skill=skills_triggered[c.id],
                ).__dict__
                for c in chars
            ],
        }
        if operation_id:
            await db.execute(text("""INSERT INTO public.shron_fate201_operation(character_id,operation,digest,response)
                VALUES(:c,:o,:d,CAST(:r AS jsonb))"""),{"c":initiator_id,"o":operation_id,"d":digest,"r":memory.canonical(payload)})
        await db.commit()
        await ws_manager.broadcast_hut(hut_id, "RAID_COMPLETED", payload)
        return payload
