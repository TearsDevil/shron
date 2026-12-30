"""Authoritative, character-private ordinary hunts."""

from app.domains.world import grave173
from collections import Counter
from copy import deepcopy
from secrets import randbelow
import time
from uuid import UUID

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.combat_061 import owned
from app.api.hut import Database, UserId, load_character
from app.api.mire_063 import apply_wear, gear_rows, here, require, story_loadout
from app.api.ridge_067 import RIDGE_SUPPLIES, tracked_weapon, worn
from app.domains.combat.appearance_120 import combat_appearance, ridge_render_kit
from app.domains.combat.visual186 import combat_kit186
from app.domains.combat import gear_062, ridge_067 as ridge_fight, sandbox_061 as mire_fight, supplies_062, fate201_magic as magic, fate202_mire_magic as magic_mire
from app.domains.combat.service import grant_item_to_character
from app.core.config import settings
from app.domains.narrative import bestiary084
from app.domains.world import chronicle158, hunt087 as hunt, hunt_trophies088 as trophies, life153, mire063, ridge067, survival
from app.domains.hut.service import publish_resident
from app.domains.world import map_presence154
from app.models.game import Character, CharacterStatus, Hut, ItemCategory

router = APIRouter(prefix="/v087/hunt", tags=["Охота"])
SUPPLY_CAP = 3


class Command(BaseModel):
    model_config = ConfigDict(extra="forbid")
    revision: int = Field(strict=True, ge=0)
    action: str = Field(max_length=32, pattern=r"^[a-z_]+$")
    enemyId: str | None = Field(default=None, max_length=40)
    itemIds: list[UUID] = Field(default_factory=list, max_length=SUPPLY_CAP)
    itemId: UUID | None = None


def candidate(item, region=None):
    return not item.equipped_slot and supplies_062.candidate(item) and (
        region != "ridge" or item.template_code in RIDGE_SUPPLIES
    )


def blocked(char, raw):
    if life153.spirit(raw):
        return "Дух не может охотиться. Вернись к жизни у очага."
    if not settings.hunt087_accept_new:
        return "Новые охоты временно приостановлены."
    if grave173.any_away(raw) or mire063.away(raw) or ridge067.away(raw) or not here(char, raw):
        return "Сначала вернись в избу и заверши текущее дело."
    if survival.recovery(raw):
        return "Сначала восстановись у печи."
    if char.hp <= 1:
        return "Сначала восстанови здоровье."
    if char.stamina < min(rule.stamina for rule in hunt.APPROACHES.values()):
        return "Не хватает сил для охоты."
    if not hunt.remaining(hunt.current(raw), hunt.day()):
        return "Дневной предел попыток исчерпан."
    return None


