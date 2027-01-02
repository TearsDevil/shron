"""Transactional story combat; isolated pilot state and opt-in Telegram release."""

from app.domains.world import grave173
from collections import Counter
from copy import deepcopy
import time
import uuid

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.combat_061 import owned
from app.core.config import settings
from app.api.hut import Database, load_character
from app.domains.auth.telegram import bearer_claims, validate_owner_session
from app.domains.combat.appearance_120 import combat_appearance
from app.domains.combat.visual186 import combat_kit186
from app.domains.combat import fate202_mire_magic as magic_mire
from app.domains.combat import gear_062 as gear, sandbox_061 as battle, supplies_062 as supplies, wear222, mire_card714
from app.domains.combat.service import grant_item_to_character
from app.domains.narrative import bestiary084
from app.domains.narrative.repository_030 import restore
from app.domains.world import campaign171, chronicle158, decision_receipt163 as receipts, hunt087, legacy155, life153, mire063 as story, mire060, mire145, ridge067, survival
from app.domains.hut.service import publish_resident
from app.domains.world import map_presence154
from app.models.game import Character, CharacterStatus, Hut, Item, ItemCategory

router = APIRouter(prefix="/v063/mire", include_in_schema=False)


class Command(BaseModel):
    model_config = ConfigDict(extra="forbid")
    revision: int = Field(ge=0, strict=True)
    action: str = Field(max_length=32, pattern=r"^[a-z_]+$")
    itemIds: list[uuid.UUID] = Field(default_factory=list, max_length=3)
    itemId: uuid.UUID | None = None


async def actor(db, authorization):
    scope = story.binding_scope(db.get_bind().url)
    if scope is None:
        raise HTTPException(404, "Не найдено")
    claims = bearer_claims(authorization)
    if scope == "live" and claims.get("auth") != "telegram":
        raise HTTPException(401, "Открой игру заново через Telegram")
    return await validate_owner_session(db, claims), scope


def mode_for(saved, scope):
    mode = story.runtime_mode(saved, scope)
    if mode is None:
        raise HTTPException(404, "Не найдено")
    return mode == "drain"


def complete_old(char, raw):
    return story.supported(raw, restore(char).server_flags, char.biography_log or [])


def here(char, raw):
    return (not raw.get("edge") and char.status in {CharacterStatus.IDLE, CharacterStatus.INFIRMARY}
            and raw.get("room", char.room_location or "izba") == "izba"
            and raw.get("arrive_at", 0) <= time.time())


def story_loadout(char, items, *, gear160=False, preparation166=False, trait169=False):
    s = gear.build_loadout(items, gear160=gear160, preparation166=preparation166, trait169=trait169)
    # Same costs/gear caps as 0.6.2; actual wounds and fatigue are not reset.
    return {**s, "hp": char.max_hp, "stamina": min(char.max_stamina, s["stamina"])}


def gear_rows(items):
    active = {}
    for row in items:
        if row.template_code == "ridge_wind_cloak" or not row.equipped_slot or row.quantity < 1:
            continue
        weight = (gear.condition(row)>0, gear.bounded(row.quality_score,100), gear.condition(row), str(row.id))
        if row.equipped_slot not in active or weight > active[row.equipped_slot][0]:
            active[row.equipped_slot] = (weight,row)
    final = {slot:str(row.id) for slot, (_,row) in active.items() if row.category == ItemCategory.ARMOR and row.template_code != "ridge_wind_cloak"}
    main = max((pair for pair in active.values() if pair[1].category == ItemCategory.WEAPON),
               key=lambda pair:pair[0], default=None)
    if main:
        final["weapon"] = str(main[1].id)
    return final


