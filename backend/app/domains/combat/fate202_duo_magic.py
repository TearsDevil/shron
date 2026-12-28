"""Bounded paid incantations on existing duo round, with per-player authority."""
from copy import deepcopy
from types import SimpleNamespace
from app.core.config import settings
from app.domains.combat import duo157 as native, fate201_magic as m, gear_062 as gear
from app.domains.world import fate200 as f, fate201, curse202, relic252

ACTIONS={"force":"attack","guard":"defend","quiet":"distract","escape":"distract","ward":"cover","rally":"defend","break":"attack"}

def projected(char,hero):
    return SimpleNamespace(id=char.id,hut_id=char.hut_id,hp=hero["hp"],stamina=hero["stamina"],narrative=char.narrative)

def pin(battle,reservations):
    if settings.enable_fate201:
        battle[m.FLAG]=1
        for h,ident in zip(battle["heroes"],reservations):h["weaponItemId"]=ident

def effective(char,battle,i):
    pre=deepcopy(battle);h=pre["heroes"][i]
    global_=set(curse202.state(char)["curses"])
    # The reserved combat's virtual armor/weapon condition, not the database
    # row (wear is settled at round end), suppresses a broken relic's curse.
    snap=native.equipment_condition(h)
    reserve=(char.narrative or {}).get("_coopBattle157") or {}
    available=relic252.effect_items(char)
    slots={"weapon":h.get("weaponItemId") or reserve.get("weapon")}
    for row in available:
        if str(row.id) in reserve.get("armor",()):slots[row.equipped_slot]=str(row.id)
    available=relic252.combat_effect_items(char,available,{"gearKit":h.get("gearKit"),"gearCondition":snap},slots)
    cs=global_|relic252.local_codes(char,available,global_codes=global_)
    if cs:h["curse202"]=sorted(cs)
    else:h.pop("curse202",None)
    if "dead_grip" in cs:h["magicDisarmed"]=True
    else:h.pop("magicDisarmed",None)
    return pre