def public(char, raw, saved, items, url, *, applied=False):
    from app.domains.world.visual182 import world_kit182
    available = hunt.availability(raw, url)
    status = saved["status"]
    trophy_counts = Counter()
    for item in items:
        if item.category == ItemCategory.QUEST and item.template_code in trophies.CODES:
            trophy_counts[item.template_code] += max(0, item.quantity)

    def trophy(foe):
        return trophies.progress(raw, foe, trophy_counts[trophies.TROPHIES[foe].code])

    data = {"revision": saved["revision"], "status": status, "regions": available, "acceptingNew": settings.hunt087_accept_new,
            "remaining": hunt.remaining(saved, hunt.day()), "dailyCap": hunt.DAILY_CAP,
            "enemies": [{"id": foe, "name": hunt.label(foe), "region": region, "trophyProgress":trophy(foe)}
                        for foe, region in hunt.REGIONS.items() if available[region]],
            "supplies": [], "applied": applied, "note": saved.get("note", "")}
    data["sparks153"] = life153.public(raw)
    if status != "active" and (kit := world_kit182(char, items)) is not None:
        data["travelKit182"] = kit
    if (status=="idle" and settings.enable_gear160) or (status=="tracks" and saved.get("gear160") is True):
        data["gearWarnings"] = gear_062.warnings(items)
    if status == "idle":
        data["blocked"] = blocked(char, raw)
        data["supplies"] = [supplies_062.describe(item) for item in items if candidate(item)]
        return data
    region, foe = saved["region"], saved["enemy"]
    data.update(region=region, enemyId=foe, enemyName=hunt.label(foe), trophyProgress=trophy(foe))
    if status == "tracks":
        data["approaches"] = [
            dict(id=key, label=rule.label,
                 enabled=char.stamina >= rule.stamina)
            for key, rule in hunt.APPROACHES.items()
        ] + [dict(id="abort", label="Вернуться", enabled=True)]
    if status in hunt.TERMINAL:
        data["receipt"] = saved.get("receipt", {"loot": []})
        if life153.enabled() and saved.get(life153.RECEIPT):
            data[life153.RECEIPT] = saved[life153.RECEIPT]
    if (battle := saved.get("battle")) is not None:
        view = (mire_fight.view if region == "mire" else ridge_fight.view)(battle)
        # No sandbox rewards, no unrelated enemy options, no hidden server markers.
        for key in ("enemyProfiles", "reward"):
            view.pop(key, None)
        view.update(kind=region, hero=combat_appearance(char), inventoryEnabled=True,
                    commandApplied=applied, supplies=[])
        if region == "ridge":
            view["renderKit"] = ridge_render_kit(char, items, {
                **battle, "weaponItemId": (saved.get("gearRows") or {}).get("weapon"),
            }, tracked_weapon)
        if (hero_kit := combat_kit186(char, items, (saved.get("gearRows") or {}).get("weapon"), battle.get("weaponCondition") if region == "ridge" else battle.get("condition", {}).get("weapon"), percent=region == "mire")) is not None:
            view["heroKit186"] = hero_kit
        if status != "active":
            view["actions"] = []
            view["lastEvent"] = saved.get("note")
        selected = saved["selected"]
        for item in items:
            n = min(item.quantity, selected.get(str(item.id), 0))
            if status != "active" or not n or not candidate(item, region):
                continue
            row = supplies_062.describe(item, n)
            if region == "mire":
                why = supplies_062.reason(battle, item.template_code)
            else:
                why = "Здоровье уже полное" if battle["hp"] >= battle["maxHp"] else None
            if why:
                row.update(enabled=False, reason=why)
            view["supplies"].append(row)
        if region == "mire" and status=="active":view["actions"]=magic_mire.choices(char,items,battle,saved.get('gearRows'))
        if region == "ridge":
            view["actions"] = [x for x in (magic.choice_rows(char,items,battle,saved.get('gearRows')) if status=="active" else []) if x["id"] not in RIDGE_SUPPLIES]
        data["combat"] = view
        if receipt:=battle.get("incantationReceipt201"):
            data["magicReceipt201"]={**receipt,"text":battle["lastEvent"]}
    return data


@router.get("")
async def state(response: Response, user_id: UUID = UserId, db: AsyncSession = Database):
    response.headers["Cache-Control"] = "private, no-store"
    char = await load_character(db, user_id)
    raw = char.narrative or {}
    return public(char, raw, hunt.current(raw), await owned(db, char.id), db.get_bind().url)