def combat_public(char, s, items, draining):
    b = s.get("battle")
    if not b and s["status"] == "prepare":
        b = battle.initial(story_loadout(char, items, gear160=s.get("gear160") is True, preparation166=s.get("preparation166") is True, trait169=s.get("trait169") is True), s["activeEnemy"])
        b.update(hp=max(1,char.hp), stamina=max(0,min(char.stamina,b["loadout"]["stamina"])))
    if not b:
        return None
    view = battle.view(b)
    view["actions"]=magic_mire.choices(char,items,b,s.get('gearRows'))
    if receipt:=b.get("incantationReceipt201"):view["magicReceipt201"]={**receipt,"text":b["lastEvent"]}
    view.pop("enemyProfiles", None)
    view["hero"] = combat_appearance(char)
    if kit := combat_kit186(char, items, (s.get("gearRows") or {}).get("weapon"), b.get("condition", {}).get("weapon"), percent=True):
        view["heroKit186"] = kit
    view["inventoryEnabled"] = True
    selected = b.get("selectedSupplies") or {}
    view["supplies"] = []
    for i in items:
        if not supplies.candidate(i):
            continue
        n = min(i.quantity, selected.get(str(i.id),0))
        if b["status"] == "ready" or b["status"] == "active" and n:
            row = supplies.describe(i,n)
            if b["status"] == "active" and (why := supplies.reason(b,i.template_code)):
                row.update(enabled=False, reason=why)
            view["supplies"].append(row)
    if draining and b["status"] == "ready":
        view["actions"] = []
    return view


def current_goal(status, s, choices, episode, recovery=0):
    """Describe the next playable step, never a finished episode's old goal."""
    if status == "investigation":
        if recovery and s["atHut"]:
            return "Отдохни у печи. После восстановления вернись к расследованию."
        if s["atHut"] and "resume" in choices:
            return ("Вернись к мёртвому шлюзу. Собранные улики сохранены."
                    if s.get("discovered") else "Вернись к расследованию. Собранные улики сохранены.")
        if choices == ("home",):
            return "Вернись в избу: расследование временно приостановлено."
        if "read_marks" in choices:
            return "Осмотри метки за поверженным Болотником."
        if "retrace_order" in choices:
            return "Проследи путь обратно и сверь недостающие свидетельства."
        return episode.get("objective", "Осмотри место и выбери, что делать дальше.")
    if status == "prepare":
        return ("Проверь снаряжение и припасы, затем начни бой или вернись в избу."
                if "fight" in choices else "Вернись в избу. Новые схватки временно недоступны.")
    if status == "aftermath":
        return ("Продолжи расследование или вернись в избу."
                if "proceed" in choices else "Вернись в избу: новый этап пока недоступен.")
    if status == "return":
        return ("Вернись в избу к Бориславу и расскажи о судьбе переправы."
                if s.get("decision") else "Вернись в избу. Собранные улики не потеряются.")
    if status == "complete" and s.get("readyForNext"):
        return "История гати завершена. Дальнейший путь ищи на карте долины."
    return {
        "available": "Расспроси Борислава о пропавшем дозоре.",
        "combat": "Следи за намерением противника и выбери действие.",
        "decision": "Гатейник повержен. Реши судьбу переправы.",
        "report": "Расскажи Бориславу о своём решении и получи знак смотрителя.",
        "pending": "Освободи одно место в сумке и забери у Борислава знак смотрителя.",
        "complete": "История гати завершена. Герой готов к дальнейшему пути; новая область пока не открыта.",
        "paused": "Новые походы временно остановлены.",
        "locked": "Вернись со старой гати и отчитайся Бориславу.",
    }[status]


def story_vitals(char):
    """Read-only HUD projection; active combat renders its own turn state."""
    return dict(hp=char.hp, maxHp=char.max_hp, stamina=char.stamina, maxStamina=char.max_stamina)


