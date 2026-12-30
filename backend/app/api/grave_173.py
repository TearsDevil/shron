"""Transactional native chapter transport, using established authoring and combat.

All choices, chapter transitions, battle state and rewards are server-owned.
Only read-only projections are returned on stale retries.
"""
from __future__ import annotations

import time
import uuid
from copy import deepcopy

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.combat_061 import owned
from app.api.hut import Database,UserId,load_character
from app.api.mire_063 import gear_rows,here,require,story_vitals
from app.api.ridge_067 import available_supply,supply_pack,tracked_weapon,worn,RIDGE_SUPPLIES
from app.core.config import settings
from app.domains.combat import gear_062,ridge_067 as fight,traits169
from app.domains.combat.appearance_120 import combat_appearance,ridge_render_kit,visual_accessories179d
from app.domains.combat.visual186 import combat_kit186, after_kit186
from app.domains.combat.service import grant_item_to_character
from app.domains.hut.service import publish_resident
from app.domains.narrative import bestiary084
from app.domains.narrative.repository_030 import restore
from app.domains.world import adventure164,campaign171,chronicle158,decision_receipt163 as receipts,grave173 as ch
from app.domains.world import hunt087,legacy155,life153,map_presence154,mire063,ridge067,survival
from app.models.game import Character,CharacterStatus,Hut

router=APIRouter(prefix="/v173/graveyard",include_in_schema=False)


class Command(BaseModel):
    model_config=ConfigDict(extra="forbid")
    revision:int=Field(ge=0,strict=True)
    action:str=Field(min_length=1,max_length=64,pattern=r"^[a-z0-9_.]+$")


def assert_admission(char,raw,*,chapter=ch):
    require(chapter.eligible(raw) or chapter.away(raw),getattr(chapter,"ADMISSION","Сначала заверши историю Кряжа и расследование погреба."))
    if not chapter.enabled() and not chapter.away(raw) and not chapter.saved(raw):
        raise HTTPException(404,"Исследование пока недоступно.")


def chapter_text(scene,s):
    text=scene.get("text","")
    known=set(s.get("flags",()))
    for part in scene.get("variants",()):
        if part.get("flag") in known:
            text+=" "+part["text"]
    return text