async def finish(db, char, raw, saved, status, note):
    now = int(time.time())
    char.status = CharacterStatus.IDLE
    char.room_location = "izba"
    raw.update(rest=now, rest_s=0, rest_h=0, room="izba")
    if status == "defeat":
        if (saved.get("battle") or {}).get("hp", 1) <= 0:
            enemy = saved["enemy"]
            outcome = await life153.defeat(
                db, char, raw, saved, key=f"hunt:{saved['revision']+1}", encounter=life153.foe_class(enemy),
                place="Гнилая Топь" if saved["region"] == "mire" else "Сухой Кряж",
                cause="Поражение от противника: " + hunt.label(enemy), enemy=enemy,
                allow_optional_hunt_ferry=True,
            )
            if outcome:
                saved[life153.RECEIPT] = outcome
                if outcome.get("lastFerry210"):
                    note += " " + outcome["lastFerry210"]["message"]
        char.has_chill = True
        raw["recover_until"] = now + survival.rules["recovery_seconds"]
    loot = hunt.cap_receipt(saved["enemy"], status)
    for row in loot:
        await grant_item_to_character(db, char.id, char.hut_id, row["code"], "RESOURCE",
                                      row["quantity"], row["name"])
    if drop := await trophies.settle(db, char, raw, saved, status):
        from app.domains.world import xp203
        await xp203.award(db,char,"rare","hunt:"+drop["code"])
        loot.append(drop)
        # One entry per resident and actually granted trophy, never for a normal
        # material or an inventory count. Keep the specific item private.
        await chronicle158.record(db, "rare", [char], f"rare:{char.id}:{drop['code']}",
                                  landmark=f"rare:{drop['code']}")
        from app.domains.crafting import equipment160
        if found := await equipment160.settle_hunt(db, char, raw, saved, drop):
            await xp203.award(db,char,"rare","hunt:"+found["variant"])
            loot.append(found)
            await chronicle158.record(db, "rare", [char], f"rare:{char.id}:{found['variant']}",
                                      landmark=f"rare:{found['variant']}")
    saved.update(status=status, note=note, receipt={"loot": loot})


def selected_items(items, picks, region):
    by_id = {i.id: i for i in items if candidate(i, region)}
    for item_id, number in picks.items():
        require(item_id in by_id and number <= by_id[item_id].quantity,
                "Припас не подходит для этой охоты или его нет в сумке")
    return by_id


def begin_combat(char, saved, items, approach, result):
    by_id = selected_items(items, Counter({UUID(k): v for k, v in saved["selected"].items()}), saved["region"])
    for key, n in saved["selected"].items():
        item = by_id[UUID(key)]
        require(item.quantity >= n, "Выбранный припас уже недоступен")
    kit = Counter()
    for key, n in saved["selected"].items():
        kit[by_id[UUID(key)].template_code] += n
    saved["gearRows"] = gear_rows(items)
    weapon = tracked_weapon(items, saved["gearRows"].get("weapon"))
    battle = hunt.combat_initial(saved["enemy"], approach, result, hp=char.hp, stamina=char.stamina,
        max_hp=char.max_hp, max_stamina=char.max_stamina, mire_loadout=story_loadout(char, items, gear160=saved.get("gear160") is True, trait169=saved.get("trait169") is True),
        ridge_kit=kit, style=worn(items,gear160=saved.get("gear160") is True)[0], condition=max(0, weapon.durability) if weapon else 0,
        seed=saved["roll"])
    if saved["region"]=="ridge" and saved.get("fate201MagicBirth") is True and getattr(settings,"enable_fate201",False):
        magic.pin_battle(battle,True)
        if battle.get(magic.FLAG)==1 and weapon is not None: battle["weaponItemId"]=str(weapon.id)
    if saved["region"]=="mire" and saved.get("fate201MagicBirth") is True:magic_mire.pin(battle,saved["gearRows"].get("weapon"))
    injury = max(0, char.hp - battle["hp"])
    char.hp = battle["hp"]
    char.stamina = battle["stamina"]
    saved.update(status="active", battle=battle, note={
        "forced": "След вывел прямо к противнику. " +
                  (f"Он успел нанести удар. Потеряно здоровья: {injury}." if injury else "Удалось избежать ранения."),
        "ambush":"Удобная позиция перед первым обменом ударами занята.",
        "contact":"След привёл к противнику.",
    }[result])
    bestiary084.observe_hunt(char, saved["enemy"], saved)