def display(char, s, items, *, draining, applied=False, url=None):
    from app.domains.world.visual182 import world_kit182
    data = story.content()
    episode = data["episodes"].get(s["episode"], {})
    names = story.allowed(s, draining=draining, torch=mire060.usable_torch(items))
    choices = [dict(id=k,label=story.line(s,k).get("label",story.WORDS.get(k,k))) for k in names]
    sstatus = s["status"]
    if sstatus in {"available","investigation"} and draining and not choices:
        sstatus = "paused"
    combat = combat_public(char,s,items,draining)
    response = {k:s.get(k) for k in ("revision","episode","clues","optional","defeated","visited",
                 "atHut","activeEnemy","rewardStatus","decision","chronicle","attempt","readyForNext","communityStance")}
    recovery = survival.recovery(char.narrative or {}) if s["atHut"] else 0
    response.update(status=sstatus, objective=current_goal(sstatus,s,names,episode,recovery),
                    note=s["note"], choices=choices, commandApplied=applied, vitals=story_vitals(char))
    from app.core.config import settings
    if (sstatus in {"available", "investigation", "prepare", "paused"} and
            (settings.enable_gear160 if s["atHut"] else s.get("gear160") is True)):
        response["gearWarnings"] = gear.warnings(items, boss166=s.get("preparation166") is True and s.get("activeEnemy") == story.BOSS,
                                                    equipment160=settings.enable_equipment160)
    if recovery:
        response["recoverySeconds"] = recovery
    decision = data["decisions"].get(s.get("decision"))
    if decision and sstatus in {"return","report","pending","complete"}:
        response["decisionLabel"] = decision["label"]
        if sstatus in {"pending","complete"}:
            response["epilogue"] = decision["note"]
    response["episodeData"] = {k:episode[k] for k in ("title","text","scene") if k in episode}
    response["episodes"] = [{"id":k,"title":data["episodes"][k]["title"]} for k in s["visited"]]
    response["evidence"] = []
    for key, info in data["clues"].items():
        found = key in s["clues"] or key in s["optional"]
        if found:
            response["evidence"].append(dict(id=key,found=True,**info))
        elif key in story.REQUIRED:
            response["evidence"].append(dict(id=key,found=False,name="Неизвестное свидетельство",text=""))
    if s.get("activeEnemy") == story.BOSS and combat:
        phase = combat["enemy"].get("phase") or {}
        intent = combat["enemy"]["intent"]["id"]
        optional = s["optional"]
        if "silt_path" in optional and sstatus == "combat" and phase.get("number") == 3:
            response["knowledge"] = ("Тропа под илом: настил под ним просел. Можно нанести сильный удар."
                                     if intent == "brace" else
                                     "Тропа под илом: дождись, пока после замаха он потеряет опору.")
        elif story.KEEPER_GUARD in optional and sstatus == "combat" and phase.get("number") == 2 and intent == "brace":
            response["knowledge"] = "Насечки: пока палица поперёк груди, выжди или коли сбоку. Тяжёлый удар вызовет ответ."
        elif sstatus == "prepare":
            if "silt_path" in optional:
                response["knowledge"] = "Тропа под илом: запомни, как настил проседает после широкого замаха."
            elif story.KEEPER_GUARD in optional:
                response["knowledge"] = "Насечки: пока палица выставлена поперёк груди, полезнее быстрый колющий удар сбоку."
    if discovery := story.keeper_discovery122(s):
        response["discovery"] = discovery
    if s.get("discovered"):
        response["bossDiscovered"] = True
    if mire_card714.KEY in s and s["status"]=="combat":
        from app.domains.combat import mire_release714
        response["cardMire714"] = (mire_card714.public(s,char,items)
            if mire_release714.can_resume(url,s) else
            {"blocked":True,"version":"unavailable","enemyName":"Болотник"})
        if combat: combat["actions"] = []
    if s.get("cardMireTerminal714"):
        from app.domains.combat import mire_presentation714 as ui714
        if terminal:=ui714.public(s):response[ui714.TERMINAL]=terminal
    if s.get(mire_card714.RECEIPT):
        response[mire_card714.RECEIPT] = s[mire_card714.RECEIPT]
    if combat:
        combat["commandApplied"] = applied
        response["combat"] = combat
        response["bossPhase"] = combat["enemy"].get("phase")
    if s["rewardStatus"] != "none":
        response["trophy"] = {**story.TROPHY,"status":s["rewardStatus"]}
    if chapter := mire145.project(char.narrative or {}, s, draining=draining):
        response["chapter145"] = chapter
    if s.get(receipts.KEY):
        response[receipts.KEY] = s[receipts.KEY]
    response["viewerId"] = str(char.id)
    if remains := legacy155.public(s):
        response["remains155"] = remains
    response["sparks153"] = life153.public(getattr(char, "narrative", None))
    if life153.enabled() and s.get(life153.RECEIPT):
        response[life153.RECEIPT] = s[life153.RECEIPT]
    if not s["atHut"] and sstatus not in {"combat", "prepare"}:
        if (kit := world_kit182(char, items)) is not None:
            response["travelKit182"] = kit
    return response


