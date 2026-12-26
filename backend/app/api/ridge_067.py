"""Transactional chapter 2 transport, production-gated independently of the explicit isolated fixture."""

from app.domains.world import grave173
import time
import uuid

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.combat_061 import owned
from app.core.config import settings
from app.api.hut import Database, UserId, load_character
from app.api.mire_063 import gear_rows, here, require, story_vitals
from app.domains.combat.appearance_120 import combat_appearance, ridge_render_kit
from app.domains.combat.visual186 import combat_kit186, after_kit186
from app.domains.combat import gear_062, ridge_067 as fight, fate201_magic as magic
from app.domains.combat.service import grant_item_to_character
from app.domains.crafting import ridge_gear163
from app.domains.narrative import bestiary084
from app.domains.world import chronicle158, decision_receipt163 as receipts, hunt087, legacy155, life153, mire063, ridge067 as ch, ridge_weather067 as weather, survival
from app.domains.hut.service import publish_resident
from app.domains.world import map_presence154
from app.models.game import Character, CharacterStatus, Hut, Item, ItemCategory

router = APIRouter(prefix="/v067/ridge", include_in_schema=False)
HOME_STEPS = {"briefing", "tracks", "supply", "paused", "report", "complete"}
LOOT = ch.LOOT


RECIPES = {
    "craft_cloak": ("ridge_wind_cloak","Ветровая накидка",("ridge_watch_felt","bast"),"Сохраняет тепло на ветру даже в рюкзаке, пока не повреждена полностью."),
    "craft_mallet": ("ridge_signal_mallet","Сигнальный молоточек",("hazel_rod","ridge_bell_bronze"),"Тихий сигнал отвлекает дозорного у башни."),
    "craft_marker": ("ridge_trail_marker","Метка сухой тропы",("ridge_slate","bast"),"Отмечает пройденный подход на карте."),
}


def inventory_choices(s,items):
    active={i.template_code for i in items if i.quantity>0}
    out=[]
    if s["step"] in {"supply","paused","report","complete"}:
        for action,(code,name,materials,hint) in RECIPES.items():
            if code not in active and set(materials) <= active:
                out.append(ch.row(action,f"Смастерить: {name.lower()}",hint))
        if set(s.get("gathered",())) - set(s.get("delivered",())):
            out.append(ch.row("store_findings","Разобрать находки"))
    if s["step"]=="tower" and s.get("encounter")=="lost_watchman" and "ridge_signal_mallet" in active:
        out.append(ch.row("quiet_signal","Отвести дозорного тихим сигналом"))
    return out


async def deliver(db,char,s,items):
    pack_slots=sum(i.quantity>0 and not i.equipped_slot for i in items)
    have={i.template_code for i in items if i.quantity>0}
    for key in s.get("gathered",()):
        if key in s.setdefault("delivered",[]):
            continue
        code,name=LOOT[key]
        if code not in have and pack_slots>=mire063.CARRY_LIMIT:
            continue
        await grant_item_to_character(db,char.id,char.hut_id,code,"RESOURCE",1,name)
        if code not in have:
            pack_slots+=1
            have.add(code)
        s["delivered"].append(key)
    if set(s.get("gathered",()))-set(s.get("delivered",())):
        remember_log(s,"Часть находок у Борислава. Освободи место в рюкзаке, чтобы разобрать их.")


async def craft(db,char,action,items):
    code,name,materials,_=RECIPES[action]
    selected=[]
    for material in materials:
        item=next((i for i in items if i.template_code==material and i.category==ItemCategory.RESOURCE and
                   not i.equipped_slot and i.quantity>0),None)
        require(item,"Не хватает материала для ремесла")
        selected.append(item)
    require(sum(i.quantity>0 and not i.equipped_slot for i in items) - sum(i.quantity==1 for i in selected) < mire063.CARRY_LIMIT, "Освободи место в рюкзаке")
    for i in selected:
        i.quantity-=1
        if not i.quantity:
            await db.delete(i)
    db.add(Item(owner_char_id=char.id,hut_id=char.hut_id,template_code=code,category=ItemCategory.ARMOR if code==ridge_gear163.CLOAK else ItemCategory.TOOL,
                quantity=1,durability=100,max_durability=100,
                genetics={"custom_name":name,"ridgeCraft":True}))
    from app.domains.world import xp203
    await xp203.craft(db,char,code)



