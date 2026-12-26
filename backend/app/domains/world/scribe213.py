"""Private 213 adapter for the existing native Ridge turn/gear/magic/Five Sparks engine.

The authenticated tale owns actor/item locks, revision/replay and transaction.
Felix's response is a single guarded native turn, never a second attack or an
automatic victory. Returning an item releases its exact custody UUID before
any native query can autoflush it.
"""
from copy import deepcopy

from app.api.mire_063 import gear_rows
from app.api.ridge_067 import supply_pack, available_supply, tracked_weapon
from app.domains.combat import ridge_067 as fight, gear_062 as gear, fate201_magic as magic
from app.domains.combat.appearance_120 import combat_appearance
from app.domains.combat.visual186 import combat_kit186
from app.domains.world import fate201, fate200, life153, xp203, survival, attributes203, custody201, felix212

KEY = "scribe213"
STAGE = "M213_BATTLE"
NEEDS = {"clue_deed","clue_order","clue_name","clue_redcord","clue_dates"}
ATTRIBUTES = ("strength","dexterity","endurance","will")


def relation(char,run):
    history=felix212.read(char.narrative)
    flags=set(run.get("flags",()))
    return history,flags


def _facts(char,run):
    history,flags=relation(char,run)
    return {
        # Actual accepted evidence and outstanding witnessed duty, not client hints.
        "proof":len(NEEDS.intersection(flags))>=3 and ("clue_name" in flags or {"clue_deed","clue_order"}<=flags),
        "debt":bool(history["debts"]),
        "betrayed":bool(history["betrayals"]),
    }


def _attrs(char):
    return {stat:attributes203.excess(char,stat) for stat in ATTRIBUTES}


def begin(char,run,items,*,revision):
    if run.get(KEY):
        raise ValueError("Схватка уже началась")
    if run.get("story")!=fate201.FELIX_MAP or not life153.enabled():
        raise ValueError("Столкновение временно недоступно")
    life153.ensure_alive(char.narrative)
    if char.hp<=1 or char.stamina<=0:
        raise ValueError("Не хватает сил для схватки")
    available=fate200.available_items(char,run,items)
    rows=gear_rows(available)
    weapon=tracked_weapon(available,rows.get("weapon"))
    kit=gear.build_loadout(available,gear160=True,preparation166=True,trait169=True)
    kind=kit.get("damageType")
    battle=fight.start(fight.SCRIBE,hp=char.hp,stamina=char.stamina,seed=(char.id.int+revision)%12,
        style="quick" if kind=="pierce" else "heavy" if kind in {"slash","cleave"} else "balanced",
        supplies=supply_pack(available),weapon_condition=max(0,weapon.durability) if weapon else 0,
        gear_loadout=kit)
    battle.update(maxHp=char.max_hp,maxStamina=char.max_stamina,gearRows=rows,startRevision=revision,
                  scribeFacts=_facts(char,run),scribeAttributes=_attrs(char))
    if weapon:battle["weaponItemId"]=str(weapon.id)
    magic.pin_battle(battle,fate201.enabled())
    life153.start_marker(battle)
    return battle


def _present_felix(char,run,battle):
    h,flags=relation(char,run)
    return not (h["dead"] or "felix_dead" in flags or battle.get("felixOutcome") in {"flee","betrayal","sacrifice"})


def _can_call(char,run,battle):
    return battle.get("status")=="active" and not battle.get("felixCallUsed") and _present_felix(char,run,battle) and fight._enabled(battle,"guard")


def _left_target(char,run,items):
    """Select one exact map-held LEFT instance; no HELD/LOST/other story."""
    eligible=[]
    for item in items:
        row=run.get("custody",{}).get(str(item.id))
        if (row and row["state"]=="left" and row.get("holder")=="felix_map"
                and fate200.category(item)=="WEAPON"
                and item.hut_id==char.hut_id and fate200.owned(char,item) and not fate200.protected(item)
                and not custody201.protected_item(item) and item.quantity==row.get("quantity")
                and item.template_code==row.get("code")):
            eligible.append(item)
    return min(eligible,key=lambda item:str(item.id),default=None)