def chapter_response(char, s, items, *, draining, url, applied=False):
    response = display(char,s,items,draining=draining,applied=applied,url=url)
    response["campaign171"] = campaign171.native_projection(char,s,story.KEY,url=url)
    return response


@router.get("")
async def snapshot(db: AsyncSession = Database, authorization: str | None = Header(default=None)):
    user_id, scope = await actor(db, authorization)
    char = await load_character(db,user_id)
    raw = char.narrative or {}
    saved = raw.get(story.KEY)
    draining = mode_for(saved, scope)
    state = deepcopy(saved) if saved else story.initial()
    if not saved and not complete_old(char,raw):
        state.update(status="locked",clues=[])
    return chapter_response(char,state,await owned(db,char.id),draining=draining,url=db.get_bind().url)


def require(ok, msg):
    if not ok:
        raise HTTPException(409,msg)


def apply_wear(state, turn, items):
    lookup = {str(item.id):item for item in items}
    # The reducer records contact separately, even if a fractional
    # whetstone discount makes this particular hit cost zero. Save the
    # remaining credit to that exact item, never to replacement equipment.
    if wear222.KEY in turn and turn.get(wear222.HIT):
        row=lookup.get(state["gearRows"].get("weapon"))
        if row is not None:
            row.genetics={**(row.genetics or {}),wear222.CREDIT:turn[wear222.CREDIT]}
    for e in turn["turnEvents"]:
        if e["type"] != "wear":
            continue
        row = lookup.get(state["gearRows"].get(e["slot"]))
        if row is not None:
            # Each server percent corresponds to one fraction of initial max durability.
            if e["slot"]=="weapon" and wear222.KEY in turn:
                target=turn[wear222.KEY]
            else:
                target = (row.max_durability * e["after"] + 99)//100
            row.durability = max(0,min(row.durability,target))


async def combat_step(db,char,raw,s,body,items):
    old = s["battle"]
    require(body.action in {*battle.ACTIVE,"use","incantation"}, "Недопустимое действие в бою")
    require(not body.itemIds and ((body.action == "use") == bool(body.itemId)), "Выбери один взятый припас")
    chosen = next((i for i in items if i.id==body.itemId),None) if body.itemId else None
    if body.itemId:
        require(chosen and supplies.candidate(chosen) and old["selectedSupplies"].get(str(chosen.id),0)>0,
                "Припас не взят в бой или закончился")
    if gear.is_versioned(old["loadout"]):
        old = deepcopy(old)
        active=gear_rows(items)
        gear.reconcile(old["loadout"], old["condition"], s["gearRows"], active, items)
        weapon_id=s["gearRows"].get("weapon")
        weapon=next((row for row in items if str(row.id)==weapon_id),None)
        wear222.reconcile(old,weapon,weapon_id==active.get("weapon"))
    from app.domains.world import relic252
    snapshot=relic252.combat_snapshot(char,items,old,s.get("gearRows"))
    try:
        nxt = await magic_mire.advance(db,char,raw,items,old,body.action,rows=s.get('gearRows'),consumable=chosen.template_code if chosen else None,
                             debit={"before":chosen.quantity,"after":chosen.quantity-1} if chosen else None)
    except ValueError as exc:
        raise HTTPException(409,str(exc)) from exc
    apply_wear(s,nxt,items)
    relic252.combat_finish(char,snapshot,old,nxt,action=body.action)
    if chosen:
        nxt["selectedSupplies"][str(chosen.id)] -= 1
        chosen.quantity -= 1
        if not chosen.quantity:
            await db.delete(chosen)
    char.hp = min(char.max_hp,max(1,nxt["hp"]))
    # The battle's recovery cap is ergonomic, not a free gain of real stamina.
    char.stamina = min(char.max_stamina,nxt["stamina"])
    s["battle"] = nxt
    await settle_combat_result(db,char,raw,s,old,nxt,items)