RIDGE_SUPPLIES = ("field_wrap","tonic")


def available_supply(items,code):
    return next((row for row in items if row.template_code==code and row.category==ItemCategory.CONSUMABLE
                 and not row.equipped_slot and row.quantity>0),None)


def wolf_ration(s, wx, items, *, windproof):
    """Offer the paid bypass only when it saves heat and a real ration is packed."""
    if s["step"] != "markers" or s.get("encounter") != "slope_wolf" or not wx["heat"]:
        return None
    if weather.detour(wx, windproof=windproof)["heat"] >= wx["heat"]:
        return None
    return available_supply(items, "trail_ration")


def available_choices(s, wx, items, *, burdened, windproof):
    allowed = ch.choices(s, weather.weather_choices(wx, burdened=burdened, windproof=windproof))
    allowed += inventory_choices(s, items)
    if wolf_ration(s, wx, items, windproof=windproof) is not None:
        allowed.append(ch.row("distract_wolf", "Отвлечь волка пайком", "−1 паёк дозорного. Сохранишь тепло; боя не будет."))
    return allowed


def supply_pack(items):
    left=3
    pack={}
    for code in RIDGE_SUPPLIES:
        size=sum(row.quantity for row in items if row.template_code==code and row.category==ItemCategory.CONSUMABLE
                 and not row.equipped_slot and row.quantity>0)
        if count:=min(size,left):
            pack[code]=count
            left-=count
    return pack


class Command(BaseModel):
    model_config = ConfigDict(extra="forbid")
    revision: int = Field(strict=True,ge=0)
    action: str = Field(max_length=32, pattern=r"^[a-z_]+$")


def mode_for(db, raw):
    mode = ch.runtime_mode(raw, db.get_bind().url)
    if mode is None:
        raise HTTPException(404,"Не найдено")
    return mode


def worn(items, *, gear160=False):
    loadout = gear_062.build_loadout(items, gear160=gear160)
    actual = loadout.get("weapon")
    kind = loadout.get("damageType")
    style = "quick" if actual and kind == "pierce" else "heavy" if actual and kind in {"slash","cleave"} else "balanced"
    # The protected/lighter route should still work with founding gear and with bare hands.
    windproof = any(i.template_code == "ridge_wind_cloak" and i.quantity>0 and i.durability>0 for i in items)
    return style, bool(loadout.get("weight", 0)>=9), windproof


def tracked_weapon(items, item_id):
    """Only the physical weapon selected through the existing canonical kit gate."""
    if not item_id:
        return None
    return next((row for row in items if str(row.id)==item_id and row.category==ItemCategory.WEAPON
                 and row.equipped_slot and row.quantity>0),None)