def project(char,s,items,*,url,applied=False,chapter=ch):
    ch=chapter
    alternate=ch.KEY!="grave173"
    raw=char.narrative or {}
    data=ch.catalogue()
    stage=s.get("step")
    scene=ch.active_scene(s) or {}
    draining=not ch.enabled()
    ending=ch.endings().get(s.get("ending"))
    if ch.complete(s) and ending:
        title=ending["title"];text=ending["description"]
        objective=getattr(ch,"COMPLETION",None) or ("Доступная глава завершена. Знахарский чулан пока физически закрыт." if alternate else
                   "Доступная глава завершена. Отмечен запечатанный путь; физическая плавильня ещё недоступна.")
    elif stage=="paused":
        title="У очага";text="Расследование можно продолжить с отмеченного места. Улики и принятые решения сохранены."
        objective="Соберись и вернись к корневой арке." if ch.KEY=="leshy179" else "Соберись и вернись в Разлом под корнями." if ch.KEY=="rune193" else "Соберись и вернись в Капище." if ch.KEY=="shrine178" else "Соберись и вернись на Каменную межу." if alternate else "Соберись и вернись на Погост."
    elif stage=="battle":
        title="Испытание бурелома" if ch.KEY=="leshy179" else "У каменного стража";text=scene.get("text","")
        objective="Читай движения хозяина леса, выбирай подходящую тактику." if ch.KEY=="leshy179" else "Следи за стойкой Межевого сторожа."
    else:
        title=scene.get("title",data["title"]);text=chapter_text(scene,s)
        if alternate:
            if not s.get("away") and ch.location(s)!=char.room_location:
                # The goal can lead the player to the next existing room;
                # prose and choices remain private until actual arrival.
                title="Следующая часть расследования"
                text="Улики и принятые решения сохранены. Доберись до указанного места, чтобы узнать больше."
            else:
                text+=ch.scene_context(char,scene)
                if ch.KEY=="rune193" and stage=="route":
                    text+=" "+ch.key_status(s,items)
        objective=scene.get("objective","Продолжить расследование.")
    result=dict(revision=s.get("revision",0),away=bool(s.get("away")),step=stage,title=title,text=text,
                objective=objective,choices=ch.choices(char,s,items,draining=draining) if stage=="battle" else [
                    {k:v for k,v in row.items() if k in {"id","label","enabled"}}
                    for row in ch.choices(char,s,items,draining=draining)],
                clues=(ch.clue_rows(s) if alternate else [{"id":key,**data["clues"][key]} for key in s.get("clues",()) if key in data["clues"]]),
                vitals=story_vitals(char),sparks153=life153.public(raw),applied=applied,
                complete=ch.complete(s),viewerId=str(char.id),memory196Enabled=settings.enable_decision_memory196,reward=s.get("rewardText"),note=s.get("lastNote"))
    if s.get("magicReceipt201"):result["magicReceipt201"]=s["magicReceipt201"]
    # Read-only native chapter projection uses the same campaign book as the
    # actual shelter response, including the just-accepted revision.
    projected_raw={**raw,ch.KEY:s}
    if alternate:
        result.update(location=ch.location(s),currentRoom=char.room_location,region=ch.REGION,relic=ch.relic(s))
        if ch.KEY in {"shrine178","leshy179"} and scene.get("art") and stage not in {"paused","complete"} and (s.get("away") or char.room_location==ch.location(s)):
            result["art"]=scene["art"]
        if ch.KEY=="rune193" and stage=="records" and "FLAG_193_VELTA_KNOWN" in s.get("flags",()) and char.room_location=="izba":
            result["speaker"]="velta"
        if ch.KEY=="shrine178" and (s.get("away") or any(site["flag"] in s.get("flags",()) for site in data.get("sites",()))):
            result["sites"]=[{"id":site["id"],"title":site["title"],"visited":site["flag"] in s.get("flags",())} for site in data.get("sites",())]
    result["campaign171"]=campaign171.project(projected_raw,
        {"done":True,({"rune193":"runeStory","leshy179":"leshyStory","shrine178":"shrineStory","starosta177":"starostaStory","memory175":"memoryStory"}.get(ch.KEY,"graveStory")):ch.entry(projected_raw),"recover":survival.recovery(raw),
         "sparks153":result["sparks153"],"room":raw.get("room","izba")},
        restore(char),mire_scope=mire063.binding_scope(url),ridge_url=url,biography=char.biography_log or [])
    if ch.KEY=="leshy179" and stage=="challenge":
        # Authoritative, read-only precursor for demand-loading approved art.
        result["visualAccessories"]=visual_accessories179d(items)
    if b:=s.get("battle"):
        battle=fight.view(b)
        from app.domains.combat.fate201_magic import choice_rows
        battle["actions"]=choice_rows(char,items,b)
        if draining:
            battle["actions"]=[x for x in battle["actions"] if x["id"]=="retreat"]
        if identity:=combat_appearance(char):
            battle["hero"]=identity
        if kit:=ridge_render_kit(char,items,b,tracked_weapon,bell_model=True,visual_accessories=ch.KEY=="leshy179"):
            battle["renderKit"]=kit
        if ch.KEY != "leshy179" and (hero_kit := combat_kit186(char, items, b.get("weaponItemId"), b.get("weaponCondition"))) is not None:
            battle["heroKit186"] = hero_kit
        result["battle"]=battle
        if ch.KEY=="leshy179":
            result["knowledge"] = " · ".join(ch.catalogue()["clues"][key]["title"] for key in ch.tactical_clues(s))
        elif data.get("weakness_flag") in s.get("flags",()):
            result["knowledge"]="Клейма показали непрочную боковую стойку. Обход открывает брешь; встречай прямой выпад защитой."
    if (stage==data.get("encounter_scene","s09") or ch.KEY=="leshy179" and stage=="depart") and settings.enable_gear160:
        result["gearWarnings"]=gear_062.warnings(items,boss166=(s.get("preparation166") is True or ch.KEY=="leshy179"),equipment160=settings.enable_equipment160)
    if recovery:=survival.recovery(raw):
        result["recoverySeconds"]=recovery
    if remains:=legacy155.public(s):
        result["remains155"]=remains
    for key in (receipts.KEY,life153.RECEIPT,"outcome"):
        if s.get(key):
            result[key]=s[key]
    if ch.KEY != "leshy179" and (s.get("outcome") or {}).get("kind") in {"victory", "defeat"} and (after := after_kit186(char, items)) is not None:
        result["heroAfter186"] = after
    return result