async def settle_combat_result(db,char,raw,s,old,nxt,items,*,joint=False):
    """Apply the existing Mire encounter outcome, independent of turn engine."""
    earned=0
    bestiary084.observe(char, s["activeEnemy"], nxt, won=nxt["status"] == "victory")
    if nxt["status"] == "victory":
        enemy = s["activeEnemy"]
        from app.domains.world import xp203
        earned=await xp203.award(db,char,"boss" if enemy==story.BOSS else "enemy",enemy)
        story.remember(s,"defeated",enemy)
        if enemy == story.BOSS:
            s.update(status="decision",rewardStatus="earned",note="Гатейник пал. Что делать со старой переправой?")
            story.remember(s,"chronicle","Последний приказ смолк у мёртвого шлюза.")
            # Shared settlement writes a single multi-actor record elsewhere.
            if not joint:
                await chronicle158.record(db, "boss", [char], f"boss:{char.id}:{enemy}",
                                          landmark=f"boss:{enemy}")
        else:
            s.setdefault("loot",{})[enemy] = story.VICTORY_LOOT[enemy]
            if enemy == "mavka":
                story.remember(s,"optional","ferryman_name")
            story.remember(s,"chronicle",f"Победа: {battle.view(nxt)['enemy']['name']}.")
            s.update(status="aftermath",note="Добыча вернётся с тобой. Улики не зависят от трофеев.")
    elif nxt["status"] in {"defeat","retreated"}:
        s.update(status="return",note=("Вернись в избу, отдохни и подготовься. Свидетельства сохранены."
                    if nxt["status"]=="defeat" else "Отступление. Свидетельства сохранены."))
        if nxt["status"] == "defeat":
            char.has_chill = True
            foe = s["activeEnemy"]
            names = story.drop_names()
            entries = [(key, code, names[code]) for key, code in s.get("loot", {}).items()
                       if key not in s.get("deliveredLoot", [])]
            outcome = await life153.defeat(
                db, char, raw, old, key=f"mire:{s['attempt']}:{s['revision']+1}",
                encounter=life153.foe_class(foe, story.BOSS),
                place="Гнилая Топь", cause=battle.view(nxt)["enemy"]["name"], enemy=foe,
                event_id=s.get("episode"), items=items, bag=life153.held_loot(entries), location155=legacy155.MIRE,
            )
            if outcome:
                s[life153.RECEIPT] = outcome
                for key in life153.lost_entry_ids(entries, outcome):
                    del s["loot"][key]
    return earned


async def home(db,char,s,raw):
    defeated = (s.get("battle") or {}).get("status") == "defeat"
    story.change(s,"home")
    char.room_location = "izba"
    char.status = CharacterStatus.IDLE
    # Continue through the existing heat/rest/health mechanic back in the izba.
    now = int(time.time())
    raw.update(room="izba",rest=now,rest_s=0,rest_h=0)
    if defeated:
        raw["recover_until"] = now + survival.rules["recovery_seconds"]
    # Existing verified drop templates, each paid once. Not a random clue source.
    config = story.drop_names()
    for key, code in s.get("loot",{}).items():
        if key not in s.setdefault("deliveredLoot",[]):
            await grant_item_to_character(db,char.id,char.hut_id,code,"RESOURCE",1,config[code])
            s["deliveredLoot"].append(key)