def view(s, items, *, char, applied=False, mode="on"):
    from app.domains.world.visual182 import world_kit182
    _, burdened, windproof = worn(items,gear160=s.get("gear160") is True if s["away"] else settings.enable_gear160)
    wx = s["weather"] or weather.initial_weather()
    hud = weather.weather_hud(wx,burdened=burdened,windproof=windproof)
    allowed = available_choices(s, wx, items, burdened=burdened, windproof=windproof)
    if any(i.template_code=="ridge_trail_marker" and i.quantity>0 for i in items) and s.get("approach"):
        hud["hint"]+=" Своя метка отмечает знакомую сторону спуска."
    if mode == "drain" and s["step"] == "complete":
        allowed = []
    for act in allowed:
        if act["id"]=="avoid":
            loss=wx["heat"]-weather.detour(wx,windproof=windproof)["heat"]
            act["note"]="Тихий обход; тепло "+("−1" if loss else "не тратится")+"."
        if act["id"] in {"face", "prepare_boss"} and (char.hp <= 1 or char.stamina <= 0):
            way_out = "Можно обойти угрозу или вернуться." if act["id"] == "face" else "Можно вернуться к очагу."
            act.update(enabled=False, note=f"Не хватает здоровья или сил. {way_out}")
    packed=supply_pack(items) if s["step"] in {"supply","tower_prep","paused"} else None
    title,body = ch.SCENES[s["step"]]
    if s["step"]=="briefing":
        title,body,*_=ch.BRANCHES[s["firstDecision"]]
    elif s["step"]=="tracks":
        body=ch.TRACKS[s["firstDecision"]]
    elif s["step"]=="tower_prep":
        body={"shelter":"За камнем. Звон слабее, но обходить дальше.",
              "ledge":"На уступе. Боковой обход ближе, полотно ветра открыто."}.get(s.get("battleApproach"),body)
    clues = [ch.CLUES.get(k,k) for k in s["clues"]]
    # Reveal the current encounter only when the server offers its visible fight choice.
    foe = s.get("encounter")
    encounter = ({"id": foe, "name": fight.PROFILES[foe][0]}
                 if foe in fight.PROFILES and any(row["id"] == "face" for row in allowed) else None)
    recovering = s["step"] == "paused" and survival.recovery(getattr(char, "narrative", None) or {}) > 0
    battle_view = None
    if s["battle"]:
        battle_view = fight.view(s["battle"])
        battle_view["actions"] = magic.choice_rows(char, items, s["battle"])
        if identity := combat_appearance(char):
            battle_view["hero"] = identity
        if kit := ridge_render_kit(char, items, s["battle"], tracked_weapon,
                                     bell_model=s["battle"]["foe"] == fight.BOSS):
            battle_view["renderKit"] = kit
        if (hero_kit := combat_kit186(char, items, s["battle"].get("weaponItemId"), s["battle"].get("weaponCondition"))) is not None:
            battle_view["heroKit186"] = hero_kit
    return {"revision":s["revision"],"away":s["away"],"step":s["step"],"title":title,"text":body,
            "objective":ch.objective(s, allowed, recovering=recovering),
            "discovery":ch.bell_discovery122(s),"visited":s["visited"],"approach":s.get("approach"),
            "suppliesPreview":packed,"choice":s["choice"],"clues":clues,"weather":hud,"choices":[{k:v for k,v in choice.items() if k in {"id","label","enabled"}} for choice in allowed],
            **({"remains155": remains} if (remains := legacy155.public(s)) else {}),
            **({"gearWarnings":gear_062.warnings(items, boss166=s.get("preparation166") is True and any(c["id"] == "prepare_boss" for c in allowed),
                                                   equipment160=settings.enable_equipment160)} if (
                (settings.enable_gear160 if not s["away"] else s.get("gear160") is True) and
                (s["step"] in HOME_STEPS or any(c["id"] in {"face","prepare_boss"} for c in allowed))) else {}),
            **({"travelKit182": travel_kit} if s["away"] and (travel_kit := world_kit182(char, items)) is not None else {}),
            "battle":battle_view, "sparks153":life153.public(getattr(char, "narrative", None)),
            **({life153.RECEIPT:s[life153.RECEIPT]} if life153.enabled() and s.get(life153.RECEIPT) else {}),
            "vitals":story_vitals(char),"encounter":encounter,
            **({"outcome": s["presentationOutcome"]} if s.get("presentationOutcome") else {}),
            **({"heroAfter186": after} if (s.get("presentationOutcome") or {}).get("kind") in {"victory","defeat"} and (after := after_kit186(char, items)) is not None else {}),
            **({receipts.KEY:s[receipts.KEY]} if s.get(receipts.KEY) else {}),
            "consequence":ch.CONSEQUENCES[s["firstDecision"]] if s["choice"] else None,
            "reward":ch.TROPHY["name"] if s["rewardGranted"] else None,
            "note":" ".join(t for t in ((s.get("magicReceipt201") or {}).get("text") if not s["battle"] else None, s["log"][-1] if s["log"] else None) if t) or None,"applied":applied,
            **({"magicReceipt201": s["magicReceipt201"]} if s.get("magicReceipt201") else {})}