def _name(item):
    g=item.genetics or {}
    from app.core.game_data import game_data_manager
    mat=game_data_manager.current.get_material(item.template_code)
    recipe=game_data_manager.current.recipes_riddles.recipes.get(item.template_code)
    return g.get("custom_name") or g.get("name") or (mat.name if mat else recipe.name if recipe else item.template_code)


async def _recover(db,char,run,items,target):
    # Return only this exact blocked row, but include all already available own
    # items when the stock routine checks occupied slots. Release ledger first.
    available=fate200.available_items(char,run,items)
    with db.no_autoflush:
        count=fate200.return_items(char,run,[*available,target],limit=1,recover=True)
        if count!=1 or run["custody"][str(target.id)]["state"]!="returned":
            raise ValueError("Вещь недоступна")
        await custody201.sync_custody(db,char,items,run["custody"])


def _rebind_recovered(battle,available,target):
    """Legitimate return can fill the one previously empty slot.
    Keep all other recorded UUIDs and the lower previous virtual condition.
    """
    if not target.equipped_slot:
        return
    old_rows=battle["gearRows"]
    current=gear_rows(available)
    key="weapon" if fate200.category(target)=="WEAPON" else target.equipped_slot
    if current.get(key)!=str(target.id):
        return
    # The recovered item may be equipped only into a vacant slot; no switching
    # to another pre-existing item or resetting worn gear during combat.
    admitted=set(old_rows.values())|{str(target.id)}
    rows=[i for i in available if not i.equipped_slot or str(i.id) in admitted]
    new_rows=gear_rows(rows)
    newkit=gear.build_loadout(rows,gear160=True,preparation166=True,trait169=True)
    newcond=gear.initial_condition(newkit)
    oldcond=battle["gearCondition"]
    if new_rows.get("weapon") and new_rows.get("weapon")==old_rows.get("weapon"):
        newcond["weapon"]=min(newcond.get("weapon") or 0,oldcond.get("weapon") or 0)
    old_pieces={r["slot"]:r["condition"] for r in gear.armor_pieces(battle["gearKit"],oldcond)}
    current_pieces=gear.armor_pieces(newkit,newcond)
    if current_pieces:
        newcond["armorPieces"]={r["slot"]:min(r["condition"],old_pieces[r["slot"]])
            if r["slot"] in old_pieces and new_rows.get(r["slot"])==old_rows.get(r["slot"]) else r["condition"]
            for r in current_pieces}
        protective=[newcond["armorPieces"][r["slot"]] for r in current_pieces if r["protection"]]
        newcond["armor"]=min((n for n in protective if n>0),default=0 if protective else None)
    if new_rows.get("weapon")!=old_rows.get("weapon"):
        weapon=tracked_weapon(rows,new_rows.get("weapon"))
        battle["weaponCondition"]=max(0,weapon.durability) if weapon else 0
        if weapon:battle["weaponItemId"]=str(weapon.id)
        else:battle.pop("weaponItemId",None)
        kind=newkit.get("damageType")
        battle["style"]="quick" if kind=="pierce" else "heavy" if kind in {"slash","cleave"} else "balanced"
    battle.update(gearRows=new_rows,gearKit=newkit,gearCondition=newcond)


