"""Paid incantations in native Mire / hunt turns. Not a parallel game engine."""
from copy import deepcopy
from app.domains.combat import fate201_magic as shared, sandbox_061 as native, gear_062 as gear, wear222
from app.domains.world import fate200 as f, fate201, curse202, attributes203, relic252
from app.core.config import settings

ACTIONS={"force":"heavy","guard":"guard","quiet":"dodge","escape":"dodge","ward":"guard","rally":"guard","break":"heavy"}

def pin(battle,weapon_id,on=True):
    if on and settings.enable_fate201 and gear.is_versioned(battle["loadout"]):
        battle[shared.FLAG]=1
        battle["weaponItemId"]=weapon_id
        if battle.get("enemyProfile") in native.enemies_063.PROFILES:
            battle[native.ATTR_VERSION]=1

def quote(char,conditions,items,battle):
    if not shared.enabled_for(battle) or battle["status"]!="active":return None
    weapon=f.actual_weapon(char,conditions,items)
    if weapon is None or str(weapon.id)!=battle.get("weaponItemId") or not battle["condition"].get("weapon"):return None
    code=f.ready_magic(char,conditions,items)
    if not code:return None
    spec=f.INCANTATIONS[code];action=ACTIONS[spec["benefit"]]
    wear=shared.effective_wear(weapon,conditions,spec,char=char,items=items)
    if weapon.durability<=wear or battle["hp"]<=spec["hp"]:return None
    if spec["benefit"]=="ward" and not (battle["intent"]=="heavy" and battle["enemyProfile"] in {"bog_wraith","mavka","story_gatekeeper"}):return None
    if spec["benefit"]=="break" and not battle.get("opening"):return None
    avail=f.resources(char,conditions,[i for i in items if not f.protected(i)])
    if any(avail[k]<n for k,n in spec["price"].items()):return None
    pre=effective(char,battle)
    pre["condition"]["weapon"]=min(pre["condition"]["weapon"],100*(weapon.durability-wear)//max(1,weapon.max_durability))
    if pre["condition"]["weapon"]<=0:return None
    price=spec["stamina"]+native.action_cost(pre,action)
    if price>min(battle["stamina"],char.stamina):return None
    return code,spec,action,wear,price

def passive(q,battle,action):
    if not q:return False
    return (q[1].get("passive"),action) in {("guard","guard"),("quiet","dodge"),("ward","guard")} and battle["intent"]!="brace"

def effective(char,battle,items=None,rows=None):
    global_=set(curse202.state(char)["curses"]); codes=global_|relic252.local_codes(char,relic252.combat_effect_items(char,items,battle,rows),global_codes=global_);pre=deepcopy(battle)
    if codes:pre["curse202"]=sorted(codes)
    else:pre.pop("curse202",None)
    if "dead_grip" in codes:
        pre["condition"]["weapon"]=0
        if wear222.KEY in pre:pre[wear222.KEY]=0
    # Recompute after each accepted turn from canonical allocation and
    # current curses. The encounter marker contains no numerical values.
    pre.pop(native.ATTR_TURN,None)
    if settings.enable_fate201 and pre.get(native.ATTR_VERSION)==1:
        pre[native.ATTR_TURN]={stat:attributes203.excess(char,stat)
                              for stat in ("strength","dexterity","endurance","will")}
    return pre

def choices(char,items,battle,rows=None):
    rows=native.view(effective(char,battle,items,rows))["actions"]
    if not shared.enabled_for(battle):return rows
    conditions=fate201.condition_state(char)
    q=quote(char,conditions,items,battle)
    if not q:return rows
    code,spec,action,wear,price=q
    label=shared.cost_label(spec,wear)
    for row in rows:
        if passive(q,battle,row["id"]): row.update(label=row["label"]+" · "+label,magicLabel=label,cost=price)
    rows.append({"id":"incantation","label":label,"magicLabel":label,"cost":price,"enabled":True})
    return rows

async def advance(db,char,raw,items,battle,action,*,rows=None,**kwargs):
    enabled=shared.enabled_for(battle)
    conditions=fate201.condition_state(char)
    if not enabled and not effective(char,battle,items,rows).get("curse202"):return native.advance(battle,action,**kwargs)
    q=quote(char,conditions,items,battle)
    cast=action=="incantation" or passive(q,battle,action)
    if cast and not q:raise native.InvalidAction("Наговор недоступен")
    pre=effective(char,battle,items,rows); obs=[]
    if cast:
        code,spec,native_action,wear,price=q
        weapon=f.actual_weapon(char,conditions,items); qty={str(i.id):i.quantity for i in items}
        char.hp=min(char.hp,battle["hp"]);char.stamina=min(char.stamina,battle["stamina"])
        before=weapon.durability
        f.apply_magic(char,conditions,items,code,obs,fate201.secret())
        wear=before-weapon.durability
        pre["hp"]=char.hp;pre["stamina"]=char.stamina
        pre["condition"]["weapon"]=min(pre["condition"]["weapon"],gear.condition(weapon))
        wear222.reconcile(pre,weapon,True)
        nxt=native.advance(pre,native_action,incantation_effect=spec["benefit"])
        receipt={"code":code,"name":spec["name"],"nativeAction":native_action,"hpCost":spec["hp"],
                 "staminaCost":spec["stamina"],"extraWear":wear,"resources":dict(spec["price"]),"observed":obs}
        nxt["incantationReceipt201"]=receipt
        nxt["lastEvent"]=shared.cost_label(spec,wear)+". "+(nxt.get("lastEvent") or "")
        for row in items:
            if row.quantity==0 and qty.get(str(row.id),0)>0:await db.delete(row)
    else:
        suppressed="dead_grip" in f.active_curses(conditions)
        nxt=native.advance(pre,action,**kwargs)
        if suppressed:
            nxt["condition"]["weapon"]=battle["condition"]["weapon"]
            if wear222.KEY in battle:
                nxt[wear222.KEY]=battle[wear222.KEY]
                nxt[wear222.CREDIT]=battle[wear222.CREDIT]
                nxt.pop(wear222.HIT,None)
            nxt["turnEvents"]=[e for e in nxt["turnEvents"] if not (e["type"]=="wear" and e.get("slot")=="weapon")]
        nxt.pop("incantationReceipt201",None)
    if enabled or conditions["curses"] or fate201.CONDITIONS in (char.narrative or {}):
        conditions["step"]+=1;f.expire_curses(conditions)
        fate201.save_condition_state(char,conditions);raw[fate201.CONDITIONS]=deepcopy(char.narrative[fate201.CONDITIONS])
    return nxt