async def combat_turn(db, char, raw, saved, items, body):
    battle = saved["battle"]
    region = saved["region"]
    row = None
    if body.action == "use":
        row = next((i for i in items if i.id == body.itemId and candidate(i, region)), None)
        require(row is not None and saved["selected"].get(str(row.id), 0) > 0,
                "Этот припас не взят на охоту или закончился")
    active = gear_rows(items)
    if region == "mire":
        battle = deepcopy(battle)
        recorded = saved["gearRows"]
        # Reconcile the original equipped rows, never grant better replacement
        # gear mid-fight, and never raise saved per-item condition after repair.
        item_rows = {str(item.id):item for item in items}
        condition = battle["condition"]
        weapon = item_rows.get(recorded.get("weapon"))
        if condition.get("weapon") is not None:
            current = gear_062.condition(weapon) if weapon and recorded.get("weapon") == active.get("weapon") else 0
            condition["weapon"] = min(condition["weapon"], current)
        armor = gear_062.armor_pieces(battle["loadout"], condition)
        worn_armor = {}
        for piece in armor:
            slot = piece["slot"]
            armor_row = item_rows.get(recorded.get(slot))
            current = gear_062.condition(armor_row) if armor_row and recorded.get(slot) == active.get(slot) else 0
            worn_armor[slot] = min(piece["condition"], current)
        if armor:
            condition["armorPieces"] = worn_armor
            protective = [worn_armor[piece["slot"]] for piece in armor if piece["protection"]]
            condition["armor"] = min((n for n in protective if n > 0), default=0 if protective else None)
        from app.domains.world import relic252
        snapshot=relic252.combat_snapshot(char,items,battle,recorded)
        try:
            next_ = await magic_mire.advance(db,char,raw,items,battle,body.action,rows=recorded, consumable=row.template_code if row else None,
                                       debit={"before":row.quantity,"after":row.quantity-1} if row else None)
        except ValueError as error:
            raise HTTPException(409, str(error)) from error
        from app.domains.crafting import cudgel266
        if cudgel266.enabled() and "dailyDay" in saved and "dailyUsed" in saved and weapon is not None and recorded.get("weapon")==active.get("weapon") and (
                (next_.get("condition") or {}).get("weapon") is not None and
                next_["condition"]["weapon"] < (condition.get("weapon") or 0)):
            cudgel266.record_use(char,f"hunt:{saved['dailyDay']}:{saved['dailyUsed']}","hunt",item=weapon,
                                      category="dangerous" if life153.foe_class(saved["enemy"])=="elite" else "ordinary",
                                      location=region,opponent=hunt.label(saved["enemy"]))
            cudgel266.record_break(weapon,weapon.durability,next_["condition"]["weapon"],source="Охота")
        apply_wear(saved, next_, items)
        relic252.combat_finish(char,snapshot,battle,next_,action=body.action)
    else:
        weapon = tracked_weapon(items, saved["gearRows"].get("weapon"))
        battle = {**battle, "weaponCondition":min(battle["weaponCondition"], max(0, weapon.durability) if weapon else 0)}
        if kit := battle.get("gearKit"):
            battle = deepcopy(battle)
            gear_062.reconcile(kit,battle["gearCondition"],saved["gearRows"],active,items)
        try:
            next_ = await magic.advance_locked(db,char,raw,items,battle,row.template_code if row else body.action,rows=saved["gearRows"])
        except ValueError as error:
            raise HTTPException(409, str(error)) from error
        if weapon is not None:
            from app.domains.crafting import cudgel266
            if cudgel266.enabled() and "dailyDay" in saved and "dailyUsed" in saved and next_["weaponCondition"] < battle["weaponCondition"]:
                cudgel266.record_use(char,f"hunt:{saved['dailyDay']}:{saved['dailyUsed']}","hunt",item=weapon,
                                          category="dangerous" if life153.foe_class(saved["enemy"])=="elite" else "ordinary",
                                          location=region,opponent=hunt.label(saved["enemy"]))
                cudgel266.record_break(weapon,weapon.durability,next_["weaponCondition"],source="Охота")
            weapon.durability = min(weapon.durability, next_["weaponCondition"])
        if next_.get("gearKit"):
            gear_062.persist_ridge_armor(next_,saved["gearRows"],active,items)
    if row:
        saved["selected"][str(row.id)] -= 1
        row.quantity -= 1
        if not row.quantity:
            await db.delete(row)
    char.hp = max(1, min(char.max_hp, next_["hp"]))
    char.stamina = max(0, min(char.max_stamina, next_["stamina"]))
    saved["battle"] = next_
    status = next_["status"]
    if status in hunt.TERMINAL:
        from app.domains.crafting import cudgel266
        if cudgel266.enabled() and "dailyDay" in saved and "dailyUsed" in saved:
            cudgel266.record_result(char,weapon,f"hunt:{saved['dailyDay']}:{saved['dailyUsed']}",status,opponent=hunt.label(saved["enemy"]))
        if status == "victory":
            from app.domains.world import xp203
            await xp203.award(db,char,"hunt",saved["enemy"])
            history = (char.bestiary084 or {}).get(bestiary084.HUNT_PROGRESS_KEY) or {}
            first = not any(row.get("wins", 0) > 0 for row in history.values())
            bestiary084.observe_hunt(char, saved["enemy"], saved, won=True)
            if first and (saved.get(bestiary084.HUNT_ATTEMPT_KEY) or {}).get("won"):
                await chronicle158.record(db, "hunt", [char], f"hunt:first:{char.id}")
        note = {
            "victory":"Охота завершилась победой. Добыча в сумке.",
            "defeat":"Охота прервана. Отдохни у печи.",
            "retreated":"Отступление без добычи.",
        }[status]
        if status == "defeat" and battle.get("huntTactics") == 1:
            combat_view = (mire_fight.view if region == "mire" else ridge_fight.view)(battle)
            enemy = combat_view["enemy"]
            intent = enemy["intent"]
            advice = intent.get("tip") or enemy.get("tacticHint")
            if next_["hp"] > 0:
                note = "Бой длился слишком долго. Используй брешь, а не только защиту."
            else:
                note = f'{intent["label"]}: здоровье закончилось.'
            if advice:
                note += f" {advice}"
            note += " Восстановись у печи."
        if next_.get("incantationReceipt201"):
            note = next_["lastEvent"] + " " + note
        await finish(db, char, raw, saved, status, note)