@router.get("")
async def snapshot(user_id:uuid.UUID=UserId,db:AsyncSession=Database):
    return await chapter_snapshot(user_id,db)


async def chapter_snapshot(user_id,db,*,chapter=ch):
    char=await load_character(db,user_id)
    raw=char.narrative or {}
    assert_admission(char,raw,chapter=chapter)
    return project(char,chapter.state(raw),await owned(db,char.id),url=db.get_bind().url,chapter=chapter)


def remember(s, key, value):
    if value not in s.setdefault(key,[]):
        s[key].append(value)


def completed_stage(s,scene,prose):
    remember(s,"completedStages",scene["id"])
    s.setdefault("notes",{})[scene["id"]]=prose


def log_choice(s,scene,choice):
    row={"stage":scene["id"],"id":choice["id"],"title":choice["label"],"text":choice["result_text"]}
    if not any(x.get("stage")==row["stage"] and x.get("id")==row["id"] for x in s.get("decisions",())):
        s.setdefault("decisions",[]).append(row)


async def authored_effects(db,char,raw,s,items,choice,*,chapter=ch):
    ch=chapter
    base=[]
    for effect in choice.get("effects",()):
        if effect["type"]=="delayed" and effect.get("at"):
            key=effect["id"]
            if key not in s["appliedDelayed"]:
                s["pending"].setdefault(key,dict(effect))
        else:
            base.append(effect)
    return await adventure164._effects(db,char,raw,s,items,s,ch.catalogue(),choice["id"],base)


async def transition(db,char,raw,s,items,next_step,*,chapter=ch):
    ch=chapter
    require(next_step in ch.scenes(),"Неизвестный этап расследования.")
    s["step"]=next_step
    notes=[]
    for key,effect in list(s["pending"].items()):
        if effect.get("at")!=next_step:
            continue
        del s["pending"][key]
        if key in s["appliedDelayed"]:
            continue
        remember(s,"appliedDelayed",key)
        if flag:=effect.get("flag"):
            remember(s,"flags",flag)
        if delta:=effect.get("stamina"):
            await adventure164._effects(db,char,raw,s,items,s,ch.catalogue(),key,[{"type":"stamina","delta":delta}])
        if hp:=effect.get("hp"):
            await adventure164._effects(db,char,raw,s,items,s,ch.catalogue(),key,[{"type":"hp","delta":hp}])
        notes.append(effect["text"])
        s.setdefault("decisions",[]).append({"stage":next_step,"id":key,"title":"Позднее последствие","text":effect["text"]})
    return notes


async def deliver(db,char,s):
    # Same native resource-stack grant as ordinary trips; actual bag only. The
    # authoritative row lock + emptying the bag prevents replay duplication.
    for code,row in list(s.get("bag",{}).items()):
        if row.get("qty",0)>0:
            await grant_item_to_character(db,char.id,char.hut_id,code,row["category"],row["qty"],row["name"])
    s["bag"]={}


async def pause_at_home(db,char,raw,s,*,checkpoint,defeated=False,result=None):
    if defeated:
        char.hp=max(1,char.hp)
        raw["recover_until"]=int(time.time())+survival.rules["recovery_seconds"]
        char.has_chill=True
    char.status=CharacterStatus.IDLE
    char.room_location="izba"
    point=raw.get("position",[185,765])
    char.pos_x,char.pos_y=point[0]/540,point[1]/960
    raw.update(room="izba",rest=int(time.time()),rest_s=0,rest_h=0)
    if s.get("poison"):
        raw["poison"]=max(raw.get("poison",0),s["poison"])
    await deliver(db,char,s)
    s.update(away=False,step="paused",checkpoint=checkpoint,battle=None)
    s.pop("battleNext",None)
    s.pop("battleEarned",None)
    if result:
        s[life153.RECEIPT]=result