async def reward(db,char,s,items,action):
    if action == "report":
        data = story.content()["decisions"][s["decision"]]
        relation = {"restore":"building","burn":"protective","secret":"discreet"}[s["decision"]]
        s.update(communityStance=relation,readyForNext=True,
                 note=data.get("note","Борислав запомнил твой выбор."))
        # Account-private story flag does not alter the original hut ledger or trust.
        story.remember(s,"chronicle", data.get("chronicle") or s["note"])
    code = story.TROPHY["code"]
    prior = next((i for i in items if i.template_code==code and i.quantity>0),None)
    if not prior and sum(i.quantity>0 and not i.equipped_slot for i in items)>=story.CARRY_LIMIT:
        s.update(status="pending",rewardStatus="waiting",
                 note="Сумка заполнена. Борислав держит знак для тебя; освободи одно место.")
        return
    if not prior:
        db.add(Item(id=uuid.uuid5(char.id,code),owner_char_id=char.id,hut_id=char.hut_id,
                    template_code=code,category=ItemCategory.QUEST,quantity=1,
                    genetics={"custom_name":story.TROPHY["name"],"storyReward":code}))
    s.update(status="complete",rewardStatus="granted")
    story.remember(s,"chronicle",f"Получен трофей: {story.TROPHY['name']}.")


