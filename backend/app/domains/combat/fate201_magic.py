"""Experimental paid incantation adapter for the native Ridge battle engine.

Not a new combat engine or a public command. Caller owns character/item locks,
validated battle revision and persistence of the native resulting fight. The
canonical condition state is supplied by fate201; only accepted actions tick it.
"""
from copy import deepcopy
import math
import uuid
from app.domains.world import fate200 as f
from app.domains.combat import ridge_067 as ridge

FLAG="fate201Magic"
# Each spell uses a real action, not a second turn or a direct victory.
# No forced strike through native blocked/suspended attacks. Experimental caps.
ACTIONS={"force":"heavy","guard":"guard","quiet":"flank","escape":"flank",
         "ward":"cover","rally":"guard","break":"heavy"}
SUPERNATURAL={"freeze","screech","bell","rampage","leshy_root_grab","leshy_shatter","keeper_claim","keeper_due","scribe_mark","scribe_seal","scribe_due","scribe_erase","city_chain","city_flood"}


def bind_new_weapon(item, secret):
    """Called ONLY inside an authoritative new-item creation transaction.
    Existing items, incl failed/no-magic binding, must never be rerolled.
    Existing Item default UUID is generated explicitly only here for newly born rows.
    """
    if f.category(item)!="WEAPON" or f.family(item)=="none" or item.quantity!=1:return None
    if not item.id:item.id=uuid.uuid4()
    return f.roll_incantation(item,secret,"birth:"+str(item.id))


def maybe_bind_new_weapon(item):
    from app.core.config import settings
    if not getattr(settings,"enable_fate201",False):return None
    from app.domains.world import fate201
    return bind_new_weapon(item,fate201.secret())


def pin_battle(battle, enabled):
    """Pin only on NEW native fight; old or unversioned active fights unchanged."""
    if enabled and battle.get("revision")==0 and battle.get("gearKit"):
        battle[FLAG]=1
    return battle


def effective_wear(weapon, conditions, spec, *, char=None, items=None):
    # Same rounding and rust surcharge as the existing 200 wear function.
    reduction=max(0,min(60,int(f.stats(weapon).get("wear_reduction_pct",0))))
    codes=f.calculation_codes(char,conditions,items) if char is not None and items is not None else f.active_curses(conditions)
    return max(1,math.ceil(spec["wear"]*(100-reduction)/100)) + int("rust_breath" in codes)

