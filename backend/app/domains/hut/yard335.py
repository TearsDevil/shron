"""A separable yard/workbench extension using existing hut state and inventory."""
from copy import deepcopy
from sqlalchemy import select
from fastapi import HTTPException
from app.core.config import settings
from app.models.game import Item,ItemCategory,HutRoom
from app.domains.hut.stores import depositable
from app.domains.world import floor172,life153

KEY="yard335"
RAID="yardRaid335"
STOVE_COST={"scrap_metal":4,"rusty_nails":3,"dry_branch":2}
def housing_enabled():return enabled() and settings.enable_housing347
PLANS={
 "bunks":("Нары", "porch",{"dry_branch":3,"bast":2},"Место для двух гостей."),
 "drying":("Сушильная жердь","porch",{"dry_branch":2,"bast":2},"Можно оставить мокрые бумаги просохнуть."),
 "canopy":("Навес","yard",{"dry_branch":3,"rags":2},"Ночлег во дворе в тёплую погоду."),
 "gate":("Калитка","gate",{"dry_branch":2,"rusty_nails":2},"Дополнительный выход со двора."),
 "clapper":("Колотушка","signal",{"scrap_metal":1,"bast":1},"Сигнал тем, кто согласился помочь.")
}
def enabled():return settings.enable_yard335 and settings.app_env in ("development","test","staging")
def fail(text):raise HTTPException(409,text)
def world(flags):return deepcopy(flags.get(KEY) or {"slots":{},"guests":None})
def facts(char):
    story=((char.narrative or {}).get("roadStories164") or {}).get("ADV_329_AGLAYA",{})
    return set(story.get("lastFlags227",()))
async def at_bench(db,char):
    from app.domains.world.navigation_030 import DEFAULT_CELLAR_1_NAVMESH
    room=await db.scalar(select(HutRoom).where(HutRoom.hut_id==char.hut_id,HutRoom.room_code=="cellar_1"))
    return bool(room and room.is_unlocked and int((room.stations or {}).get("workbench",1))>=1 and floor172.idle(char)
                and floor172.current_room(char)=="cellar_1" and char.room_location=="cellar_1" and floor172.at(char,"wp_workbench",DEFAULT_CELLAR_1_NAVMESH))
async def materials(db,char,lock=False):
    q=select(Item).where(Item.owner_char_id==char.id,Item.hut_id==char.hut_id,Item.category==ItemCategory.RESOURCE,Item.quantity>0).order_by(Item.id)
    if lock:q=q.with_for_update()
    return [i for i in (await db.scalars(q)).all() if depositable(i)]
def counts(items):
    from collections import Counter
    c=Counter()
    for i in items:c[i.template_code]+=i.quantity
    return c
