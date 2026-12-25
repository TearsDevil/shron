from __future__ import annotations

from app.domains.world import grave173, memory175, starosta177, shrine178, leshy179, rune193
import uuid
from dataclasses import dataclass, field
from types import SimpleNamespace
from datetime import datetime, timedelta, timezone
from typing import Any
from zoneinfo import ZoneInfo
from fastapi import HTTPException, status
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.core.config import settings
from app.core.event_bus import OnboardingStepCompleted, event_bus
from app.core.game_data import GameDataSnapshot, game_data_manager
from app.models.game import (
    Character,
    CharacterGender,
    CharacterStatus,
    Hut,
    HutPhase,
    HutRoom,
    Item,
    ItemCategory,
    ItemRarity,
    NightDuty,
    User,
)
DEFAULT_ROOMS_ORDER = ("cellar_1", "butchery_2", "smeltery_3", "herbalist_4", "sanctum_5")
def compute_msk_cycle(now_utc: datetime | None = None) -> tuple[HutPhase, int, str]:
    now = now_utc or datetime.now(timezone.utc)
    msk_tz = ZoneInfo(settings.tz)
    now_msk = now.astimezone(msk_tz)
    epoch_date = datetime(2026, 12, 8, 0, 0, 0, tzinfo=msk_tz).date()
    days_since = (now_msk.date() - epoch_date).days
    phase = HutPhase.DAY if days_since % 2 == 0 else HutPhase.NIGHT
    day_number = max(1, (days_since // 2) + 1)
    next_midnight = now_msk.replace(hour=0, minute=0, second=0, microsecond=0)
    if next_midnight <= now_msk:
        next_midnight = next_midnight + timedelta(days=1)
    rem_sec = max(0, int((next_midnight - now_msk).total_seconds()))
    hh = rem_sec // 3600
    mm = (rem_sec % 3600) // 60
    return phase, day_number, f"{hh:02d}:{mm:02d} до 00:00 МСК"
import json
floors=json.loads((settings.game_data_dir/"floors.json").read_text())["floors"]


def peddler_stock_for_day(day: int | None = None) -> dict:
    from app.domains.hut.peddler168 import stock_for_day, LEGACY
    return {code: offer for code, offer in stock_for_day(compute_msk_cycle()[1] if day is None else day).items()
            if code in LEGACY}


def synchronize_hut_phase(hut: Hut) -> bool:
    from app.domains.hut import peddler168
    phase, day, _ = compute_msk_cycle()
    if hut.phase == phase and hut.day_number == day:
        return peddler168.initialize_day(hut, day) if phase == HutPhase.DAY else False
    hut.phase, hut.day_number = phase, day
    hut.peddler_stock = peddler_stock_for_day(day) if phase == HutPhase.DAY else {}
    flags = {**(hut.world_flags or {}), "raid_ready": {}}
    if phase == HutPhase.NIGHT:
        flags.pop(peddler168.KEY, None)
    hut.world_flags = flags
    if phase == HutPhase.DAY:
        peddler168.initialize_day(hut, day)
    return True


def serialize_item(item: Item) -> dict[str, Any]:
    from app.domains.crafting import equipment160, ridge_gear163, economy167
    genetics = dict(item.genetics or {})
    repair = economy167.repair_quote(item, game_data_manager.current)
    if not repair and item.template_code == ridge_gear163.CLOAK:
        repair = dict(ridge_gear163.REPAIR)  # retain legacy healthy-cloak metadata
    return {
        "id": str(item.id),
        "template_code": item.template_code,
        "name": genetics.get("custom_name") or genetics.get("name") or item.template_code,
        "category": ridge_gear163.public_category(item).value,
        "quantity": item.quantity,
        "equipped_slot": item.equipped_slot,
        **({"equip_slot": ridge_gear163.equip_slot(item), "expedition_item": True,
           }
           if item.template_code in ridge_gear163.SPECIAL else {}),
        **({"repair_cost": repair} if repair else {}),
        **({"salvage_policy": economy167.salvage_policy(item)} if item.category in economy167.GEAR else {}),
        "durability": item.durability,
        "max_durability": item.max_durability,
        "quality_score": item.quality_score,
        "rarity": item.rarity.value,
        "display_rarity": equipment160.display(item),
        "art_code": item.template_code,
        "equipment160": equipment160.metadata(item),
        "genetics": genetics,
    }
PUBLIC_APPEARANCE_FIELDS = frozenset({"customized", "preset", "hairstyle", "clothing", "headgear"})
PRESENCE_HUB_ROOMS = frozenset({"izba", "cellar_1", "butchery_2", "smeltery_3", "herbalist_4", "sanctum_5"})


def resident_location(char: Character) -> tuple[str, bool, bool]:
    """Project the current shared-room presence; no coordinates outside the hut."""
    from app.domains.world import floor172, floor174, floor176, floor194, hunt087, mire063, ridge067

    raw = char.narrative or {}
    shared = bool(raw.get("resident")) or char.onboarding_step >= 5
    status = char.status.value
    on_road = bool(raw.get("edge")) or status == "EXPEDITION" or any(
        domain.away(raw) for domain in (hunt087, mire063, ridge067, grave173, memory175, starosta177, shrine178, leshy179,rune193)
    )
    room = raw.get("room") or char.room_location
    if room==floor194.ROOM and (not floor194.enabled() or not floor194.entitlement(raw)):
        room=floor176.ROOM
    if room==floor176.ROOM and (not floor176.enabled() or not floor176.entitlement(raw)):
        room=floor174.ROOM if floor174.enabled() and floor174.entitlement(raw) else floor172.ROOM
    if room==floor174.ROOM and (not floor174.enabled() or not floor174.entitlement(raw)):
        room=floor172.ROOM if floor172.enabled() and floor172.entitlement(raw) else "cellar_1"
    if room==floor172.ROOM and (not floor172.enabled() or not floor172.entitlement(raw)):
        # Flag-off return projects the safe staircase even before the next
        # own snapshot persists the relocation.
        room="cellar_1"
    in_home = shared and room in PRESENCE_HUB_ROOMS and not on_road and status not in {"TUNNEL_NIGHT", "RAID"}
    return room, in_home, on_road


@dataclass
class ResidentEquipment182:
    """Internal query rows: retain the old public slot/code list unchanged."""
    public: list[dict[str, str]] = field(default_factory=list)
    visual_rows: list[Any] = field(default_factory=list)


async def equipped_resident_items(db: AsyncSession, char_ids: list[uuid.UUID]) -> dict[uuid.UUID, ResidentEquipment182]:
    if not char_ids:
        return {}
    # Same single, bounded equipped-only query as 152. No private bag rows,
    # item IDs, quality or full genetics loaded; read only canonical fields
    # needed to verify that the established art is actually wearable.
    rows = (await db.execute(
        select(
            Item.owner_char_id, Item.equipped_slot, Item.template_code,
            Item.category, Item.quantity, Item.durability, Item.max_durability,
            func.jsonb_typeof(Item.genetics),
            Item.genetics["custom_name"].astext, Item.genetics["name"].astext,
            Item.genetics["equipment160"].astext,
            func.jsonb_typeof(Item.genetics["equipment160Meta"]),
            Item.genetics["equipment160Meta"]["rarity"].astext,
        )
        .where(Item.owner_char_id.in_(char_ids), Item.equipped_slot.is_not(None), Item.quantity > 0)
        .order_by(Item.equipped_slot, Item.template_code)
    )).all()
    # A verified empty kit is distinct from an omitted/legacy packet.
    result = {char_id: ResidentEquipment182() for char_id in char_ids}
    for (char_id, slot, template_code, category, quantity, durability, maximum,
         genetics_type, custom_name, name, variant, variant_meta_type, variant_rarity) in rows:
        record = result[char_id]
        record.public.append({"slot": slot, "template_code": template_code})
        record.visual_rows.append(SimpleNamespace(
            equipped_slot=slot, template_code=template_code, category=category,
            quantity=quantity, durability=durability, max_durability=maximum,
            genetics={"custom_name": custom_name, "name": name, "equipment160": variant,
                      **({"equipment160Meta": {"rarity": variant_rarity}} if variant_meta_type == "object" else {})}
            if genetics_type == "object" else None,
        ))
    return result


def serialize_character_public(
    char: Character, online_ids: set[str] | list[str], equipment: list[dict[str, str]] | ResidentEquipment182 | None = None,
) -> dict[str, Any]:
    from app.ws.manager import ws_manager
    from app.domains.world import life153
    online_set = set(str(x) for x in online_ids)
    gender_val = char.gender.value if isinstance(char.gender, CharacterGender) else str(char.gender)
    room, in_home, on_road = resident_location(char)
    x, y = char.pos_x, char.pos_y
    if room == "izba":
        from app.domains.world.navigation_030 import DEFAULT_IZBA_NAVMESH, LIVING_IZBA_NAVMESH
        izba = LIVING_IZBA_NAVMESH if in_home else DEFAULT_IZBA_NAVMESH
        if not izba.is_point_walkable((x*540, y*960)):
            x, y = 185/540, 765/960
    if room == "butchery_2":
        from app.domains.world.navigation_030 import DEFAULT_BUTCHERY_2_NAVMESH as room2
        if not room2.is_point_walkable((x*540,y*960)):
            sx,sy=room2.waypoints["wp_stairs"];x,y=sx/540,sy/960
    if room == "smeltery_3":
        from app.domains.world.navigation_030 import DEFAULT_SMELTERY_3_NAVMESH as room3
        if not room3.is_point_walkable((x*540,y*960)):
            sx,sy=room3.waypoints["wp_stairs"];x,y=sx/540,sy/960
    if room == "sanctum_5":
        from app.domains.world.navigation_030 import DEFAULT_SANCTUM_5_NAVMESH as room5
        if not room5.is_point_walkable((x*540,y*960)):
            sx,sy=room5.waypoints["wp_stairs"];x,y=sx/540,sy/960
    if room == "herbalist_4":
        from app.domains.world.navigation_030 import DEFAULT_HERBALIST_4_NAVMESH as room4
        if not room4.is_point_walkable((x*540,y*960)):
            sx,sy=room4.waypoints["wp_stairs"];x,y=sx/540,sy/960
    if room == "cellar_1":
        from app.domains.world.navigation_030 import DEFAULT_CELLAR_1_NAVMESH as cellar
        if not cellar.is_point_walkable((x*540, y*960)):
            sx, sy = cellar.waypoints["wp_stairs"]
            x, y = sx/540, sy/960
    from app.domains.combat.appearance_120 import appearance_view211a
    appearance = appearance_view211a(char)
    # Only expose a canonical renderer projection on the existing hut wire;
    # private fields and raw material/genetics never leave this function.
    online = str(char.id) in online_set
    spirit = life153.spirit(char.narrative)
    visual182 = None
    if isinstance(equipment, ResidentEquipment182):
        public_equipment = equipment.public
        if online and in_home and not spirit:
            from app.domains.world.visual182 import world_kit182
            visual182 = world_kit182(char, equipment.visual_rows, public=True)
    else:
        public_equipment = equipment or []
    return {
        "id": str(char.id),
        "name": char.name,
        "gender": gender_val,
        "avatar_variant": char.avatar_variant,
        "appearance": appearance,
        "equipment": public_equipment,
        **({"visual182": visual182} if visual182 is not None else {}),
        "customization_completed": bool(char.customization_completed),
        "is_online": online,
        **({"spirit153": True} if spirit else {}),
        "away": ws_manager.away(char.hut_id,char.id),
        "on_road": on_road,
        "motion_rev": (char.narrative or {}).get("revision",0),
        "in_home": in_home,
        "room_location": room,
        "pos_x": x,
        "pos_y": y,
        "hp": char.hp,
        "max_hp": char.max_hp,
        "stamina": char.stamina,
        "max_stamina": char.max_stamina,
        "has_chill": char.has_chill,
        "status": char.status.value,
        "night_duty": char.night_duty.value,
        "onboarding_step": char.onboarding_step,
    }


async def publish_resident(db: AsyncSession, char: Character) -> None:
    """Publish a bounded room-scoped public projection only after the write commits."""
    from app.ws.manager import ws_manager

    online_ids = await ws_manager.get_online_char_ids(char.hut_id)
    if not any(peer_id != str(char.id) for peer_id in online_ids):
        return
    equipment = await equipped_resident_items(db, [char.id])
    await ws_manager.broadcast_hut(
        char.hut_id, "PLAYER_UPDATED", serialize_character_public(char, online_ids, equipment.get(char.id)),
        exclude_char_id=char.id,
    )
    from app.domains.world import map_presence154
    await map_presence154.try_publish(db, char.hut_id)


def serialize_character_private(char: Character, online_ids: set[str] | list[str]) -> dict[str, Any]:
    from app.domains.crafting import professions132
    from app.domains.world import life153

    from app.domains.combat.appearance_120 import appearance_view211a, legacy_reselection211a
    base = serialize_character_public(char, online_ids)
    items = list(char.items or [])
    base.update(
        {
            "appearance": appearance_view211a(char, private=True),
            "legacyAppearance211a": legacy_reselection211a(char),
            "skills": dict(char.skills or {}),
            "professions132": professions132.progress(char),
            "sparks153": life153.public(char.narrative),
            "traits": dict(char.traits or {}),
            "unlocked_recipes": list(char.unlocked_recipes or []),
            "expedition_ends_at": char.expedition_ends_at.isoformat() if char.expedition_ends_at else None,
            "biography_log": list(char.biography_log or []),
            "inventory": [serialize_item(it) for it in items],
        }
    )
    return base
async def _add_item_stack(
    db: AsyncSession,
    char: Character,
    snapshot: GameDataSnapshot,
    template_code: str,
    category: ItemCategory,
    quantity: int,
    fallback_name: str | None = None,
) -> None:
    if quantity <= 0:
        return
    mat_def = snapshot.get_material(template_code) if hasattr(snapshot, "get_material") else None
    riddle_def = snapshot.get_riddle(template_code) if hasattr(snapshot, "get_riddle") else None
    display_name = (
        fallback_name
        or (mat_def.name if mat_def else None)
        or (riddle_def.title if riddle_def else None)
        or template_code
    )
    if category == ItemCategory.RESOURCE:
        existing = (
            await db.execute(
                select(Item)
                .where(
                    Item.owner_char_id == char.id,
                    Item.template_code == template_code,
                    Item.category == ItemCategory.RESOURCE,
                )
                .with_for_update()
            )
        ).scalar_one_or_none()
        if existing is not None:
            existing.quantity += quantity
            return
    db.add(
        Item(
            owner_char_id=char.id,
            hut_id=char.hut_id,
            template_code=template_code,
            category=category,
            quantity=quantity,
            durability=25,
            max_durability=25,
            quality_score=50,
            rarity=ItemRarity.COMMON,
            genetics={"custom_name": display_name},
        )
    )
async def _allocate_hut_with_lock(db: AsyncSession, max_players: int) -> Hut:
    """Находит избу с местом (< max_players) или создаёт новую избу на 10 игроков."""
    huts = (await db.execute(select(Hut).order_by(Hut.created_at.asc()).with_for_update())).scalars().all()
    for hut in huts:
        count = (
            await db.execute(select(func.count(Character.id)).where(Character.hut_id == hut.id))
        ).scalar_one()
        if int(count) < max_players:
            return hut
    phase, day_number, _ = compute_msk_cycle()
    hut_idx = len(huts) + 1
    new_hut = Hut(
        name=f"Изба старосты #{hut_idx}",
        phase=phase,
        day_number=day_number,
        season_chapter=1,
        door_hp=100,
        door_max_hp=250,
        tunnel_level=1,
        shared_storage={"scrap_metal": 0, "wood_chips": 0, "rags": 0},
        peddler_stock=peddler_stock_for_day(day_number) if phase == HutPhase.DAY else {},
        world_flags={},
    )
    if phase == HutPhase.DAY:
        from app.domains.hut.peddler168 import initialize_day
        initialize_day(new_hut, day_number)
    db.add(new_hut)
    await db.flush()
    for code in DEFAULT_ROOMS_ORDER:
        stations = {"workbench": 1} if code == "cellar_1" else {}
        db.add(
            HutRoom(
                hut_id=new_hut.id,
                room_code=code,
                is_unlocked=False,
                unlock_progress={},
                stations=stations,
            )
        )
    await db.flush()
    return new_hut
def new_player_character(user_id, hut_id, first_name, snapshot):
    """Single native constructor shared by onboarding and owner-only test reset."""
    return Character(
        user_id=user_id,
        hut_id=hut_id,
        name=(first_name or "Выживший")[:64],
        gender=CharacterGender.MALE,
        avatar_variant=0,
        appearance={
            "customized": False,
            "hairstyle": "cropped",
            "clothing": "peasant_linen",
            "headgear": "none",
        },
        customization_completed=False,
        room_location="izba",
        pos_x=0.42,
        pos_y=0.68,
        hp=snapshot.balance.character.base_hp,
        max_hp=snapshot.balance.character.base_hp,
        stamina=snapshot.balance.character.base_stamina,
        max_stamina=snapshot.balance.character.base_stamina,
        has_chill=True,
        status=CharacterStatus.IDLE,
        night_duty=NightDuty.SLEEP,
        skills={"crafting": {"level": 1, "exp": 0}},
        traits={"DARING": 0, "FOLKSY": 0, "CAUTIOUS": 0, "SEER": 0},
        unlocked_recipes=[],
        onboarding_step=0,
        biography_log=[{"ts": datetime.now(timezone.utc).isoformat(), "text": "Вошёл в остывшую избу старосты."}],
    )

class HutService:
    @staticmethod
    async def get_or_create_player_session(
        db: AsyncSession,
        tg_id: int,
        username: str | None,
        first_name: str,
    ) -> tuple[uuid.UUID, Character]:
        snapshot = game_data_manager.current
        max_players = snapshot.balance.hut.max_players
        await db.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": 7214141})
        user = (await db.execute(select(User).where(User.tg_id == tg_id))).scalar_one_or_none()
        if user is None:
            user = User(tg_id=tg_id, username=username, first_name=first_name or "Выживший")
            db.add(user)
            await db.flush()
        char = (
            await db.execute(
                select(Character)
                .where(Character.user_id == user.id)
                .options(selectinload(Character.items))
            )
        ).scalar_one_or_none()
        if char is None:
            hut = await _allocate_hut_with_lock(db, max_players=max_players)
            char = new_player_character(user.id, hut.id, first_name, snapshot)
            db.add(char)
            await db.commit()
            char = (
                await db.execute(
                    select(Character)
                    .where(Character.id == char.id)
                    .options(selectinload(Character.items))
                )
            ).scalar_one()
        else:
            await db.commit()
        return user.id, char
    @staticmethod
    async def build_snapshot(
        db: AsyncSession,
        user_id: uuid.UUID,
        online_ids: set[str] | list[str],
    ) -> dict[str, Any]:
        clean_for_conversion = not (db.new or db.dirty or db.deleted)
        char = (
            await db.execute(
                select(Character)
                .where(Character.user_id == user_id)
                .options(selectinload(Character.items))
                .execution_options(populate_existing=True)
            )
        ).scalar_one_or_none()
        if char is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Персонаж не найден")
        # Small, targeted lazy conversion of old chapter gear. Only characters
        # actually carrying obsolete rows take the write lock; no global scan and
        # no rewrite of active excursions or other equipment.
        from app.domains.crafting import ridge_gear163
        if clean_for_conversion and ridge_gear163.can_convert(char) and any(ridge_gear163.needs_home_conversion(i) for i in char.items):
            locked = await db.scalar(select(Character).where(Character.id == char.id)
                .options(selectinload(Character.items)).execution_options(populate_existing=True).with_for_update())
            if locked is not None:
                char = locked
                if ridge_gear163.can_convert(char) and ridge_gear163.convert_at_home(char.items):
                    await db.commit()
        hut = (await db.execute(select(Hut).where(Hut.id == char.hut_id))).scalar_one()
        server_phase, server_day, countdown = compute_msk_cycle()
        import time as clock
        from app.domains.hut.hearth import public
        from app.domains.hut.stores import allowance, bulk_deposit_totals
        from app.domains.hut.peddler168 import public_stock, merged_stock, KEY as PEDDLER_KEY
        from app.domains.hut import needs170
        from app.domains.world import floor172, floor174, floor176, floor194, ore174
        rooms = (await db.execute(select(HutRoom).where(HutRoom.hut_id == hut.id))).scalars().all()
        residents = (await db.execute(select(Character).where(Character.hut_id == hut.id))).scalars().all()
        equipped = await equipped_resident_items(db, [resident.id for resident in residents])
        snapshot = game_data_manager.current
        narrative = snapshot.onboarding.steps.step_0_intro.narrative
        return {
            "hut": {
                "id": str(hut.id),
                "name": hut.name,
                "phase": server_phase.value,
                "day_number": server_day,
                "msk_countdown": countdown,
                "season_chapter": hut.season_chapter,
                "short_mire_174": ore174.legacy_right(char.narrative or {}, any(r.room_code=="butchery_2" and r.is_unlocked for r in rooms), char.onboarding_step),
                "short_graveyard_176": floor176.legacy_right(char.narrative or {}, any(r.room_code=="smeltery_3" and r.is_unlocked for r in rooms), char.onboarding_step),
                "floor172_enabled":floor172.enabled(),
                "floor174_enabled":floor174.enabled(),
                "floor176_enabled":floor176.enabled(),
                "floor194_enabled":floor194.enabled(),
                "next_floor":next((f for f in floors if f["id"] not in {r.room_code for r in rooms if r.is_unlocked}),None),
                "door_hp": hut.door_hp,
                "door_max_hp": hut.door_max_hp,
                "tunnel_level": hut.tunnel_level,
                "shared_storage": dict(hut.shared_storage or {}),
                "peddler_stock": public_stock(merged_stock(hut), char) if (
                    server_phase == HutPhase.DAY and hut.phase == server_phase and hut.day_number == server_day
                ) else {},
                "world_flags": {k:v for k,v in (hut.world_flags or {}).items() if k not in ("_talk", "issued053", PEDDLER_KEY, needs170.KEY)},
                "allowance": allowance(hut.world_flags or {}, hut.shared_storage or {}, char),
                "bulk_deposit_materials": bulk_deposit_totals(i for i in char.items if i.hut_id == char.hut_id) if (
                    char.onboarding_step >= 5 and resident_location(char)[1]
                ) else {},
                "hearth": public(hut.world_flags or {}, int(clock.time())),
                "max_players": snapshot.balance.hut.max_players,
                "needs170": needs170.indicator(hut),
            },
            "rooms": [
                {
                    "room_code": r.room_code,
                    "name": snapshot.world_rules.rooms[r.room_code].label,
                    "is_unlocked": r.is_unlocked,
                    "unlock_progress": dict(r.unlock_progress or {}),
                    "stations": dict(r.stations or {}),
                }
                for r in rooms
            ],
            "residents": [serialize_character_public(c, online_ids, equipped.get(c.id)) for c in residents],
            "me": serialize_character_private(char, online_ids),
            "onboarding_narrative": narrative,
        }
    @staticmethod
    async def stoke_stove(
        db: AsyncSession,
        user_id: uuid.UUID,
        choice: str,
    ) -> dict[str, Any]:
        char = (
            await db.execute(
                select(Character).where(Character.user_id == user_id).options(selectinload(Character.items)).with_for_update()
            )
        ).scalar_one_or_none()
        if char is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Персонаж не найден")
        from app.domains.world import mire063
        if mire063.away(char.narrative or {}) or grave173.any_away(char.narrative or {}):
            raise HTTPException(409,"Сначала вернись из расследования на старой гати")
        valid_choices = {"DARING", "FOLKSY", "CAUTIOUS", "SEER"}
        if choice not in valid_choices:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Некорректный вариант выбора")
        if char.narrative and char.onboarding_step == 0:
            raise HTTPException(409, "Продолжите обучение у Борислава")
        if not char.has_chill and char.onboarding_step >= 1:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="«Озноб» уже снят. Отправляйтесь к дубовой двери на разведку Опушки.",
            )
        cfg = game_data_manager.current.onboarding.steps.step_1_stove.choices[choice]
        stamina_before = char.stamina
        traits = dict(char.traits or {})
        traits[cfg.trait] = traits.get(cfg.trait, 0) + cfg.trait_delta
        char.traits = traits
        char.has_chill = False
        char.stamina = min(char.max_stamina, char.stamina + 20)
        if char.onboarding_step == 0:
            char.onboarding_step = 1
        char.biography_log = [
            *(char.biography_log or []),
            {"ts": datetime.now(timezone.utc).isoformat(), "text": cfg.biography_entry},
        ]
        from app.domains.world import decision_memory196 as memory196
        await memory196.record(db, char, scope="legacy_onboarding", location_id="izba", location_label="Изба",
            story_id="legacy_onboarding", story_label="Пробуждение", stage_id="stove", stage_label="Русская печь",
            decision_id=choice, decision_label=cfg.text, result=cfg.biography_entry + " Озноб отступил.",
            changes=[dict(kind="stamina", name="Силы", before=stamina_before, after=char.stamina, delta=char.stamina-stamina_before)]
                    if stamina_before != char.stamina else [], source="legacy_onboarding:stove")
        await db.commit()
        await event_bus.publish(
            OnboardingStepCompleted(
                hut_id=char.hut_id,
                char_id=char.id,
                step=1,
            )
        )
        return {"message": "Огонь в печи разгорелся, «Озноб» отступил."}
    @staticmethod
    async def start_scout(db: AsyncSession, user_id: uuid.UUID) -> dict[str, Any]:
        char = (
            await db.execute(
                select(Character).where(Character.user_id == user_id).with_for_update()
            )
        ).scalar_one_or_none()
        if char is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Персонаж не найден")
        from app.domains.world import mire063
        if mire063.away(char.narrative or {}) or grave173.any_away(char.narrative or {}):
            raise HTTPException(409,"Сначала вернись из расследования на старой гати")
        if char.onboarding_step != 1 or char.has_chill:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Сначала снимите «Озноб» у печи")
        if char.status != CharacterStatus.IDLE:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Вылазка уже идёт")
        sec = game_data_manager.current.balance.character.onboarding_first_expedition_seconds
        char.status = CharacterStatus.EXPEDITION
        char.expedition_ends_at = datetime.now(timezone.utc) + timedelta(seconds=sec)
        await db.commit()
        return {"status": "EXPEDITION", "duration_seconds": sec}
    @staticmethod
    async def claim_scout(db: AsyncSession, user_id: uuid.UUID) -> dict[str, Any]:
        char = (
            await db.execute(
                select(Character)
                .where(Character.user_id == user_id)
                .options(selectinload(Character.items))
                .with_for_update()
            )
        ).scalar_one_or_none()
        if char is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Персонаж не найден")
        from app.domains.world import mire063
        if mire063.away(char.narrative or {}) or grave173.any_away(char.narrative or {}):
            raise HTTPException(409,"Сначала вернись из расследования на старой гати")
        if char.status != CharacterStatus.EXPEDITION or char.onboarding_step != 1:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Активная вылазка не найдена")
        now = datetime.now(timezone.utc)
        if char.expedition_ends_at and now < char.expedition_ends_at:
            rem = int((char.expedition_ends_at - now).total_seconds()) + 1
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Разведка ещё не завершена ({rem} сек.)")
        snapshot = game_data_manager.current
        char.status = CharacterStatus.IDLE
        char.expedition_ends_at = None
        char.stamina = max(10, char.stamina - 15)
        if char.onboarding_step < 2:
            char.onboarding_step = 2
        await _add_item_stack(db, char, snapshot, "starosta_key", ItemCategory.QUEST, 1, "Ржавый ключ старосты")
        await _add_item_stack(db, char, snapshot, "dry_branch", ItemCategory.RESOURCE, 2, "Сухой сук")
        await _add_item_stack(db, char, snapshot, "bast", ItemCategory.RESOURCE, 2, "Лыко")
        await _add_item_stack(db, char, snapshot, "rusty_nails", ItemCategory.RESOURCE, 1, "Ржавые гвозди")
        await _add_item_stack(
            db,
            char,
            snapshot,
            "riddle_cudgel",
            ItemCategory.RIDDLE,
            1,
            "Обрывок бересты с опушки",
        )
        incident_text = "У перевёрнутой телеги мелькнула Шишига — вы успели подобрать ключ старосты и связку хвороста."
        char.biography_log = [
            *(char.biography_log or []),
            {"ts": now.isoformat(), "text": "Вернулся с Заросшей Опушки с ключом старосты и берестой."},
        ]
        await db.commit()
        await event_bus.publish(OnboardingStepCompleted(hut_id=char.hut_id, char_id=char.id, step=2))
        return {
            "incident_text": incident_text,
            "loot": [
                {"name": "Ржавый ключ старосты", "quantity": 1},
                {"name": "Сухой сук", "quantity": 2},
                {"name": "Лыко", "quantity": 2},
                {"name": "Ржавые гвозди", "quantity": 1},
                {"name": "Обрывок бересты с опушки", "quantity": 1},
            ],
        }
    @staticmethod
    async def unlock_hatch(db: AsyncSession, user_id: uuid.UUID) -> dict[str, Any]:
        char = (
            await db.execute(
                select(Character)
                .where(Character.user_id == user_id)
                .options(selectinload(Character.items))
                .with_for_update()
            )
        ).scalar_one_or_none()
        if char is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Персонаж не найден")
        from app.domains.world import mire063
        if mire063.away(char.narrative or {}) or grave173.any_away(char.narrative or {}):
            raise HTTPException(409,"Сначала вернись из расследования на старой гати")
        cellar = (
            await db.execute(
                select(HutRoom).where(HutRoom.hut_id == char.hut_id, HutRoom.room_code == "cellar_1").with_for_update()
            )
        ).scalar_one_or_none()
        if cellar is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Помещение cellar_1 не найдено")
        if char.onboarding_step == 2:
            key = next((it for it in char.items if it.template_code == "starosta_key"), None)
            if key is None:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Нужен Ржавый ключ старосты")
            cellar.is_unlocked = True
        if char.onboarding_step < 2 or not cellar.is_unlocked:
            raise HTTPException(403, "Сначала вернитесь с разведки")
        if char.onboarding_step == 2:
            char.onboarding_step = 3
        char.room_location = "cellar_1"
        char.pos_x = 0.45
        char.pos_y = 0.65
        await db.commit()
        await event_bus.publish(OnboardingStepCompleted(hut_id=char.hut_id, char_id=char.id, step=3))
        return {"unlock_text": "Ржавый засов поддался — впереди Сырая клеть и старый верстак."}
    @staticmethod
    async def contribute_community(db: AsyncSession, user_id: uuid.UUID, target: str) -> dict[str, Any]:
        hut_id = await db.scalar(select(Character.hut_id).where(Character.user_id == user_id))
        if hut_id is None:
            raise HTTPException(404, "Персонаж не найден")
        hut = await db.scalar(select(Hut).where(Hut.id == hut_id).with_for_update())
        char = (
            await db.execute(
                select(Character)
                .where(Character.user_id == user_id)
                .options(selectinload(Character.items))
                .with_for_update()
            )
        ).scalar_one_or_none()
        if char is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Персонаж не найден")
        from app.domains.world import mire063
        if mire063.away(char.narrative or {}) or grave173.any_away(char.narrative or {}):
            raise HTTPException(409,"Сначала вернись из расследования на старой гати")
        if char.onboarding_step < 4:
            raise HTTPException(409, "Сначала смастерите дубину")
        from app.domains.world import floor172
        if floor172.enabled() and target=="BUTCHERY" and char.onboarding_step>=5:
            raise HTTPException(409,"Новый проход открывается через старую дверь после поручения Борислава.")
        nails = next(
            (it for it in char.items if it.template_code == "rusty_nails" and it.category == ItemCategory.RESOURCE),
            None,
        )
        if nails is None or nails.quantity < 1:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Нужен хотя бы 1 предмет «Ржавые гвозди»")
        nails.quantity -= 1
        if nails.quantity <= 0:
            await db.delete(nails)
        storage = dict(hut.shared_storage or {})
        storage["rusty_nails"] = int(storage.get("rusty_nails", 0)) + 1
        hut.shared_storage = storage
        if target == "BUTCHERY":
            butchery = (
                await db.execute(
                    select(HutRoom).where(HutRoom.hut_id == hut.id, HutRoom.room_code == "butchery_2").with_for_update()
                )
            ).scalar_one_or_none()
            if butchery:
                prog = dict(butchery.unlock_progress or {})
                prog["rusty_nails"] = int(prog.get("rusty_nails", 0)) + 1
                butchery.unlock_progress = prog
                if prog["rusty_nails"] >= 2:
                    butchery.is_unlocked = True
            msg = "Гвозди вложены в расчистку Мясницкого погреба."
        else:
            hut.door_hp = min(hut.door_max_hp, hut.door_hp + 15)
            msg = "Дубовая дверь избы укреплена (+15 прочности)."
        if char.onboarding_step < 5:
            char.onboarding_step = 5
            from app.domains.world import chronicle158
            await chronicle158.record(db, "arrival", [char], f"arrival:{char.id}")
        char.biography_log = [
            *(char.biography_log or []),
            {"ts": datetime.now(timezone.utc).isoformat(), "text": msg},
        ]
        await db.commit()
        await event_bus.publish(OnboardingStepCompleted(hut_id=hut.id, char_id=char.id, step=5))
        return {"completion_text": msg}