def depart(char,raw,s,items,*,hearth_flags=None):
    life153.ensure_alive(raw)
    require(here(char,raw) and not survival.recovery(raw),"Сначала восстановись у очага.")
    survival.rest(char,raw,int(time.time()),hearth_flags=hearth_flags)
    require(char.status==CharacterStatus.IDLE and char.hp>1 and char.stamina>0,"Восстанови здоровье и силы.")
    survival.interrupt_bed_sleep(raw)
    char.status=CharacterStatus.EXPEDITION
    s["away"]=True
    s["gear160"]=bool(settings.enable_gear160)
    s["preparation166"]=bool(settings.enable_preparation166)
    s["trait169"]=traits169.enabled()
    s["poison"]=raw.get("poison",0)
    s["sick"]=bool(s["poison"])
    traits169.pin_journey(s,items)
    life153.start_marker(s)
    s.pop(life153.RECEIPT,None)
    s.pop(legacy155.USED,None)


def start_battle(char,s,items,next_step,*,chapter=ch):
    ch=chapter
    require(s.get("away") and char.status==CharacterStatus.EXPEDITION and char.hp>1 and char.stamina>0,
            "Сначала проверь здоровье и силы.")
    life153.ensure_alive(char.narrative)
    known=set(s.get("flags",()))
    weak=ch.catalogue().get("weakness_flag") in known
    # Existing route and opening mechanics: learned weakness starts one
    # genuinely open stance, a side approach adds its existing flank bonus.
    route="ledge" if weak else "shelter" if ch.catalogue().get("quiet_flag","FLAG_173_QUIET_ROUTE") in known else "main"
    rows=gear_rows(items)
    actual=tracked_weapon(items,rows.get("weapon"))
    style,_,_=worn(items,gear160=s.get("gear160") is True)
    kit=gear_062.build_loadout(items,gear160=(s.get("gear160") is True or ch.KEY=="leshy179"),
             preparation166=(s.get("preparation166") is True or ch.KEY=="leshy179"),trait169=s.get("trait169") is True)
    battle=fight.start(ch.FOE,hp=char.hp,stamina=char.stamina,route=route,
      seed=(char.id.int+s["revision"])%12,style=style,supplies=supply_pack(items),
      weapon_condition=max(0,actual.durability) if actual is not None else None,
      combat_balance=fight.STORY_BALANCE,gear_loadout=kit,
      **({"leshy_clues":ch.tactical_clues(s)} if ch.KEY=="leshy179" else {}))
    battle["maxHp"]=char.max_hp
    battle["opening"]=bool(weak)
    if actual is not None:
        battle["weaponItemId"]=rows["weapon"]
    if gear_062.is_versioned(kit):
        battle["gearRows"]=rows
    from app.domains.combat.fate201_magic import pin_battle
    pin_battle(battle,getattr(settings,"enable_fate201",False))
    life153.start_marker(battle)
    bestiary084.observe(char,ch.FOE,battle)
    s.update(step="battle",checkpoint=s["step"],battleNext=next_step,battle=battle)


