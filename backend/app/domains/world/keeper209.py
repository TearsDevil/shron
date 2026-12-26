"""Private 209-C adapter: use the native Ridge turn/gear/magic/Five Sparks engine.

The tale owns run revisions, replay and transaction boundaries. This adapter does
not commit and never accepts a client-supplied battle or result.
"""
from copy import deepcopy
from app.domains.combat import ridge_067 as fight, gear_062 as gear, fate201_magic as magic
from app.domains.combat.visual186 import combat_kit186
from app.domains.combat.appearance_120 import combat_appearance
from app.domains.world import fate201, fate200, life153, xp203, survival, attributes203
from app.api.mire_063 import gear_rows
from app.api.ridge_067 import supply_pack, available_supply, tracked_weapon

KEY="keeper209"

def begin(char, run, items, *, revision):
    if run.get(KEY):
        raise ValueError("Схватка уже началась")
    if not life153.enabled():
        raise ValueError("Переправа временно недоступна")
    life153.ensure_alive(char.narrative)
    if char.hp <= 1 or char.stamina <= 0:
        raise ValueError("Не хватает сил для схватки")
    available=fate200.available_items(char,run,items)
    rows=gear_rows(available)
    weapon=tracked_weapon(available,rows.get("weapon"))
    kit=gear.build_loadout(available,gear160=True,preparation166=True,trait169=True)
    kind=kit.get("damageType")
    battle=fight.start(fight.KEEPER,hp=char.hp,stamina=char.stamina,seed=(char.id.int+revision)%12,
        style="quick" if kind=="pierce" else "heavy" if kind in {"slash","cleave"} else "balanced",
        supplies=supply_pack(available),weapon_condition=max(0,weapon.durability) if weapon else 0,
        gear_loadout=kit)
    battle["maxHp"]=char.max_hp
    battle["maxStamina"]=char.max_stamina
    battle["gearRows"]=rows
    if weapon:battle["weaponItemId"]=str(weapon.id)
    battle["startRevision"]=revision
    battle["keeperAttributes"]={stat:attributes203.excess(char,stat) for stat in ("strength","dexterity","endurance","will")}
    magic.pin_battle(battle,fate201.enabled())
    life153.start_marker(battle)
    return battle

def view(char,battle,items,run=None):
    if not battle:return None
    available=fate200.available_items(char,run or {},items)
    out=fight.view(battle)
    out["actions"]=magic.choice_rows(char,available,battle)
    out["enemy"]["intent"].pop("tip",None) # physical tell only, no answer label
    intent=out["enemy"]["intent"]
    # Physical present-time narration from this boss's authored tells, not the
    # dynamic tip (which can reveal optimal responses or future impact).
    if intent.get("id","").startswith("keeper_"):
        intent["tell"]=fight._INTENTS[intent["id"]][1]
    else:
        # Generic native motions previously only had a label; these are
        # present-state observations, never dynamic advice or counter IDs.
        generic_tells={
            "thrust":"Держатель вытягивает жердь прямо перед собой.",
            "swing":"Держатель ведёт жердь вдоль плеча, корпус разворачивается боком.",
            "feint":"Держатель коротко поднимает жердь, затем меняет положение рук.",
            "rest":"Держатель опирается на жердь и переводит дух.",
        }
        if intent["id"] in generic_tells:
            intent["tell"]=generic_tells[intent["id"]]
    out["appearance"]=combat_kit186(char,available,battle.get("weaponItemId"),battle.get("weaponCondition"))
    out["hero"]=combat_appearance(char)
    out["visual"]=battle.get("keeperVisual")
    out["deathReceipt"]=battle.get("deathReceipt")
    return out

async def advance(db,char,run,items,battle,action,*,revision):
    if battle.get("foe")!=fight.KEEPER or battle.get("status")!="active":
        raise ValueError("Схватка уже закончилась")
    if battle is not run.get(KEY) and battle!=run.get(KEY):
        raise ValueError("Состояние схватки изменилось")
    if type(revision) is not int or revision <= battle["startRevision"]:
        raise ValueError("Неверная ревизия схватки")
    available=fate200.available_items(char,run,items)
    previous=deepcopy(battle)
    previous["keeperAttributes"]={stat:attributes203.excess(char,stat) for stat in ("strength","dexterity","endurance","will")}
    slot=previous.get("weaponItemId")
    weapon=tracked_weapon(available,slot) if gear_rows(available).get("weapon")==slot else None
    if slot:
        previous["weaponCondition"]=min(previous.get("weaponCondition",0),max(0,weapon.durability) if weapon else 0)
    gear.reconcile(previous["gearKit"],previous["gearCondition"],previous["gearRows"],gear_rows(available),available)
    supply=None
    if action in fight._HEALS:
        supply=available_supply(available,action)
        if supply is None:raise ValueError("Припас закончился")
    raw=deepcopy(char.narrative or {})
    visual={}
    b=await magic.advance_locked(db,char,raw,available,previous,action,bell_visual=visual)
    receipt=b.get("incantationReceipt201")
    b["keeperVisual"]={**visual,"action":receipt["nativeAction"] if receipt else action,**({"magicCode":receipt["code"]} if receipt else {})}
    if supply:
        supply.quantity-=1
        if supply.quantity==0:await db.delete(supply)
    if weapon:
        weapon.durability=min(weapon.durability,b["weaponCondition"])
    gear.persist_ridge_armor(b,b["gearRows"],gear_rows(available),available)
    char.hp=min(char.max_hp,max(1,b["hp"]))
    char.stamina=min(char.max_stamina,b["stamina"])
    # native magic wrote curse step/state to raw; do not revert it with tale save
    char.narrative=raw
    run.update(fate201.condition_state(char))
    if b["status"]=="victory":
        b["xp"]=await xp203.award(db,char,"boss",fight.KEEPER)
    elif b["status"]=="defeat" and b["hp"]<=0:
        from app.domains.world import fate199
        key=f"keeper209:{run['id']}:{battle['startRevision']}"
        receipt=await life153.defeat(db,char,raw,previous,key=key,encounter="boss",
            place="Гнилая Топь",cause="Держатель Весла",enemy=fight.KEEPER,
            event_id="ADV_209_FERRY:S36",items=fate200.worn_items(char,run,available),
            bag=run.get("bag",{}),location155="road:REG_045_ROTTEN_MIRE",
            roll_override=fate199.stable_number(fate201.secret(),"death209",char.id,key)%100,
            loot_roll_override=fate199.stable_number(fate201.secret(),"loot209",char.id,key)%100)
        if not receipt:raise ValueError("Механизм пяти искр недоступен")
        b["deathReceipt"]=receipt
        run["wounds"]=max(2,run.get("wounds",0))
        if receipt["lost_spark"]:
            fate200.bump(run,"deaths");fate200.bump(run,"sparks_spent")
        raw["recover_until"]=life153.now()+survival.rules["recovery_seconds"]
        raw["rest"]=life153.now()
        char.narrative=raw
    return b