def refund(cost):return {k:n//2 for k,n in cost.items() if n>=2}
async def debit(db,items,cost):
    if not all(counts(items)[code]>=n for code,n in cost.items()):fail("Не хватает личных материалов.")
    for code,n in cost.items():
        for i in items:
            if i.template_code!=code or i.quantity<=0:continue
            take=min(i.quantity,n);i.quantity-=take;n-=take
            if i.quantity==0:await db.delete(i)
            if n==0:break

def raid_choices(raw,w,char):
    r=raw.get(RAID) or {}
    phase=r.get("phase")
    if not phase:
        return ["raid_start"] if "FLAG_WITNESS" in facts(char) and enabled() else []
    if phase=="N1":
        return ["raid_move","raid_hide","raid_call"] if w["slots"].get("signal") else ["raid_move","raid_hide"]
    if phase=="N2":
        return ["raid_question","raid_show"]+(["raid_three"] if "FLAG_WITNESS" in facts(char) else [])
    if phase=="N3":
        return ["raid_evac","raid_extinguish"]+(["raid_gate"] if w["slots"].get("gate") else [])
    if phase=="N4":
        from app.domains.world import raid340
        return ["raid_negotiate","raid_leave"]+(["raid_defend","raid_surrender"] if raid340.enabled() else [])
    return []

LABEL={
 "raid_start":"Начать вечер у двора","raid_move":"Вывести гостей к соседям","raid_hide":"Убрать ведомость",
 "raid_call":"Подать сигнал согласившимся соседям","raid_question":"Впустить старшего для разговора",
 "raid_show":"Показать копию ведомости","raid_three":"Назвать три пропавших мешка",
 "raid_evac":"Вывести людей","raid_extinguish":"Потратить силы и сбить огонь с соломы",
 "raid_gate":"Вывести людей через калитку","raid_negotiate":"Предложить проверить расчёт у весовщика","raid_leave":"Уйти с ведомостью","raid_defend":"Выйти защищать проход","raid_surrender":"Сдаться и пройти разбирательство"}
TEXT={"N1":"Вечером трижды стучат и просят выдать «казённое бельё». За дверью босой человек стоит на собственных сапогах.",
      "N2":"Лестница у стены. Старший говорит, что двум его людям обещали их собственное жалованье.",
      "N3":"У калитки загорелась солома. Решай, что спасать. Изба и прежнее имущество не тронуты.",
      "N4":"Наёмники ждут расчёта. Можно уйти или предложить проверить записи у весовщика."}
async def public(db,house,char):
    w=world(house.world_flags);r=(char.narrative or {}).get(RAID,{})
    if not enabled() and not (w["slots"] or r):return {"enabled":False}
    c=counts(await materials(db,char))
    stove=house.world_flags.get("stove347",{})
    return {"enabled":enabled() or bool(w["slots"] or r or stove),
        "stove347":({"built":bool(stove.get("reinforced")),"available":housing_enabled() and not stove.get("reinforced"),"cost":[{"code":k,"required":n,"owned":c[k]} for k,n in STOVE_COST.items()]} if housing_enabled() or stove else None),"revision":house.world_flags.get("community_rev",0),
        "ready":await at_bench(db,char),"offers":[{"id":k,"name":name,"desc":desc,"slot":slot,"built":(w["slots"].get(slot) or {}).get("code")==k,
        "occupied":(w["slots"].get(slot) or {}).get("code"),"own":(w["slots"].get(slot) or {}).get("builder")==str(char.id),
        "cost":[{"code":i,"required":n,"owned":c[i]} for i,n in cost.items()],"refund":refund(cost)} for k,(name,slot,cost,desc) in PLANS.items()],
        "guests":bool(w.get("guests")),"canInvite":enabled() and bool({"FLAG_HELP","FLAG_WITNESS"}&facts(char)) and not w.get("guests") and bool((w["slots"].get("porch") or {}).get("code")=="bunks" or w["slots"].get("yard")),
        "raid":{"phase":r.get("phase"),"text":TEXT.get(r.get("phase"),r.get("result","")),"choices":[{"id":a,"label":LABEL[a]} for a in raid_choices(char.narrative or {},w,char)]}}

async def apply(db,house,char,flags,code):
    from app.domains.combat.service import grant_item_to_character
    from app.core.game_data import game_data_manager
    from app.domains.world import wisdom266
    if not await at_bench(db,char):fail("Подойди к действующему верстаку.")
    w=world(flags);raw=deepcopy(char.narrative or {})
    if code=="yard_stove347":
        if not housing_enabled() or flags.get("stove347",{}).get("reinforced"):fail("Заслонка уже укреплена или работа недоступна.")
        from app.domains.hut.hearth import public
        if public(flags,__import__("time").time())["state"] not in ("cold","damaged"):fail("Сначала дождись, когда печь остынет.")
        await debit(db,await materials(db,char,True),STOVE_COST)
        flags["stove347"]={"reinforced":True}
        # Preserve fuel/heat/rest history. This is reinforcement, not a free repair.
        note="Укреплена заслонка: двенадцать растопок вместо восьми между ремонтами."
        wisdom266.mark(raw,"housing347")
    elif code.startswith("yard_build_"):
        k=code.removeprefix("yard_build_")
        if not enabled() or k not in PLANS:fail("Работа недоступна")
        name,slot,cost,desc=PLANS[k]
        if slot in w["slots"]:fail("Место уже занято; сначала разбери собственную работу.")
        await debit(db,await materials(db,char,True),cost)
        w["slots"][slot]={"code":k,"builder":str(char.id),"cost":cost}
        note=f"Во дворе устроено: {name}."
    elif code.startswith("yard_remove_"):
        k=code.removeprefix("yard_remove_")
        if k not in PLANS:fail("Незнакомая работа")
        name,slot,cost,desc=PLANS[k];b=w["slots"].get(slot)
        if not b or b.get("code")!=k or b.get("builder")!=str(char.id):fail("Можно разобрать только свою постройку.")
        if w.get("guests") and k in ("bunks","canopy"):fail("Сначала рассели гостей.")
        del w["slots"][slot]
        for material,n in refund(b["cost"]).items():
            d=game_data_manager.current.get_material(material)
            await grant_item_to_character(db,char.id,house.id,material,"RESOURCE",n,d.name)
        note=f"{name}: разобрано, часть материала возвращена."
    elif code=="yard_invite":
        if not enabled() or w.get("guests") or not ({"FLAG_HELP","FLAG_WITNESS"}&facts(char)):fail("Гости сейчас недоступны.")
        loc="porch" if (w["slots"].get("porch") or {}).get("code")=="bunks" else "yard" if w["slots"].get("yard") else None
        if not loc:fail("Нет подходящего места для гостей.")
        w["guests"]={"id":"aglaya_and_mitya","host":str(char.id),"slot":loc}
        note="Аглая с Митей получили ночлег; без принятого решения запас топлива не меняется."
    elif code=="yard_rehome":
        if not w.get("guests") or w["guests"]["host"]!=str(char.id):fail("Нет своих гостей.")
        w["guests"]=None;note="Гости устроены у соседей."
    elif code in raid_choices(raw,w,char):
        r=raw.setdefault(RAID,{"phase":None,"choices":[]})
        phase=r["phase"]
        if code=="raid_start":r["phase"]="N1";note="Ночь начата по твоему решению."
        elif phase=="N1":
            if code=="raid_move" and w.get("guests") and w["guests"]["host"]==str(char.id):w["guests"]=None
            r["phase"]="N2";note="Подготовка сделана."
        elif phase=="N2":
            r["phase"]="N3";note="Разговор сохранён; обещанное жалованье ещё не выдано."
        elif phase=="N3":
            if code=="raid_extinguish":
                if char.stamina<5:fail("Нужно пять сил.")
                char.stamina-=5
            if code in ("raid_evac","raid_gate") and w.get("guests") and w["guests"]["host"]==str(char.id):w["guests"]=None
            r["phase"]="N4";note="Эвакуация или тушение отмечены по принятому действию. Общая изба не разрушена."
        elif code in ("raid_defend","raid_surrender"):
            from app.domains.world import raid340
            r["choices"].append(code)
            note=await raid340.enter(db,char,raw,code=="raid_surrender")
            raw=deepcopy(char.narrative)
            flags[KEY]=w
            wisdom266.mark(raw,"yard335")
            char.narrative=raw
            return note
        else:
            r["phase"]="done";r["result"]="Проверка расчёта обещана, нападение сегодня прекращено." if code=="raid_negotiate" else "Ты ушёл с ведомостью до нападения."
            note=r["result"]
        r["choices"].append(code)
    else:fail("Действие недоступно")
    flags[KEY]=w;char.narrative=raw
    wisdom266.mark(raw,"yard335")
    return note