async def battle_step(db,char,raw,s,items,action,*,chapter=ch):
    ch=chapter
    require(s["away"] and char.status==CharacterStatus.EXPEDITION,"Схватка не началась.")
    previous=deepcopy(s["battle"])
    bit=None
    if action in RIDGE_SUPPLIES:
        bit=available_supply(items,action)
        require(bit is not None,"Припас закончился или не взят.")
    slot=previous.get("weaponItemId")
    weapon=tracked_weapon(items,slot)
    if slot and previous.get("weaponCondition") is not None:
        previous["weaponCondition"]=min(previous["weaponCondition"],max(0,weapon.durability) if weapon is not None else 0)
    if kit:=previous.get("gearKit"):
        gear_062.reconcile(kit,previous["gearCondition"],previous["gearRows"],gear_rows(items),items)
    try:
        from app.domains.combat import fate201_magic as magic
        b=await magic.advance_locked(db,char,raw,items,previous,action)
    except ValueError as exc:
        raise HTTPException(409,str(exc)) from exc
    if bit is not None:
        bit.quantity-=1
        if not bit.quantity:
            await db.delete(bit)
    s["battle"]=b
    s.pop("magicReceipt201",None)
    if receipt:=b.get("incantationReceipt201"):
        s["magicReceipt201"]={**receipt,"text":b["lastEvent"]}
    bestiary084.observe(char,b["foe"],b,won=b["status"]=="victory")
    if weapon is not None and b.get("weaponCondition") is not None:
        from app.domains.crafting import cudgel266
        foe=b["foe"]
        encounter=((char.bestiary084 or {}).get(foe) or {}).get("encounters",0)
        context=f"chapter:{ch.KEY}:{foe}:{encounter}"
        prior=weapon.durability
        if cudgel266.enabled() and b["weaponCondition"] < prior:
            category=life153.foe_class(foe,getattr(ch,"FOE",None))
            cudgel266.record_use(char,context,"Глава",item=weapon,
                                 category="boss" if category=="boss" else "dangerous" if category=="elite" else "ordinary",
                                 location=ch.KEY,opponent=foe)
            cudgel266.record_break(weapon,prior,b["weaponCondition"],source="Сражение в главе")
        weapon.durability=min(prior,b["weaponCondition"])
        if cudgel266.enabled() and b["status"]!="active":
            cudgel266.record_result(char,weapon,context,b["status"],opponent=foe)
    if b.get("gearKit"):
        gear_062.persist_ridge_armor(b,b["gearRows"],gear_rows(items),items)
    char.hp=min(char.max_hp,max(1,b["hp"]))
    char.stamina=min(char.max_stamina,b["stamina"])
    if b["status"]=="active":
        return b.get("lastEvent") or ""
    status=b["status"]
    magic_note=(b.get("lastEvent") or "")+" " if b.get("incantationReceipt201") else ""
    s["outcome"]={"kind":"retreat" if status=="retreated" else status,"enemyId":b["foe"]}
    if status=="victory":
        from app.domains.world import xp203
        await xp203.award(db,char,"boss" if life153.foe_class(b["foe"],getattr(ch,"FOE",None))=="boss" else "enemy",b["foe"])
        s["guardianVictory"]=True
        scene=ch.scenes()[s["checkpoint"]]
        if ch.KEY!="grave173":
            s["encounterResolved"]=True
            for key,values in s.pop("battleEarned",{}).items():
                for value in values:
                    remember(s,key,value)
        prose=ch.catalogue().get("victory_text","Межевой сторож повержен. Уцелела ведомость у каменного затвора.")
        completed_stage(s,scene,prose)
        next_step=s.pop("battleNext")
        s.update(battle=None)
        s.pop("checkpoint",None)
        notes=await transition(db,char,raw,s,items,next_step,chapter=ch)
        if ch.KEY=="leshy179":
            await chronicle158.record(db,"boss",[char],f"boss:{char.id}:{ch.FOE}",landmark=f"boss:{ch.FOE}")
        return magic_note+" ".join([prose,*notes])
    result=None
    if status=="defeat" and b["hp"]<=0:
        result=await life153.defeat(db,char,raw,previous,key=f"{ch.KEY}:{s['revision']+1}",
            encounter=life153.foe_class(ch.FOE,ch.FOE if ch.KEY=="leshy179" else None),place=getattr(ch,"PLACE","Заброшенный погост"),cause=fight.PROFILES[ch.FOE][0],
            enemy=ch.FOE,event_id=ch.KEY+":"+s["checkpoint"],items=items,bag=s["bag"],
            location155="road:"+ch.REGION)
    await pause_at_home(db,char,raw,s,checkpoint=s["checkpoint"],defeated=status=="defeat",result=result)
    if ch.KEY=="leshy179":
        if result and result.get("lost_spark"):
            return magic_note+"Предел удержал Леший. Потеряна искра; восстановись у очага, прежде чем повторить испытание. Улики не исчезли."
        if status=="defeat":
            return magic_note+"Силы иссякли у корней. Восстановись у очага; испытание предстоит пройти вновь, а улики сохранились."
        return magic_note+"Отступление из бурелома; победа не засчитана, искры не потеряны. Возвращайся после подготовки."
    return magic_note+"Ты снова у очага. Улики сохранены; расследование продолжится с места схватки."