@router.post("/command")
async def command(body: Command, db: AsyncSession = Database, authorization: str | None = Header(default=None)):
    user_id, scope = await actor(db, authorization)
    # Resolve any expired shared fight before acquiring the native character lock.
    # Shared expiry locks both participants in a stable order.
    from app.core.config import settings
    if settings.enable_coop157:
        identity = await db.scalar(select(Character.id).where(Character.user_id == user_id))
        if identity:
            from app.domains.combat.coop_battle157 import expire
            await expire(db, identity)
    # A new loot or trophy row references the hut. Keep the existing hut →
    # character → items lock order rather than acquiring FK locks backwards.
    hut = None
    if body.action in {"home", "report", "claim", legacy155.SEARCH}:
        hut_id = await db.scalar(select(Character.hut_id).where(Character.user_id == user_id))
        if hut_id is not None:
            hut = await db.get(Hut,hut_id,with_for_update=True)
    char = await load_character(db,user_id,lock=True)
    if body.action in {"home", "report", "claim", legacy155.SEARCH}:
        require(hut is not None and hut.id == char.hut_id,"Состав избы изменился")
    raw = dict(char.narrative or {})
    if raw.get("_coopBattle157"):
        from app.domains.combat.coop_mire157 import guard_native
        await guard_native(db, char.id)
    require(not grave173.any_away(raw),"Сначала вернись с Заброшенного погоста")
    require(not hunt087.away(raw), "Сначала заверши охоту")
    saved = raw.get(story.KEY)
    draining = mode_for(saved, scope)
    require(saved or complete_old(char,raw),"Сначала заверши маршрут старой гати и поговори с Бориславом")
    s = deepcopy(saved) if saved else story.initial()
    items = await owned(db,char.id,lock=True)
    if body.revision < s["revision"]:
        return chapter_response(char,s,items,draining=draining,url=db.get_bind().url)
    require(body.revision==s["revision"],"Сверь состояние расследования")
    require(not raw.get("edge"),"Сначала заверши действующий поход")
    require(not ridge067.away(raw),"Сначала вернись с Сухого Кряжа")
    map_before = map_presence154.position(char)
    before = set(s["chronicle"])
    action = body.action
    before_episode = s["episode"]
    from app.domains.world import decision_memory196 as memory196
    memory_before = deepcopy(raw)
    # Result of a story choice, not a combat turn/start or passive navigation.
    receipt_context = None
    if s["status"] != "combat" and action not in {*legacy155.ACTIONS, "fight", "home", "resume", "proceed"}:
        episode = story.content()["episodes"].get(s["episode"], {})
        line = story.line(s, action)
        dialogue = mire145.read_dialogue(s, draining) or {}
        label = next((c["label"] for c in dialogue.get("choices", []) if c["id"]==action), None)
        if label or action in story.allowed(s, draining=draining, torch=mire060.usable_torch(items)):
            receipt_context = dict(title=episode.get("title", "Расследование на гати"),
                                   choice=label or line.get("label", story.WORDS.get(action, action)), category="event")
            result_before = receipts.capture(char,s,items)
            previous_note = s.get("note")
            authored_note = line.get("note") or ""
    s.pop(receipts.KEY, None)
    if action not in legacy155.ACTIONS:
        s.pop(legacy155.KEY, None)
        if action in {"investigate", "resume"}:
            s.pop(legacy155.USED, None)
    if action in legacy155.ACTIONS:
        require(not s["atHut"] and s["status"] in {"investigation", "prepare"} and s.get(legacy155.KEY), "Нет доступной находки")
        require(not body.itemIds and not body.itemId, "Сейчас не нужно выбирать предметы")
        await legacy155.act(db, char, s, action=action, now=life153.now(), items=items)
    elif s["status"] == "combat":
        require(not s["atHut"] and (s.get("battle") or {}).get("status") == "active","Нет активной схватки")
        if mire_card714.KEY in s:
            await mire_card714.advance(db,char,raw,s,body,items,settle_combat_result)
        else:
            await combat_step(db,char,raw,s,body,items)
    else:
        testimony = action in mire145.options(s, draining)
        require(testimony or action in story.allowed(s,draining=draining,torch=mire060.usable_torch(items)),
                "Действие недоступно на этом этапе")
        require(not body.itemId and (not body.itemIds or action=="fight"),"Припасы выбирают перед боем")
        if action in {"investigate","resume","report","claim"}:
            require(here(char,raw),"Сначала вернись в избу и заверши текущее дело")
        if action in {"investigate","resume"}:
            life153.ensure_alive(raw)
            s.pop(life153.RECEIPT, None)
            survival.interrupt_bed_sleep(raw)
            require(complete_old(char,raw),"Сначала закончи действующий маршрут старой гати")
            require(not survival.recovery(raw),"Рана заживает. Отдохни у печи.")
            # Direct chapter departure settles the same earned home/heat time
            # as the general hut path, even without a preceding HUD read.
            house = hut if hut is not None else await db.get(Hut,char.hut_id)
            survival.rest(char,raw,int(time.time()),hearth_flags=(house.world_flags or {}) if house else {})
            require(char.status == CharacterStatus.IDLE and char.hp>1,"Сначала восстановись у печи")
            char.status = CharacterStatus.EXPEDITION
            s["gear160"] = bool(settings.enable_gear160)
            s["preparation166"] = bool(settings.enable_preparation166)
            from app.domains.combat import traits169
            s["trait169"] = traits169.enabled()
        if action == "fight":
            life153.ensure_alive(raw)
            s.pop(life153.RECEIPT, None)
            require(char.status==CharacterStatus.EXPEDITION and char.hp>1,"Сначала подготовься в избе")
            allowed_items = {i.id:i for i in items if supplies.candidate(i)}
            for id, qty in Counter(body.itemIds).items():
                require(id in allowed_items and allowed_items[id].quantity>=qty,"Припаса нет в сумке")
            kit = story_loadout(char,items,gear160=s.get("gear160") is True, preparation166=s.get("preparation166") is True, trait169=s.get("trait169") is True)
            start = battle.advance(battle.initial(),"start",kit,s["activeEnemy"])
            start.update(hp=char.hp,stamina=min(char.stamina,kit["stamina"]),
                         selectedSupplies={str(k):v for k,v in Counter(body.itemIds).items()})
            life153.start_marker(start)
            if settings.enable_elite226 and s["activeEnemy"] == "pilot_marsh_hunter":
                from hashlib import sha256
                from app.domains.combat import elite226
                # One committed encounter sequence; replay/reload uses saved marker.
                seed = int.from_bytes(sha256(f"{char.id}:{s['attempt']}".encode()).digest()[:4], "big")
                elite226.pin(start,seed)
            if settings.enable_wear222:
                weapon_id=gear_rows(items).get("weapon")
                wear222.pin(start,next((row for row in items if str(row.id)==weapon_id),None))
            magic_mire.pin(start,gear_rows(items).get("weapon"))
            s.update(status="combat",attempt=s["attempt"]+1,battle=start,gearRows=gear_rows(items))
            bestiary084.observe(char, s["activeEnemy"], start)
            if mire_card714.try_start(db,char,s,items) and mire_card714.v3(s[mire_card714.KEY]):
                from app.domains.combat import mire_presentation714 as ui714
                ui714.start(char,s,items);ui714.admitted(raw)
        elif action == "use_torch" or (action == "skirt_leech" and "silt_path" not in s["optional"]):
            torch = next(i for i in items if i.template_code=="hearth_torch" and i.quantity>0 and i.durability>0)
            torch.durability = max(0,torch.durability-1)
            story.change(s,action)
        elif action == "retrace_order":
            if mire060.CLUE_ID not in s["clues"]:
                require(complete_old(char,raw), "Вернись к Бориславу с ремнём со сваи")
                story.remember(s, "clues", mire060.CLUE_ID)
            story.change(s,action)
        elif testimony:
            mire145.select(s, action, draining)
        elif action == "home":
            await home(db,char,s,raw)
        elif action in {"report","claim"}:
            await reward(db,char,s,items,action)
        else:
            story.change(s,action)
    if action not in legacy155.ACTIONS and not s["atHut"] and s["status"] in {"investigation", "prepare"} and (
            before_episode != s["episode"] or action in {"investigate", "resume"}):
        await legacy155.offer(db, char, raw, s, loc=legacy155.MIRE, event=s["episode"], now=life153.now())
    for entry in s["chronicle"]:
        if entry not in before:
            char.biography_log = [*(char.biography_log or []),{"ts":f"mire063:{s['revision']+1}","text":entry}]
    from app.domains.world import campaign171,xp203
    if campaign171._mire_done(s) and not campaign171._mire_done(saved or {}):
        await xp203.award(db,char,"chapter","mire")
    if receipt_context:
        new_dialogue = mire145.read_dialogue(s, draining) or {}
        response_text = (new_dialogue.get("answer") if action.startswith("lore_") else None) or (
            s.get("note") if s.get("note") != previous_note else authored_note) or " ".join(
                entry for entry in s["chronicle"] if entry not in before)
        result_after = receipts.capture(char,s,receipts.rows_after(db,char,items))
        s[receipts.KEY] = receipts.create(s["revision"]+1, receipt_context, result_before, result_after,
                                         response_text, scope="mire")
    if memory196.enabled() and receipt_context and s.get(receipts.KEY):
        outcome={**s[receipts.KEY],"changes":[*s[receipts.KEY]["changes"],*memory196.sparks_delta(memory_before,raw)]}
        await memory196.receipt(db,char,scope="mire063",location_id="mire",location_label="Старая гать",
            story_id="mire063",story_label="Чёрный Мор",stage_id=before_episode,decision_id=action,
            result=outcome,source=s["revision"]+1,extra_effects=memory196.life_effects(s.get(life153.RECEIPT) if (s.get(life153.RECEIPT) or {}).get("id")==f"mire:{s['revision']+1}" else None))
    s["revision"] += 1
    # Only this namespace and ordinary home rest scalars change. Preserve other JSON.
    raw[story.KEY] = s
    char.narrative = raw
    await db.commit()
    if action in {"investigate","resume","home"}:
        await publish_resident(db, char)
    elif map_before != map_presence154.position(char):
        await map_presence154.try_publish(db, char.hut_id)
    return chapter_response(char,s,await owned(db,char.id),draining=draining,applied=True,url=db.get_bind().url)
