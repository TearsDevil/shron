"""Adapter for the same personal chapter VIII and cooperative 157 session.

The existing shared row remains authoritative. No new boss identity, item,
reward path, session table or client-supplied progress. A personal winner
continues to their own report; the old autonomous night raid stays separate.
"""
from copy import deepcopy

from fastapi import HTTPException

from app.domains.combat import gear_062 as gear, leshy179 as fight, supplies_062 as supplies
from app.domains.combat.appearance_120 import combat_appearance
from app.domains.narrative import bestiary084
from app.domains.world import chronicle158, leshy179 as chapter, life153
from app.models.game import Character, CharacterStatus

KEY = "_coopBattle157"


def encounter(char, db):
    if (not chapter.enabled() or char is None or char.onboarding_step < 5
            or char.status != CharacterStatus.EXPEDITION or char.hp <= 1 or char.stamina <= 0):
        return None
    raw = char.narrative or {}
    s = chapter.saved(raw)
    if (not chapter.eligible(raw) or chapter.competing_away(raw)
            or not s.get("away") or s.get("step") != "challenge" or s.get("battle")
            or s.get("gear160") is not True
            or s.get("guardianVictory") or s.get("encounterResolved") or s.get("rewarded")
            or raw.get(KEY)):
        return None
    try:
        life153.ensure_alive(raw)
    except HTTPException:
        return None
    return fight.ID


async def reserve(db, char_id, session_id):
    from app.api.mire_063 import gear_rows, owned, require

    char = await db.get(Character, char_id, with_for_update=True)
    require(encounter(char,db)==fight.ID,"Сначала лично подготовься к встрече с Лешим")
    raw = deepcopy(char.narrative or {})
    s = chapter.saved(raw)
    items = await owned(db,char_id,lock=True)
    kit = gear.build_loadout(items,gear160=s.get("gear160") is True,
            preparation166=s.get("preparation166") is True,trait169=s.get("trait169") is True)
    condition = gear.initial_condition(kit)
    shown = gear.show(kit,condition,boss166=True)
    slots = gear_rows(items)
    medicine = next((item for code in ("tonic","field_wrap") for item in items
                     if supplies.candidate(item) and item.template_code==code and not item.equipped_slot),None)
    native = {"foe":fight.ID}
    life153.start_marker(native)
    bestiary084.observe(char,fight.ID,native)
    armor_slots={piece["slot"] for piece in shown["armor"] if piece["protection"]}
    # Reserved item IDs are authoritative; no item ID or gear stats are
    # accepted through the cooperative action API.
    raw[KEY] = {"id":str(session_id),"revision":s["revision"],"foe":fight.ID,
                "weapon":slots.get("weapon"),"armor":[item_id for slot,item_id in slots.items() if slot in armor_slots],
                "aid":str(medicine.id) if medicine else None,"native":native}
    char.narrative = raw
    max_stamina = min(char.max_stamina,kit["stamina"])
    return {"id":str(char_id),"name":char.name,"hp":char.hp,"maxHp":char.max_hp,
            "stamina":min(char.stamina,max_stamina),"maxStamina":max_stamina,
            "attack":shown["attack"],"armor":shown["defense"],"damageType":shown["damageType"],
            "attackCost":kit["costs"]["attack"],**({"gearKit":kit} if gear.is_versioned(kit) else {}),
            "aidCharges":int(bool(medicine)),"aidPower":supplies.CATALOG[medicine.template_code][2] if medicine else 0,
            "leshyClues":chapter.tactical_clues(s),
            "art":{**combat_appearance(char),"weapon":shown["weapon"],"armor":shown["armor"],"shield":shown["shield"]}}