def chapter_response(s, items, *, char, mode, url, applied=False):
    from app.domains.world import campaign171
    response = view(s,items,char=char,mode=mode,applied=applied)
    response["campaign171"] = campaign171.native_projection(char,s,ch.KEY,url=url)
    return response


@router.get("")
async def get_state(user_id: uuid.UUID = UserId, db: AsyncSession = Database):
    char = await load_character(db,user_id)
    raw = char.narrative or {}
    mode = mode_for(db, raw)
    if not ch.branch(raw):
        raise HTTPException(404,"Заверши доклад после Гатейника")
    return chapter_response(ch.copy_state(raw),await owned(db,char.id),char=char,mode=mode,url=db.get_bind().url)


def after(s, step, foe=None):
    s["encounter"]=None
    ch.change(s,step)
    if foe:
        ch.notice(s,foe)


def remember_log(s, text):
    s["log"] = [*s["log"],text][-30:]


@router.post("/command")
async def command(body: Command, user_id: uuid.UUID = UserId, db: AsyncSession = Database):
    # Lock order matches the earlier chapter (hut -> character -> items).
    hut = None
    reserved={"report","home","store_findings",legacy155.SEARCH,*RECIPES}
    if body.action in reserved:
        hut_id=await db.scalar(select(Character.hut_id).where(Character.user_id==user_id))
        if hut_id is not None:
            hut=await db.get(Hut,hut_id,with_for_update=True)
    char = await load_character(db,user_id,lock=True)
    raw = dict(char.narrative or {})
    require(not grave173.any_away(raw),"Сначала вернись с Заброшенного погоста")
    require(not hunt087.away(raw), "Сначала заверши охоту")
    mode = mode_for(db, raw)
    require(ch.branch(raw),"Сначала отчитайся после Гатейника")
    s = ch.copy_state(raw)
    items = await owned(db,char.id,lock=True)
    if body.revision < s["revision"]:
        return chapter_response(s,items,char=char,mode=mode,url=db.get_bind().url)
    require(body.revision==s["revision"],"Сверь состояние Кряжа")
    require(not raw.get("edge") and not mire063.away(raw),"Сначала заверши действующий поход")
    action = body.action
    map_before = map_presence154.position(char)
    bell_visual = None
    if mode == "drain":
        require(s["step"] != "complete" and action != "depart","Новые походы на Кряж остановлены")
    if action in reserved:
        require(hut is not None and hut.id==char.hut_id,"Состав избы изменился")
    from_step = s["step"]
    from app.domains.world import decision_memory196 as memory196
    memory_step=s["step"]
    memory_raw=dict(raw)
    receipt_context = None
    def receipt_state():
        return {**s, "bag": {LOOT[key][0]: {"name":LOOT[key][1], "qty":1}
                            for key in s.get("gathered", ()) if key in LOOT and key not in s.get("delivered", ())}}
    s.pop(receipts.KEY, None)
    s.pop("magicReceipt201", None)
    if action not in legacy155.ACTIONS:
        s.pop(legacy155.KEY, None)
        if action in {"depart", "resume"}:
            s.pop(legacy155.USED, None)
    if action in legacy155.ACTIONS:
        require(s["away"] and s["step"] not in {"battle", "return"} and s.get(legacy155.KEY), "Нет доступной находки")
        await legacy155.act(db, char, s, action=action, now=life153.now(), items=items)
    elif s["step"]=="battle":
        require(s["away"] and char.status==CharacterStatus.EXPEDITION,"Схватка не началась")
        bit=None
        if action in RIDGE_SUPPLIES:
            bit=available_supply(items,action)
            require(bit is not None,"Припас закончился или не взят")
        previous=s["battle"]
        slot=previous.get("weaponItemId")
        weapon=tracked_weapon(items,slot)
        if slot and previous.get("weaponCondition") is not None:
            current=max(0,weapon.durability) if weapon is not None else 0
            previous={**previous,"weaponCondition":min(previous["weaponCondition"],current)}
        if kit := previous.get("gearKit"):
            from copy import deepcopy
            previous = deepcopy(previous)
            gear_062.reconcile(kit, previous["gearCondition"], previous["gearRows"], gear_rows(items), items)
        try:
            bell_visual = {} if previous["foe"] == fight.BOSS and action != "retreat" else None
            s["battle"] = await magic.advance_locked(db,char,raw,items,previous,action,bell_visual=bell_visual)
        except ValueError as exc:
            raise HTTPException(409,str(exc)) from exc
        if bit is not None:
            bit.quantity-=1
            if bit.quantity==0:
                await db.delete(bit)
        b=s["battle"]
        if receipt := b.get("incantationReceipt201"):
            s["magicReceipt201"] = {**receipt, "text": b["lastEvent"]}
        bestiary084.observe(char, b["foe"], b, won=b["status"] == "victory")
        if weapon is not None and b.get("weaponCondition") is not None:
            # Validated under the same character/item locks as the authoritative
            # revision and the consumable. A repeated POST never gets this far.
            weapon.durability=min(weapon.durability,b["weaponCondition"])
        if b.get("gearKit"):
            gear_062.persist_ridge_armor(b,b["gearRows"],gear_rows(items),items)
        char.hp=min(char.max_hp,max(1,b["hp"]))
        char.stamina=min(char.max_stamina,b["stamina"])
        if b["status"] in {"victory","defeat","retreated"}:
            s["presentationOutcome"]={"kind": "retreat" if b["status"]=="retreated" else b["status"], "enemyId": b["foe"]}
        if b["status"]=="victory":
            from app.domains.world import xp203
            await xp203.award(db,char,"boss" if b["foe"]==fight.BOSS else "enemy",b["foe"])
            s["battle"]=None
            if b["foe"]==fight.BOSS:
                s["bossDefeated"]=True
                s["checkpoint"]="decision"
                after(s,"decision")
                remember_log(s,"Глухой Звонарь повержен. Теперь реши, кому доверить дорогу.")
                await chronicle158.record(db, "boss", [char], f"boss:{char.id}:{b['foe']}",
                                          landmark=f"boss:{b['foe']}")
            else:
                ch.remember(s,"settled",b["foe"])
                after(s,s["battleReturn"])
                remember_log(s,"Столкновение позади. Следы и записи не потеряны.")
        elif b["status"] in {"defeat","retreated"}:
            if b["status"] == "defeat" and b["hp"] <= 0:
                foe = b["foe"]
                entries = [(k, *LOOT[k]) for k in s.get("gathered", ())
                           if k not in s.get("delivered", ())]
                outcome = await life153.defeat(
                    db, char, raw, previous, key=f"ridge:{s['revision']+1}",
                    encounter=life153.foe_class(foe, fight.BOSS),
                    place="Сухой Кряж", cause=fight.PROFILES[foe][0], enemy=foe,
                    event_id=s.get("battleReturn"), items=items, bag=life153.held_loot(entries), location155=legacy155.RIDGE,
                )
                if outcome:
                    s[life153.RECEIPT] = outcome
                    lost = life153.lost_entry_ids(entries, outcome)
                    s["gathered"] = [k for k in s.get("gathered", ()) if k not in lost]
            s["battle"]=None
            s["recover"]=b["status"]=="defeat"
            s["checkpoint"]=s["battleReturn"]
            s["resumeFoe"]=None if b["foe"]==fight.BOSS else b["foe"]
            after(s,"return")
            remember_log(s,"Возвращайся в избу. Все собранные свидетельства сохранены.")
    else:
        style,burdened,windproof=worn(items,gear160=s.get("gear160") is True if s["away"] else settings.enable_gear160)
        wx=s["weather"] or weather.initial_weather()
        allowed = available_choices(s, wx, items, burdened=burdened, windproof=windproof)
        require(action in {c["id"] for c in allowed}, "Действие недоступно")
        if action not in {"face","prepare_boss","home","depart","resume"}:
            receipt_context = receipts.chapter_choice(ch.SCENES[s["step"]][0], allowed, action)
            result_before = receipts.capture(char,receipt_state(),items)
            prior_log = tuple(s["log"])
            prior_clues = set(s["clues"])
        s.pop("presentationOutcome",None)  # render-only receipt for the latest accepted action
        if s["step"] in HOME_STEPS:
            require(here(char,raw),"Сначала вернись к Бориславу в избу")
        else:
            require(s["away"] and char.status==CharacterStatus.EXPEDITION,"Начни поход в избе")
        if action=="talk":
            ch.remember(s,"clues",ch.BRANCHES[s["firstDecision"]][3])
            ch.change(s,"tracks")
        elif action=="read_signal_track":
            ch.change(s,"supply")
        elif action in {"depart","resume"}:
            life153.ensure_alive(raw)
            s.pop(life153.RECEIPT, None)
            require(not survival.recovery(raw),"Сначала отдохни у печи")
            survival.interrupt_bed_sleep(raw)
            house = hut if hut is not None else await db.get(Hut,char.hut_id)
            survival.rest(char,raw,int(time.time()),hearth_flags=(house.world_flags or {}) if house else {})
            require(char.status==CharacterStatus.IDLE and char.hp>1,"Восстанови силы у очага")
            char.status=CharacterStatus.EXPEDITION
            s["away"]=True
            s["gear160"]=bool(settings.enable_gear160)
            s["preparation166"]=bool(settings.enable_preparation166)
            from app.domains.combat import traits169
            s["trait169"]=traits169.enabled()
            s["weather"]=weather.initial_weather()
            ch.change(s,s["checkpoint"] if action=="resume" else "ascent")
            if foe:=s.pop("resumeFoe",None):
                ch.notice(s,foe)
        elif action in {"ridge_high","ridge_low","ridge_shelter"}:
            s["weather"]=weather.step_weather(wx,action,burdened=burdened,windproof=windproof)
            if s["weather"]["pace"]>=2:
                s["approach"]=s["weather"]["route"]
                after(s,"markers","slope_wolf" if s["approach"]=="high" else "bell_raven")
        elif action in {"avoid","quiet_signal","distract_wolf"}:
            if action=="distract_wolf":
                ration = wolf_ration(s, wx, items, windproof=windproof)
                require(ration is not None, "Подходящего пайка нет")
                ration.quantity -= 1
                if not ration.quantity:
                    await db.delete(ration)
                s["weather"] = weather.detour(wx, windproof=True)
                remember_log(s, "Волк свернул к пайку. Твой переход обошёлся без потери тепла.")
            ch.remember(s,"settled",s["encounter"])
            s["encounter"]=None
            if action=="avoid":
                s["weather"]=weather.detour(wx,windproof=windproof)
                lost=wx["heat"]-s["weather"]["heat"]
                remember_log(s,"Переждал шум. Обход отнял одно тепло." if lost else
                               "Прошёл под камнями, шум не поднялся.")
            elif action=="quiet_signal":
                remember_log(s,"Молоточек отвёл дозорного от входа.")
        elif action in {"face","prepare_boss"}:
            life153.ensure_alive(raw)
            s.pop(life153.RECEIPT, None)
            require(char.hp>1 and char.stamina>0,"Не хватает сил. Можно вернуться через укрытие.")
            require(action=="face" or ch.CLUES.keys() <= set(s["clues"]),"Сначала найди подлинный сигнал")
            foe=s["encounter"] if action=="face" else fight.BOSS
            s["battleReturn"]=s["step"]
            env=weather.weather_hud(wx,burdened=burdened,windproof=windproof)
            route="ledge" if s.get("approach")=="high" else "shelter" if s.get("approach")=="low" else "main"
            if action=="prepare_boss":
                route=s.get("battleApproach",route)
            cold_cost=2 if env["heat"]==0 else 0
            rows=gear_rows(items)
            slot=rows.get("weapon")
            equipped=tracked_weapon(items,slot)
            kit=gear_062.build_loadout(items,gear160=s.get("gear160") is True, preparation166=s.get("preparation166") is True, trait169=s.get("trait169") is True)
            s["battle"]=fight.start(foe,hp=char.hp,stamina=max(1,char.stamina-cold_cost),route=route,
                                   seed=(char.id.int+s["revision"])%12,style=style,supplies=supply_pack(items),
                                   weapon_condition=max(0,equipped.durability) if equipped is not None else None,
                                   combat_balance=fight.STORY_BALANCE if foe != fight.BOSS else None,gear_loadout=kit)
            if gear_062.is_versioned(kit):
                s["battle"]["gearRows"]=rows
            if equipped is not None:
                s["battle"]["weaponItemId"]=slot
            s["battle"]["maxHp"]=char.max_hp
            magic.pin_battle(s["battle"],getattr(settings,"enable_fate201",False))
            life153.start_marker(s["battle"])
            ch.change(s,"battle")
            bestiary084.observe(char, foe, s["battle"])
        elif action=="check_marks":
            ch.remember(s,"clues","mark_rune")
            after(s,"witness","boundary_guard")
        elif action=="trace_tracks":
            ch.remember(s,"clues","bootprints")
            after(s,"watch","frost_wanderer")
        elif action=="read_ledger":
            ch.remember(s,"clues","watch_ledger")
            after(s,"tower","lost_watchman")
        elif action=="inspect_tower":
            s["battleApproach"]="ledge" if s.get("approach")=="high" else "shelter"
            ch.change(s,"tower_prep")
        elif action in {"prepare_shelter","prepare_ledge"}:
            s["battleApproach"]="shelter" if action=="prepare_shelter" else "ledge"
        elif action in LOOT:
            if action not in s.setdefault("gathered",[]):
                s["gathered"].append(action)
                remember_log(s,f"До возвращения в избу: {LOOT[action][1]}.")
        elif action in ch.DECISIONS:
            require(s.get("bossDefeated") and not s["choice"],"Решение уже принято")
            s["choice"]=action
            after(s,"return")
            remember_log(s,ch.DECISIONS[action][1])
        elif action=="home":
            s["presentationOutcome"]={"kind":"home"}
            s["weather"]=weather.step_weather(wx,"home",burdened=burdened,windproof=windproof)
            if s["step"]!="return":
                s["checkpoint"]=s["step"]
                s["resumeFoe"]=s.get("encounter")
            after(s,"report" if s["choice"] else "paused")
            s["away"]=False
            char.status=CharacterStatus.IDLE
            char.room_location="izba"
            now=int(time.time())
            raw.update(room="izba",rest=now,rest_s=0,rest_h=0)
            await deliver(db,char,s,items)
            if s.pop("recover",False):
                raw["recover_until"]=now+survival.rules["recovery_seconds"]
                char.has_chill=True
        elif action=="store_findings":
            await deliver(db,char,s,items)
        elif action in RECIPES:
            await craft(db,char,action,items)
            remember_log(s,"Приготовлено для дороги: "+RECIPES[action][1]+".")
        elif action=="report":
            require(s["choice"] in ch.DECISIONS and s.get("bossDefeated") and not s["rewardGranted"],"Доклад недоступен")
            code=ch.TROPHY["code"]
            if not any(i.template_code==code and i.quantity>0 for i in items):
                require(sum(i.quantity>0 and not i.equipped_slot for i in items)<mire063.CARRY_LIMIT,
                        "Освободи одно место для трофея. Борислав сохранит его.")
                db.add(Item(id=uuid.uuid5(char.id,code),owner_char_id=char.id,hut_id=char.hut_id,
                            template_code=code,category=ItemCategory.QUEST,quantity=1,
                            genetics={"custom_name":ch.TROPHY["name"],"storyReward":code}))
            s["rewardGranted"]=True
            ch.change(s,"complete")
            msg=ch.CONSEQUENCES[s["firstDecision"]]+" Получено: "+ch.TROPHY["name"]+"."
            char.biography_log=[*(char.biography_log or []),{"ts":f"ridge067:{s['revision']+1}","text":msg}]
            remember_log(s,msg)
    if action not in legacy155.ACTIONS and s["away"] and s["step"] not in {"battle", "return"} and (
            from_step != s["step"] or action in {"depart", "resume"}):
        await legacy155.offer(db, char, raw, s, loc=legacy155.RIDGE, event=s["step"], now=life153.now())
    from app.domains.world import campaign171,xp203
    if from_step!="complete" and campaign171._ridge_done(s):
        await xp203.award(db,char,"chapter","ridge")
    if receipt_context:
        prose = s["log"][-1] if s["log"] and tuple(s["log"]) != prior_log else ""
        if action == "ridge_high":
            prose = "Открытый гребень остаётся позади."
        elif action == "ridge_low":
            prose = "Твой путь лежал подветренной тропой."
        elif action == "ridge_shelter":
            prose = "Удалось укрыться у камней."
        elif action == "prepare_shelter":
            prose = "Перед боем занято каменное укрытие."
        elif action == "prepare_ledge":
            prose = "Перед боем занят уступ."
        elif action == "inspect_tower":
            prose = "Основание Звонницы осмотрено. Можно выбрать позицию перед боем."
        elif action == "read_signal_track":
            prose = ch.TRACKS[s["firstDecision"]]
        elif not prose:
            clues = [ch.CLUES.get(key,key) for key in s["clues"] if key not in prior_clues and key in ch.CLUES]
            if clues:
                prose = "Новые свидетельства: " + ", ".join(clues) + "."
        # Craft and direct rewards can create rows under the existing lock.
        # The existing list plus pending new rows is sufficient except bulk delivery,
        # which may flush new stacks before returning; query once in that rare path.
        final_items = receipts.rows_after(db,char,await owned(db,char.id,lock=True) if action=="store_findings" else items)
        result_after = receipts.capture(char,receipt_state(),final_items)
        s[receipts.KEY] = receipts.create(s["revision"]+1, receipt_context, result_before, result_after, prose, scope="ridge")
    if memory196.enabled() and receipt_context and s.get(receipts.KEY):
        await memory196.receipt(db,char,scope="ridge067",location_id="ridge",location_label="Сухой Кряж",
            story_id="ridge067",story_label="Следы к звоннице",stage_id=memory_step,decision_id=action,
            result={**s[receipts.KEY],"changes":[*s[receipts.KEY]["changes"],*memory196.sparks_delta(memory_raw,raw)]},
            source=s["revision"]+1,extra_effects=memory196.life_effects(s.get(life153.RECEIPT) if (s.get(life153.RECEIPT) or {}).get("id")==f"ridge:{s['revision']+1}" else None))
    s["revision"]+=1
    char.narrative={**raw,ch.KEY:s}
    await db.commit()
    if action in {"depart","resume","home"}:
        await publish_resident(db, char)
    elif map_before != map_presence154.position(char):
        await map_presence154.try_publish(db, char.hut_id)
    response = chapter_response(s,await owned(db,char.id),char=char,applied=True,mode=mode,url=db.get_bind().url)
    if bell_visual:
        response["bellTurn"] = bell_visual
    return response