async def _call(db,char,run,items,battle):
    if not _can_call(char,run,battle):
        raise ValueError("Этот ход недоступен")
    h,flags=relation(char,run)
    high=h["trust"]>=5 and h["rescues"]>0
    desperate=(battle["phase"]==3 and battle["hp"]*100<=35*battle["maxHp"]
               and fight._INTENTS[fight._intent(battle)][2]>0)
    # Conditions refer to actual prior encounters/duty. No random reroll, no
    # client can select the outcome or force a sacrifice.
    effects=[]
    target=None
    if high and desperate:
        kind="sacrifice"
        message="Феликс заслонил тебя от падающей плиты. Камень прижал его к книге; он больше не дышит."
        effects=["felix_dead"]
    elif h["betrayals"] and h["trust"]<=0:
        kind="betrayal"
        message="Феликс дёрнул шнур, опутав руку, и отступил к проходу. Он не забыл прежнего предательства."
    elif h["trust"]<=0:
        kind="flee"
        message="Феликс отшатнулся, бросил шнур и исчез в проходе. В проходе больше никого нет."
    else:
        target=_left_target(char,run,items)
        if target:
            await _recover(db,char,run,items,target)
            _rebind_recovered(battle,fate200.available_items(char,run,items),target)
            kind="recovery"
            message="Феликс выдернул из-под плиты твою вещь и бросил её к ногам: "+_name(target)+"."
        else:
            kind="help"
            message="Феликс оттянул скобу в сторону. Тебе удалось укрыться за камнем."
            # An actually collected set of clues explains the observed pause
            # in the third-phase native pattern. Information is earned by the
            # committed call, not leaked on the unselected action button.
            if (battle.get("scribeFacts") or {}).get("proof"):
                message+= " «Смотри, — шепчет Феликс, — когда он сверяет старые имена, перо замирает. Вот зачем нам была нужна опись»."
        effects=["felix_trusted","felix_debt"]
    if effects:
        felix212.apply_flags(char,[f"{flag}:scribe213:{kind}" for flag in effects])
        run["flags"]=sorted(set(run.get("flags",()))|set(effects))
    battle["felixCallUsed"]=True
    battle["felixOutcome"]=kind
    battle["scribeAssist"]=kind
    receipt={"kind":kind,"message":message}
    if target:
        receipt["returnedItem"]=_name(target)
        battle["returnedItemId"]=str(target.id) # private: public view only returns name
    return receipt


def view(char,battle,items,run=None):
    if not battle:return None
    run=run or {}
    available=fate200.available_items(char,run,items)
    out=fight.view(battle)
    out["actions"]=magic.choice_rows(char,available,battle)
    if _can_call(char,run,battle):
        out["actions"].append({"id":"felix_call","label":"Позвать Феликса","enabled":True,"cost":fight._cost(battle,"guard")})
    from app.domains.world import scribe_relic213
    if row:=scribe_relic213.choice_row(char,run,items,battle):
        out["actions"].append(row)
    out["enemy"]["intent"].pop("tip",None)
    intent=out["enemy"]["intent"]
    # Physical present-time narration from this boss's authored tells, not the
    # dynamic tip (which can reveal optimal responses or future impact).
    if intent.get("id","").startswith("scribe_"):
        intent["tell"]=fight._INTENTS[intent["id"]][1]
    else:
        # Generic native motions previously only had a label; these are
        # present-state observations, never dynamic advice or counter IDs.
        generic_tells={
            "thrust":"Писарь вытягивает перо прямо перед собой.",
            "swing":"Писарь ведёт перо вдоль плеча, корпус разворачивается боком.",
            "feint":"Писарь резко наклоняет перо, затем переносит вес на другую ногу.",
            "rest":"Рука с пером опустилась; Писарь сверяет книгу.",
        }
        if intent["id"] in generic_tells:
            intent["tell"]=generic_tells[intent["id"]]
    out["appearance"]=combat_kit186(char,available,battle.get("weaponItemId"),battle.get("weaponCondition"))
    out["hero"]=combat_appearance(char)
    out["visual"]=battle.get("scribeVisual")
    out["deathReceipt"]=battle.get("deathReceipt")
    out["felix"]={"present":_present_felix(char,run,battle),
                  **({"outcome":battle["felixOutcome"]} if battle.get("felixOutcome") else {}),
                  **({"lastEvent":battle["felixReceipt"]["message"]} if battle.get("felixReceipt") else {})}
    if battle.get("scribeQuillReceipt213"):
        out["scribeQuillReceipt213"]=battle["scribeQuillReceipt213"]
    return out