def native_price_after_wear(battle, weapon, wear, action):
    # The actual cast may cross a native condition bracket. Quote and check
    # the same post-debit state used by ridge.advance, not the pre-cast cost.
    post=deepcopy(battle)
    post["weaponCondition"]=min(post["weaponCondition"]-wear,weapon.durability-wear)
    post["gearCondition"]["weapon"]=min(post["gearCondition"]["weapon"],100*post["weaponCondition"]//max(1,weapon.max_durability))
    return max(0,ridge._cost(post,action))


def ready(char, conditions, items, battle):
    """All item rows must be the locked, custody-filtered native inventory.
    A passed unfiltered row is still rejected by f.available_items if supplied
    custody entries. The UUID must be exactly the weapon recorded by battle.
    """
    if battle.get(FLAG)!=1 or battle.get("status")!="active": return None
    weapon=f.actual_weapon(char,conditions,items)
    if weapon is None or str(weapon.id)!=battle.get("weaponItemId"):return None
    if (battle.get("weaponCondition") or 0)<=0 or not (battle.get("gearCondition") or {}).get("weapon"):return None
    code=f.ready_magic(char,conditions,items)
    if not code:return None
    spec=f.INCANTATIONS[code];action=ACTIONS[spec["benefit"]]
    # authoritative current native stamina, hp and weapon condition (no phantom loadout)
    if not ridge._enabled(battle,action) or battle["hp"]<=spec["hp"]:return None
    wear=effective_wear(weapon,conditions,spec,char=char,items=items)
    if battle["weaponCondition"]<=wear or weapon.durability<=wear:return None
    if battle["stamina"] < spec["stamina"] + native_price_after_wear(battle,weapon,wear,action):return None
    # Protected/held items cannot serve as price, even with the same code.
    avail=f.resources(char,conditions,[i for i in items if not f.protected(i)])
    if any(avail[k]<n for k,n in spec["price"].items()):return None
    if spec["benefit"]=="ward" and ridge._intent(battle) not in SUPERNATURAL:return None
    if spec["benefit"]=="break" and not (battle.get("rooted") or battle.get("opening")):return None
    return code


def _snapshot(char,conditions,items):
    # All mutable fields written by the 200 cost engine accounted for; if native
    # advance raises, restore even for a pure test caller (HTTP transaction also rolls back).
    return (char.hp,char.stamina,deepcopy(conditions),[(i,i.quantity,i.durability,i.equipped_slot) for i in items])


def _restore(char,conditions,snapshot):
    char.hp,char.stamina,old,rows=snapshot;conditions.clear();conditions.update(old)
    for item,qty,dur,slot in rows:item.quantity,item.durability,item.equipped_slot=qty,dur,slot


def cast_turn(char,conditions,items,battle,secret,*,expected_revision,normal_action=None,passive=False,bell_visual=None,relic_evidence=None):
    """Execute one validated native action with the paid 200 effect, then return
    the authoritative native battle state. Caller commits native state, item rows,
    observed receipt and condition_state in ONE transaction; no commit here.
    `passive` may accompany only the matching normal action. Not supplied by client.
    """
    if type(expected_revision)is not int or battle.get("revision")!=expected_revision:raise f.RuleError("stale battle")
    code=ready(char,conditions,items,battle)
    if not code:raise f.RuleError("incantation unavailable")
    spec=f.INCANTATIONS[code]; action=ACTIONS[spec["benefit"]]
    if passive:
        trigger=spec.get("passive")
        if (trigger,normal_action) not in {("guard","guard"),("quiet","flank"),("ward","cover")}:
            raise f.RuleError("passive trigger")
        if trigger=="guard" and ridge._intent(battle)=="rest": raise f.RuleError("no incoming attack")
        action=normal_action
    elif normal_action is not None:raise f.RuleError("ambiguous action")
    snap=_snapshot(char,conditions,items); observations=[]
    try:
        pre=deepcopy(battle);weapon=f.actual_weapon(char,conditions,items);before_durability=weapon.durability
        # Synchronize authoritative battle snapshot with actual Character rows.
        char.hp=min(char.hp,pre["hp"]);char.stamina=min(char.stamina,pre["stamina"])
        f.apply_magic(char,conditions,items,code,observations,secret)
        extra_wear=before_durability-weapon.durability
        pre["hp"]=char.hp;pre["stamina"]=char.stamina
        pre["weaponCondition"]=min(pre["weaponCondition"]-extra_wear,weapon.durability)
        pre["gearCondition"]["weapon"]=min(pre["gearCondition"]["weapon"],100*pre["weaponCondition"]//max(1,weapon.max_durability))
        result=ridge.advance(pre,action,incantation_effect=spec["benefit"],bell_visual=bell_visual,curse_codes=f.calculation_codes(char,conditions,items),relic_evidence=relic_evidence)
        # The native attack may wear the exact same weapon additionally.
        weapon.durability=min(weapon.durability,result["weaponCondition"])
        char.hp=max(0,result["hp"]);char.stamina=result["stamina"]
        conditions["step"]=conditions.get("step",0)+1
        f.expire_curses(conditions)
        result["incantationReceipt201"]={"name":spec["name"],"code":code,"nativeAction":action,"hpCost":spec["hp"],"staminaCost":spec["stamina"],
            "resources":dict(spec["price"]),"extraWear":extra_wear,"observed":observations}
        return result
    except Exception:
        _restore(char,conditions,snap);raise


def enabled_for(battle):
    from app.core.config import settings
    return bool(getattr(settings,"enable_fate201",False) and battle and battle.get(FLAG)==1)


def passive_trigger(char,conditions,items,battle,action):
    code=ready(char,conditions,items,battle)
    if not code:return False
    trigger=f.INCANTATIONS[code].get("passive")
    return ((trigger,action) in {("guard","guard"),("quiet","flank"),("ward","cover")}
            and not (trigger=="guard" and ridge._intent(battle)=="rest"))


def cost_label(spec,wear):
    from app.core.game_data import game_data_manager
    materials=[]
    for k,n in spec["price"].items():
        mat=game_data_manager.current.get_material(k)
        materials.append(f"{mat.name if mat else k} ×{n}")
    return spec["name"]+" ("+", ".join([*materials,
       *([f"здоровье −{spec['hp']}"] if spec["hp"] else []),
       f"силы −{spec['stamina']}", f"износ −{wear}"])+")"


def choice_rows(char,items,battle,rows=None):
    from app.domains.world import fate201, relic252
    conditions=fate201.condition_state(char)
    local_ash="ash_thirst" in relic252.local_codes(char,relic252.combat_effect_items(char,items,battle,rows),global_codes=conditions["curses"])
    if not enabled_for(battle) and not local_ash:return ridge.view(battle)["actions"]
    effective=deepcopy(battle)
    if "dead_grip" in f.active_curses(conditions):
        effective["weaponCondition"]=0
        if effective.get("gearCondition"):effective["gearCondition"]["weapon"]=0
    rows=ridge.view(effective)["actions"]
    if local_ash:
        for row in rows:
            if row.get("cost",0)>0:row["cost"]+=1;row["enabled"]=row.get("enabled",True) and battle["stamina"]>=row["cost"]
    if not enabled_for(battle):return rows
    code=ready(char,conditions,items,battle)
    if not code:return rows
    spec=f.INCANTATIONS[code];native=ACTIONS[spec["benefit"]]
    weapon=f.actual_weapon(char,conditions,items)
    label=cost_label(spec,effective_wear(weapon,conditions,spec,char=char,items=items))
    price=spec["stamina"] + native_price_after_wear(battle,weapon,effective_wear(weapon,conditions,spec,char=char,items=items),native)
    # A battle action can state its current cost (not future story outcome).
    # Mark automatic paid passive response at its actual normal action.
    for row in rows:
        if passive_trigger(char,conditions,items,battle,row["id"]):
            row["label"] += " · "+label
            row["magicLabel"]=label
            row["cost"]=price
    rows.append({"id":"incantation","label":label,"magicLabel":label,"enabled":True,"cost":price})
    return rows


def native_turn(char, conditions, items, battle, secret, action, *, bell_visual=None, allow_passive=True,intent_override=None,relic_evidence=None,rows=None):
    """Adapter mounted by the existing story-battle command while its feature
    is on and a native NEW battle was pinned. Returns native receipt/status, no
    second action queue. Physical weapon is still owned if cursed; do not break it.
    """
    from app.domains.world import curse202, relic252
    codes=set(f.active_curses(conditions)) | relic252.local_codes(char,relic252.combat_effect_items(char,items,battle,rows),global_codes=f.active_curses(conditions))
    if action=="incantation":
        b=cast_turn(char,conditions,items,battle,secret,expected_revision=battle["revision"],bell_visual=bell_visual,relic_evidence=relic_evidence)
    elif allow_passive and passive_trigger(char,conditions,items,battle,action):
        b=cast_turn(char,conditions,items,battle,secret,expected_revision=battle["revision"],normal_action=action,passive=True,bell_visual=bell_visual,relic_evidence=relic_evidence)
    else:
        effective=deepcopy(battle); suppressed="dead_grip" in f.active_curses(conditions)
        if suppressed:
            effective["weaponCondition"]=0
            if effective.get("gearCondition"):effective["gearCondition"]["weapon"]=0
        b=ridge.advance(effective,action,bell_visual=bell_visual,curse_codes=codes,intent_override=intent_override,relic_ash="ash_thirst" in relic252.local_codes(char,relic252.combat_effect_items(char,items,battle,rows),global_codes=conditions["curses"]),relic_evidence=relic_evidence)
        if suppressed:
            # Only virtual weapon power was suppressed; native armor/wounds etc
            # are preserved. The actual physical weapon has not lost durability.
            b["weaponCondition"]=battle.get("weaponCondition")
            if b.get("gearCondition"):b["gearCondition"]["weapon"]=battle["gearCondition"]["weapon"]
            b["lastEvent"]="Мёртвая кисть не удержала оружие. "+(b.get("lastEvent") or "")
        conditions["step"]=conditions.get("step",0)+1
        f.expire_curses(conditions)
        b.pop("incantationReceipt201",None)
    if receipt:=b.get("incantationReceipt201"):
        from app.core.game_data import game_data_manager
        costs=[]
        for code,n in receipt["resources"].items():
            material=game_data_manager.current.get_material(code)
            costs.append((material.name if material else code)+" −"+str(n))
        if receipt["hpCost"]:costs.append("Здоровье −"+str(receipt["hpCost"]))
        costs.extend(["Силы −"+str(receipt["staminaCost"]),"Износ −"+str(receipt["extraWear"])])
        b["lastEvent"]=receipt["name"]+" · "+"; ".join(costs)+". "+(b.get("lastEvent") or "")
    return b


async def advance_locked(db,char,raw,items,battle,action,*,bell_visual=None,allow_passive=True,intent_override=None,rows=None):
    """Common native transport adapter. Call only after existing character/item
    locks and outer revision validation. No separate commit or action queue.
    An enclosing route commits its own battle snapshot, receipts and items.
    """
    if intent_override is not None and (action!="guard" or allow_passive):
        raise ValueError("Недопустимое изменение хода")
    from app.domains.world import fate201, relic252
    conditions=fate201.condition_state(char)
    codes=set(conditions["curses"]) | relic252.local_codes(char,relic252.combat_effect_items(char,items,battle,rows),global_codes=conditions["curses"])
    snapshot=relic252.combat_snapshot(char,items,battle,rows)
    relic_evidence={}
    if not enabled_for(battle):
        if not codes:
            result=ridge.advance(battle,action,bell_visual=bell_visual,intent_override=intent_override,relic_evidence=relic_evidence)
            relic252.combat_finish(char,snapshot,battle,result,evidence=relic_evidence)
            return result
        effective=deepcopy(battle)
        if "dead_grip" in conditions["curses"]:
            effective["weaponCondition"]=0
            if effective.get("gearCondition"):effective["gearCondition"]["weapon"]=0
        result=ridge.advance(effective,action,bell_visual=bell_visual,curse_codes=codes,intent_override=intent_override,relic_ash="ash_thirst" in relic252.local_codes(char,relic252.combat_effect_items(char,items,battle,rows),global_codes=conditions["curses"]),relic_evidence=relic_evidence)
        if "dead_grip" in conditions["curses"]:
            result["weaponCondition"]=battle.get("weaponCondition")
            if result.get("gearCondition"):result["gearCondition"]["weapon"]=battle["gearCondition"]["weapon"]
        if conditions["curses"] or fate201.CONDITIONS in (char.narrative or {}):
            conditions["step"]+=1
            fate201.save_condition_state(char,conditions)
            raw[fate201.CONDITIONS]=deepcopy(char.narrative[fate201.CONDITIONS])
        relic252.combat_finish(char,snapshot,battle,result,evidence=relic_evidence)
        return result
    before_qty={str(row.id):row.quantity for row in items}
    result=native_turn(char,conditions,items,battle,fate201.secret(),action,bell_visual=bell_visual,allow_passive=allow_passive,intent_override=intent_override,relic_evidence=relic_evidence,rows=rows)
    fate201.save_condition_state(char,conditions)
    raw[fate201.CONDITIONS]=deepcopy(char.narrative[fate201.CONDITIONS])
    for row in items:
        if row.quantity==0 and before_qty.get(str(row.id),0)>0:
            await db.delete(row)
    relic252.combat_finish(char,snapshot,battle,result,evidence=relic_evidence)
    return result