def quote(char,items,battle,i):
    if not m.enabled_for(battle) or not native.standing(battle["heroes"][i]):return None
    battle=effective(char,battle,i)
    h=battle["heroes"][i]; c=projected(char,h); conditions=fate201.condition_state(char)
    w=f.actual_weapon(c,conditions,items); snap=native.equipment_condition(h)
    if w is None or str(w.id)!=h.get("weaponItemId") or not snap or not snap["weapon"]:return None
    code=f.ready_magic(c,conditions,items)
    if not code:return None
    spec=f.INCANTATIONS[code];action=ACTIONS[spec["benefit"]]
    if spec["benefit"]=="ward" and battle["intent"] not in ("heavy","leshy_root_grab","leshy_shatter","leshy_ravage"):return None
    if spec["benefit"]=="break" and not (h.get("rooted") or h.get("opening") or battle.get("teamOpening")):return None
    wear=m.effective_wear(w,conditions,spec,char=char,items=items)
    if w.durability<=wear or h["hp"]<=spec["hp"] or action not in native.available(battle,i):return None
    if any(f.resources(c,conditions,[v for v in items if not f.protected(v)])[k]<n for k,n in spec["price"].items()):return None
    pre=deepcopy(battle);hero=pre["heroes"][i]
    lost=max(0,gear.condition(w)-100*(w.durability-wear)//max(1,w.max_durability))
    hero["magicWear"]=hero.get("magicWear",0)+lost
    if not native.equipment_condition(hero)["weapon"]:return None
    price=spec["stamina"]+native.action_cost(pre,i,action)
    if h["stamina"]<price:return None
    return code,spec,action,wear,price,lost

def passive(q,battle,action):
    return bool(q and (q[1].get("passive"),action) in {("guard","defend"),("quiet","distract"),("ward","cover")} and battle["intent"] not in ("brace","rest"))

async def available(db,char,battle,i):
    from app.api.mire_063 import owned
    await relic252.load(db,char)
    battle=effective(char,battle,i)
    choices=native.available(battle,i)
    if not m.enabled_for(battle):return choices,None
    q=quote(char,await owned(db,char.id),battle,i)
    return ([*choices,"incantation"],q) if q else (choices,None)

async def resolve(db,members,battle,pending):
    """Call only under existing session and sorted member locks after both commands."""
    for c in members:await relic252.load(db,c)
    if not m.enabled_for(battle) and not any(curse202.active_codes(c) or relic252.effect_items(c) for c in members):
        return native.turn(battle,pending)
    from app.api.mire_063 import owned
    pre=deepcopy(battle); effects=[None,None]; receipts=[None,None]; actions=list(pending); snapshots=[{},{}]
    for i,char in enumerate(members):
        pre=effective(char,pre,i);h=pre["heroes"][i]
        if not native.standing(h):continue
        items=await owned(db,char.id,lock=True); relic252.bind(char,items); cs=fate201.condition_state(char)
        reserve=(char.narrative or {}).get("_coopBattle157") or {}
        slots={"weapon":h.get("weaponItemId") or reserve.get("weapon")}
        for row in items:
            if str(row.id) in reserve.get("armor",()):slots[row.equipped_slot]=str(row.id)
        condition=native.equipment_condition(h)
        if condition is not None:
            snapshots[i]=relic252.combat_snapshot(char,items,{"gearKit":h["gearKit"],"gearCondition":condition},slots)
        q=quote(char,items,pre,i)
        if actions[i]=="incantation" and not q:
            # Concurrent unavailability after submitting the other player's
            # pending choice does not debit or deadlock the accepted round.
            actions[i]="defend"
            receipts[i]={"text":"Наговор больше недоступен. Вместо наговора — защита.","nativeAction":"defend"}
        elif actions[i]=="incantation" or passive(q,pre,actions[i]):
            code,spec,action,wear,price,lost=q;c=projected(char,h);w=f.actual_weapon(c,cs,items)
            before=w.durability; qty={str(v.id):v.quantity for v in items};obs=[]
            f.apply_magic(c,cs,items,code,obs,fate201.secret())
            h["hp"]=c.hp;h["stamina"]=c.stamina
            h["magicWear"]=h.get("magicWear",0)+lost
            actions[i]=action;effects[i]=spec["benefit"]
            receipts[i]={"name":spec["name"],"code":code,"nativeAction":action,"hpCost":spec["hp"],"staminaCost":spec["stamina"],"extraWear":before-w.durability,"resources":dict(spec["price"]),"observed":obs,"text":m.cost_label(spec,before-w.durability)}
            for v in items:
                if v.quantity==0 and qty.get(str(v.id),0)>0:await db.delete(v)
        if m.enabled_for(battle) or cs["curses"] or fate201.CONDITIONS in (char.narrative or {}):
            cs["step"]+=1;f.expire_curses(cs);fate201.save_condition_state(char,cs)
    contacts=[False,False]
    out=native.turn(pre,actions,incantation_effects=effects,relic_contacts=contacts)
    for i,char in enumerate(members):
        notes=[]
        if actions[i]=="attack" and any(e.get("type")=="damage" and e.get("actor")==i and e.get("target")=="enemy" and e.get("value",0)>0 for e in out["events"]):
            notes.append(relic252.trigger(char,snapshots[i].get("axe")))
        if contacts[i]:
            notes.append(relic252.trigger(char,snapshots[i].get("shield")))
        if any(notes):
            receipts[i]={**(receipts[i] or {"nativeAction":actions[i]}),
                         "text":" ".join(filter(None,[(receipts[i] or {}).get("text"),*notes]))}
    out["magicReceipts201"]=receipts
    for i,receipt in enumerate(receipts):
        if receipt and receipt.get("code"):out["events"].append({"type":"incantation","actor":i,"target":i,"source":receipt["code"]})
    return out