@router.post("/command")
async def command(body:Command,user_id:uuid.UUID=UserId,db:AsyncSession=Database):
    return await chapter_command(body,user_id,db)


async def chapter_command(body,user_id,db,*,chapter=ch):
    ch=chapter
    alternate=ch.KEY!="grave173"
    from app.domains.world import grave173,memory175,starosta177,shrine178,leshy179,rune193
    others=tuple(d for d in (grave173,memory175,starosta177,shrine178,leshy179,rune193) if d.KEY!=ch.KEY)
    if ch.KEY=="leshy179":
        # Settle an expired reservation before taking native hut/character locks.
        # The cooperative adapter uses those same locks to resolve both heroes.
        from app.domains.combat import coop_battle157
        char_id=await db.scalar(select(Character.id).where(Character.user_id==user_id))
        if char_id is not None:
            await coop_battle157.expire(db,char_id)
    # Keep one consistent lock order for this chapter and all competing economy,
    # community and night actions. Char/item writes and reward commit are atomic.
    hut_id=await db.scalar(select(Character.hut_id).where(Character.user_id==user_id))
    house=await db.get(Hut,hut_id,with_for_update=True) if hut_id is not None else None
    char=await load_character(db,user_id,lock=True)
    require(house is not None and house.id==char.hut_id,"Состав избы изменился.")
    raw=deepcopy(char.narrative or {})
    assert_admission(char,raw,chapter=ch)
    s=ch.state(raw)
    items=await owned(db,char.id,lock=True)
    if body.revision<s["revision"]:
        return project(char,s,items,url=db.get_bind().url,chapter=ch)
    require(body.revision==s["revision"],"Сверь состояние расследования.")
    if ch.KEY=="leshy179":
        require((raw.get("_coopBattle157") or {}).get("foe")!=ch.FOE,
                "Сначала дождись завершения совместной схватки.")
    require(not raw.get("edge") and not any(d.away(raw) for d in (hunt087,mire063,ridge067,*others)),
            "Сначала заверши действующий поход.")
    from app.domains.world import coop156
    from app.domains.combat import coop_battle157
    row=await coop156.actor_live(db,char.id) if coop156.stories() else None
    require(not (row and row["status"]=="active" and row["expires_at"]>coop156.clock())
            and not await coop_battle157.active(db,char.id),"Сначала заверши совместное приключение.")
    was_complete=ch.complete(s)
    require(not was_complete,"История уже завершена.")
    action=body.action
    allowed=ch.choices(char,s,items,draining=not ch.enabled())
    selection=next((x for x in allowed if x["id"]==action and x.get("enabled",True)),None)
    require(selection is not None,"Этот выбор недоступен.")
    if action not in {"home","retreat"}:
        life153.ensure_alive(raw)
    scene=ch.active_scene(s)
    from app.domains.world import decision_memory196 as memory196
    memory_before=deepcopy(char.narrative or {})
    old_away=s["away"]
    old_step=s["step"]
    prior_checkpoint=s.get("checkpoint")
    s.pop(receipts.KEY,None);s.pop("outcome",None);s.pop("magicReceipt201",None)
    if ch.KEY in {"shrine178","leshy179"}:
        s.pop(traits169.NOTICE,None)
    if action not in legacy155.ACTIONS:
        s.pop(legacy155.KEY,None)
    before=receipts.capture(char,s,items)
    context=receipts.chapter_choice(scene["title"] if scene else getattr(ch,"TITLE","Железо погоста"),allowed,action)
    spark_before=(life153.public(raw) or {}).get("sparks")
    notes=[]
    if action in legacy155.ACTIONS:
        require(s["away"] and s["step"]!="battle" and s.get(legacy155.KEY),"Нет доступной находки.")
        await legacy155.act(db,char,s,action=action,now=life153.now(),items=items)
        notes.append((s.get(legacy155.KEY) or {}).get("detail",""))
    elif s["step"]=="battle":
        notes.append(await battle_step(db,char,raw,s,items,action,chapter=ch))
    elif action=="resume" and s["step"]=="paused":
        rested_hp,rested_stamina=char.hp,char.stamina
        depart(char,raw,s,items,hearth_flags=house.world_flags or {})
        s["step"]=s.pop("checkpoint")
        notes.append("Ты снова на отмеченном месте. Записи остались при тебе.")
        if ch.KEY=="rune193" and (char.hp>rested_hp or char.stamina>rested_stamina):
            notes.append("Отдых у очага помог восстановиться перед возвращением.")
    elif action=="home":
        require(s["away"],"Ты уже у очага.")
        await pause_at_home(db,char,raw,s,checkpoint=s["step"])
        notes.append("Ты снова у очага. Находки и принятые решения сохранены." if alternate else "Путь с Погоста позади. Находки и принятые решения сохранены.")
    else:
        require(scene is not None,"Неизвестный этап расследования.")
        choice=next((x for x in scene["choices"] if x["id"]==action),None)
        require(choice is not None,"Этот выбор недоступен.")
        in_scene=(await ch.here(db,char,raw,scene,s)) if alternate else (
            (scene["location"]=="home" and here(char,raw) and not s["away"]) or
            (scene["location"]=="field" and s["away"] and char.status==CharacterStatus.EXPEDITION))
        require(in_scene,"Сначала доберись до места расследования.")
        if choice.get("action") in {"depart","fight"}:
            life153.ensure_alive(raw)
        log_choice(s,scene,choice)
        notes.append(choice["result_text"])
        notes.extend(await authored_effects(db,char,raw,s,items,choice,chapter=ch))
        kind=choice.get("action")
        learned_flags=choice.get("set_flags",())
        learned_clues=choice.get("clues",())
        for clue in learned_clues:
            require(clue in ch.catalogue()["clues"],"Неизвестная улика.")
        if alternate and kind=="fight":
            # Evidence beyond the guardian is earned only after confirmed victory.
            s["battleEarned"]={"flags":list(learned_flags),"clues":list(learned_clues)}
        else:
            for flag in learned_flags:
                remember(s,"flags",flag)
            for clue in learned_clues:
                remember(s,"clues",clue)
        if kind=="fight":
            start_battle(char,s,items,choice["next_scene"],chapter=ch)
        else:
            completed_stage(s,scene,choice["result_text"])
            if alternate and kind=="avoid":
                s["encounterResolved"]=True
            if kind=="depart":
                rested_hp,rested_stamina=char.hp,char.stamina
                depart(char,raw,s,items,hearth_flags=house.world_flags or {})
                if ch.KEY=="rune193" and (char.hp>rested_hp or char.stamina>rested_stamina):
                    notes.append("Разбор записей у очага дал время отдохнуть перед дорогой.")
            if kind=="home":
                require(s["away"],"Ты уже у очага.")
                await pause_at_home(db,char,raw,s,checkpoint=scene["id"])
                s.pop("checkpoint",None)
            if kind=="report":
                ending=ch.endings().get(choice.get("ending_id"))
                require(ch.report_ready(s,ending) if alternate else (ending and s.get("guardianVictory") and "smeltery" in s["clues"] and not s.get("rewarded")),
                        "Сначала заверши расследование.")
                notes.append(ending["description"])
                reward=(await ch.grant_report_reward(db,char,s) if ch.KEY=="leshy179" else
                        await adventure164._reward(db,char,raw,s,items,s,ch.catalogue(),ending.get("reward")))
                if reward:notes.append(reward)
                s["rewardText"]=reward
                raw["trust_delta"]=raw.get("trust_delta",0)+ending.get("trust",0)
                if alternate:
                    ch.finish_fields(s,ending)
                else:
                    s.update(step="complete",ending=ending["id"],rewarded=True,smelteryRight=True,away=False)
                await deliver(db,char,s)
                char.biography_log=[*(char.biography_log or []),{"ts":ch.KEY+":complete","text":ending["chronicle_text"]}]
                await chronicle158.record(db,"discovery",[char],f"{ch.KEY}:complete:{char.id}")
            else:
                notes.extend(await transition(db,char,raw,s,items,choice["next_scene"],chapter=ch))
        if char.hp<=0:
            result=await life153.defeat(db,char,raw,s,key=f"{ch.KEY}:{s['revision']+1}",encounter="story",
                place=getattr(ch,"PLACE","Заброшенный погост"),cause=scene["title"],event_id=ch.KEY+":"+scene["id"],
                items=items,bag=s["bag"],location155="road:"+ch.REGION)
            await pause_at_home(db,char,raw,s,checkpoint=s["step"],defeated=True,result=result)
            notes.append("Исследование прервано ранением. Следы и записанное решение сохранились.")
    if action not in legacy155.ACTIONS and s["away"] and s["step"]!="battle" and (old_step!=s["step"] or action=="resume"):
        await legacy155.offer(db,char,raw,s,loc="road:"+ch.REGION,event=ch.KEY+":"+s["step"],now=life153.now())
    if ch.KEY in {"shrine178","leshy179"} and (notice:=s.get(traits169.NOTICE)):
        notes.append(notice)
    s["lastNote"]=" ".join(x for x in notes if x)
    s["revision"]+=1
    raw[ch.KEY]=s
    # One native revision too, so no stale shelter command can mutate state after
    # crossing between APIs. Existing raw road/side story records are untouched.
    raw["revision"]=raw.get("revision",0)+1
    char.narrative=raw
    # The report can create a brand-new old-raid resource stack. Chronicle
    # writes may autoflush it before rows_after sees db.new; fetch the actual
    # locked inventory for this one terminal command so the receipt is exact.
    from app.domains.world import xp203
    if not was_complete and ch.complete(s):
        await xp203.award(db,char,"chapter",ch.KEY)
    after_items=(await owned(db,char.id,lock=True) if ch.KEY=="leshy179" and old_step=="report" and s.get("rewarded")
                 else receipts.rows_after(db,char,items))
    after=receipts.capture(char,s,after_items)
    receipt=receipts.create(s["revision"],context,before,after,s["lastNote"],scope=ch.KEY)
    if receipt:
        spark_after=(life153.public(raw) or {}).get("sparks")
        if spark_before is not None and spark_after is not None and spark_before!=spark_after:
            receipt["changes"].append(dict(kind="spark",name="Искры жизни",before=spark_before,after=spark_after,delta=spark_after-spark_before))
        s[receipts.KEY]=receipt
        char.narrative={**raw,ch.KEY:s}
    if memory196.enabled() and receipt and (old_step!="battle" or s.get("outcome")) and action not in {"resume","home"}:
        # Keep the actual choice, not future branches or future chapter rights.
        memory_result={**receipt,"changes":[r for r in receipt["changes"] if r["kind"]!="spark"]+
            memory196.sparks_delta(memory_before,raw)}
        await memory196.receipt(db,char,scope=ch.KEY,location_id=getattr(ch,"REGION","graveyard"),
            location_label=getattr(ch,"PLACE","Заброшенный погост"),
            story_id=ch.KEY,story_label=getattr(ch,"TITLE","Железо погоста"),
            stage_id=prior_checkpoint or old_step if old_step=="battle" else old_step,decision_id=action,result=memory_result,source=s["revision"],
            extra_effects=memory196.life_effects(s.get(life153.RECEIPT) if (s.get(life153.RECEIPT) or {}).get("id")==f"{ch.KEY}:{s['revision']}" else None))
    await db.commit()
    if old_away!=s["away"]:
        await publish_resident(db,char)
    elif s["away"]:
        await map_presence154.try_publish(db,char.hut_id)
    return project(char,s,await owned(db,char.id),url=db.get_bind().url,applied=True,chapter=ch)