@router.post("/command")
async def command(body: Command, response: Response, user_id: UUID = UserId, db: AsyncSession = Database):
    response.headers["Cache-Control"] = "private, no-store"
    # All hunt commands use the same lock order as story loot and shared storage.
    hut_id = await db.scalar(select(Character.hut_id).where(Character.user_id == user_id))
    house = await db.get(Hut, hut_id, with_for_update=True) if hut_id else None
    char = await load_character(db, user_id, lock=True)
    require(house is not None and char.hut_id == house.id, "Состав избы изменился")
    raw = dict(char.narrative or {})
    saved = deepcopy(hunt.current(raw))
    items = await owned(db, char.id, lock=True)
    url = db.get_bind().url
    if body.revision < saved["revision"]:
        return public(char, raw, saved, items, url)
    require(body.revision == saved["revision"], "Сверь состояние охоты")
    map_before = map_presence154.position(char)
    action, status = body.action, saved["status"]
    from app.domains.world import decision_memory196 as memory196, decision_receipt163 as receipts
    remember_approach=memory196.enabled() and status=="tracks" and action in {*hunt.APPROACHES,"abort"}
    if remember_approach:
        memory_before=receipts.capture(char,saved,items)
        previous_raw=deepcopy(raw)
    require((action == "use") == (body.itemId is not None) and
            (action == "start" or not (body.itemIds or body.enemyId)), "Некорректные данные команды")
    if status in hunt.ACTIVE:
        require(not (raw.get("edge") or grave173.any_away(raw) or mire063.away(raw) or ridge067.away(raw))
                and char.status == CharacterStatus.EXPEDITION, "Сначала заверши действующий поход")
    if action == "start":
        require(status == "idle" and body.enemyId in hunt.REGIONS, "Выбери доступную цель")
        region = hunt.REGIONS[body.enemyId]
        require(hunt.availability(raw, url)[region], "Сначала закончи сюжет этой области")
        from app.domains.world import state223
        await state223.settle_home(db,char,house=house,force=True)
        raw = dict(char.narrative or {})
        reason = blocked(char, raw)
        require(reason is None, reason or "Нельзя выйти на охоту")
        picks = Counter(body.itemIds)
        selected_items(items, picks, region)
        stamp = hunt.day()
        left = hunt.remaining(saved, stamp)
        require(left > 0, "Дневной предел попыток исчерпан")
        saved.update(status="tracks", region=region, enemy=body.enemyId, roll=randbelow(100),
                     selected={str(k):v for k,v in picks.items()}, dailyDay=stamp,
                     dailyUsed=hunt.DAILY_CAP-left+1, note="Впереди свежий след. Как подойти?")
        # Pin both 160 revisions at attempt creation, not the later encounter.
        saved["equipment160"] = bool(settings.enable_equipment160)
        saved["gear160"] = bool(getattr(settings, "enable_gear160", False))
        if getattr(settings,"enable_fate201",False):
            saved["fate201MagicBirth"]=True
        from app.domains.combat import traits169
        saved["trait169"] = traits169.enabled()
        life153.start_marker(saved)
        survival.interrupt_bed_sleep(raw)
        char.status = CharacterStatus.EXPEDITION
    elif action == "dismiss":
        require(status in hunt.TERMINAL, "Охота ещё не завершена")
        saved = {**hunt.preserve_budget(saved), "revision":saved["revision"], "status":"idle"}
    elif status == "tracks" and action == "abort":
        await finish(db, char, raw, saved, "retreated", "След оставлен. Попытка учтена.")
    elif status == "tracks" and action in hunt.APPROACHES:
        cost = hunt.APPROACHES[action].stamina
        require(char.stamina >= cost, "Не хватает сил для выбранного подхода")
        char.stamina -= cost
        result = hunt.trail(action, saved["roll"])
        if result == "lost":
            await finish(db, char, raw, saved, "lost", "След потерян. Возвращение без добычи.")
        elif result == "found":
            await finish(db, char, raw, saved, "found", "Вместо схватки нашёл немного полезного сырья.")
        else:
            begin_combat(char, saved, items, action, result)
    elif status == "active":
        options = tuple(a["id"] for a in magic_mire.choices(char,items,saved["battle"],saved.get("gearRows"))) if saved["region"] == "mire" else tuple(
            a["id"] for a in magic.choice_rows(char,items,saved["battle"],saved.get("gearRows")) if a["id"] not in RIDGE_SUPPLIES
        )
        require(action in {*options, "use"}, "Такой ход сейчас недоступен")
        await combat_turn(db, char, raw, saved, items, body)
    else:
        raise HTTPException(409, "Действие недоступно на этом этапе")
    if remember_approach:
        await db.flush()
        after=receipts.capture(char,saved,await owned(db,char.id,lock=True))
        await memory196.record(db,char,scope="hunt087",location_id=saved["region"],
            location_label="Гнилая Топь" if saved["region"]=="mire" else "Сухой Кряж",
            story_id="hunt:"+saved["enemy"],story_label="Охота · "+hunt.label(saved["enemy"]),
            stage_id="tracks",stage_label="Подход по следу",decision_id=action,
            decision_label=hunt.APPROACHES[action].label if action in hunt.APPROACHES else "Вернуться",
            result=saved["note"],changes=[*receipts.changes(memory_before,after),*memory196.sparks_delta(previous_raw,raw)],
            extra_effects=memory196.life_effects(saved.get(life153.RECEIPT)),source=saved["revision"]+1)
    saved["revision"] += 1
    raw[hunt.KEY] = saved
    char.narrative = raw
    await db.commit()
    if action == "start" or status in hunt.ACTIVE and saved["status"] in hunt.TERMINAL:
        await publish_resident(db, char)
    elif map_before != map_presence154.position(char):
        await map_presence154.try_publish(db, char.hut_id)
    return public(char, raw, saved, await owned(db, char.id), url, applied=True)