async def advance(db,char,run,items,battle,action,*,revision):
    if battle.get("foe")!=fight.SCRIBE or battle.get("status")!="active":
        raise ValueError("Схватка уже закончилась")
    if battle is not run.get(KEY) and battle!=run.get(KEY):
        raise ValueError("Состояние схватки изменилось")
    if type(revision) is not int or revision<=battle["startRevision"]:
        raise ValueError("Неверная ревизия схватки")
    previous=deepcopy(battle)
    previous.pop("felixReceipt",None)
    previous.pop("scribeQuillReceipt213",None)
    previous["scribeAttributes"]=_attrs(char)
    receipt=None;quill_receipt=None;native_action=action;override=None
    if action=="felix_call":
        receipt=await _call(db,char,run,items,previous)
        native_action="guard"
    available=fate200.available_items(char,run,items)
    slot=previous.get("weaponItemId")
    weapon=tracked_weapon(available,slot) if gear_rows(available).get("weapon")==slot else None
    if slot:
        previous["weaponCondition"]=min(previous.get("weaponCondition",0),max(0,weapon.durability) if weapon else 0)
    gear.reconcile(previous["gearKit"],previous["gearCondition"],previous["gearRows"],gear_rows(available),available)
    supply=None
    if native_action in fight._HEALS:
        supply=available_supply(available,native_action)
        if supply is None:raise ValueError("Припас закончился")
    raw=deepcopy(char.narrative or {})
    if action=="scribe_quill":
        from app.domains.world import scribe_relic213
        previous,quill_receipt=await scribe_relic213.prepare(db,char,raw,run,items,previous)
        native_action="guard";override="rest"
        available=fate200.available_items(char,run,items)
    visual={}
    b=await magic.advance_locked(db,char,raw,available,previous,native_action,bell_visual=visual,
                                 allow_passive=action not in {"felix_call","scribe_quill"},
                                 intent_override=override)
    incantation=b.get("incantationReceipt201")
    b["scribeVisual"]={**visual,"action":incantation["nativeAction"] if incantation else native_action,
                      **({"magicCode":incantation["code"]} if incantation else {})}
    if receipt:
        b["felixReceipt"]=receipt
        b["lastEvent"]=receipt["message"]+" "+(b.get("lastEvent") or "")
    if quill_receipt:
        b["scribeQuillReceipt213"]=quill_receipt
        b["lastEvent"]=quill_receipt["message"]+" "+(b.get("lastEvent") or "")
    if supply:
        supply.quantity-=1
        if supply.quantity==0:await db.delete(supply)
    if weapon:
        weapon.durability=min(weapon.durability,b["weaponCondition"])
    gear.persist_ridge_armor(b,b["gearRows"],gear_rows(available),available)
    char.hp=min(char.max_hp,max(1,b["hp"]))
    char.stamina=min(char.max_stamina,b["stamina"])
    char.narrative=raw
    run.update(fate201.condition_state(char))
    if b["status"]=="victory":
        b["xp"]=await xp203.award(db,char,"boss",fight.SCRIBE)
    elif b["status"]=="defeat" and b["hp"]<=0:
        from app.domains.world import fate199
        key=f"scribe213:{run['id']}:{battle['startRevision']}"
        receipt=await life153.defeat(db,char,raw,previous,key=key,encounter="boss",
            place="Чернолесье",cause="Старый Писарь",enemy=fight.SCRIBE,
            event_id=f"{fate201.FELIX_MAP}:{STAGE}",items=fate200.worn_items(char,run,available),
            bag=run.get("bag",{}),location155="road:REG_045_BLACKWOODS",
            roll_override=fate199.stable_number(fate201.secret(),"death213",char.id,key)%100,
            loot_roll_override=fate199.stable_number(fate201.secret(),"loot213",char.id,key)%100)
        if not receipt:raise ValueError("Механизм пяти искр недоступен")
        b["deathReceipt"]=receipt
        run["wounds"]=max(2,run.get("wounds",0))
        if receipt["lost_spark"]:
            fate200.bump(run,"deaths");fate200.bump(run,"sparks_spent")
        raw["recover_until"]=life153.now()+survival.rules["recovery_seconds"]
        raw["rest"]=life153.now()
        char.narrative=raw
    return b