async def settle(db,char_id,session_id,state,position,status):
    from app.api.mire_063 import owned,require
    from app.api.grave_173 import pause_at_home

    char=await db.get(Character,char_id,with_for_update=True)
    raw=deepcopy(char.narrative or {})
    reservation=raw.get(KEY) or {}
    if reservation.get("id")!=str(session_id) or reservation.get("foe")!=fight.ID:
        return
    s=chapter.saved(raw)
    # A stale cleanup is never allowed to overwrite a newer personal story.
    del raw[KEY]
    if (s.get("revision")!=reservation["revision"] or s.get("step")!="challenge"
            or not s.get("away") or s.get("guardianVictory") or not chapter.eligible(raw)):
        char.narrative=raw
        return
    p=state["heroes"][position]
    if status in {"expired","cancelled"} and state.get("round",0)<=1:
        # No accepted pair of commands, no real wear, aid or loss.
        char.narrative=raw
        return
    items=await owned(db,char_id,lock=True)
    by_id={str(item.id):item for item in items}
    aid_used=int(p.get("aidUsed",0))
    if aid_used:
        item=by_id.get(reservation["aid"])
        require(aid_used==1 and item is not None and supplies.candidate(item),"Припас изменился")
        item.quantity-=1
        if not item.quantity:
            await db.delete(item)
    # Real condition cost settled once under the reserved row and item locks,
    # same integer percent convention as native duo157.
    for ids,key in (([reservation["weapon"]],"weaponWear"),(reservation["armor"],"armorWear")):
        for ident in ids:
            row=by_id.get(ident)
            if row is not None:
                wear=int(p.get(key,0))
                row.durability=min(row.durability,(row.max_durability *
                    max(0,gear.condition(row)-wear)+99)//100)
    char.hp=max(1,min(char.max_hp,int(p["hp"])))
    char.stamina=max(0,min(char.max_stamina,int(p["stamina"])))
    # An already resolved final defeat is a real loss even if the remaining
    # partner later disconnects. Pending down/rescue or flag-off drain is not death.
    if p.get("retreated"):
        personal="retreated"
    elif status!="cancelled" and (p.get("defeated") or (status!="expired" and (p.get("down") or status=="defeat"))):
        personal="defeat"
    elif status=="victory" and p["hp"]>0:
        personal="victory"
    elif status in {"expired","cancelled"}:
        personal="expired"
    else:
        personal="retreated"
    s.pop(life153.RECEIPT,None)
    if personal=="victory":
        from app.domains.world import xp203
        await xp203.award(db,char,"boss",fight.ID)
        bestiary084.observe(char,fight.ID,reservation["native"],won=True)
        prose=chapter.coop_victory(s)
        require(bool(prose),"Личный ход испытания изменился")
        await chronicle158.record(db,"boss",[char],f"boss:{char.id}:{fight.ID}",landmark=f"boss:{fight.ID}")
    elif personal in {"retreated","defeat"}:
        s["outcome"]={"kind":"retreat" if personal=="retreated" else "defeat","enemyId":fight.ID}
        result=None
        if personal=="defeat" and p["hp"]<=0:
            result=await life153.defeat(db,char,raw,reservation["native"],key=f"leshy179:duo:{session_id}:{char_id}",
                encounter="boss",place=chapter.PLACE,cause=fight.NAME,enemy=fight.ID,
                event_id="leshy179:challenge",items=items,bag=s["bag"],location155="road:"+chapter.REGION)
        await pause_at_home(db,char,raw,s,checkpoint="challenge",defeated=personal=="defeat",result=result)
        prose=("Ты снова у очага. Испытание можно повторить с места встречи."
               if personal=="retreated" else "Бой окончен поражением. Улики и место встречи сохранены.")
        s["lastNote"]=prose
    else:
        prose="Связь прервалась. Схватка не засчитана; уже совершённые затраты сохранены."
        s["lastNote"]=prose
        s.pop("outcome",None)
        # A disconnected pair can start a new session or continue solo safely.
    s["revision"]+=1
    raw[chapter.KEY]=s
    raw["revision"]=int(raw.get("revision",0))+1
    char.biography_log=[*(char.biography_log or ()),{"ts":f"leshy179:{s['revision']}","text":prose}]
    char.narrative=raw
