"""Bounded paid incantations on existing duo round, with per-player authority."""
from copy import deepcopy
from types import SimpleNamespace
from app.core.config import settings
from app.domains.combat import duo157 as native, fate201_magic as m, gear_062 as gear
from app.domains.world import fate200 as f, fate201, curse202

ACTIONS={"force":"attack","guard":"defend","quiet":"distract","escape":"distract","ward":"cover","rally":"defend","break":"attack"}

def projected(char,hero):
    return SimpleNamespace(id=char.id,hut_id=char.hut_id,hp=hero["hp"],stamina=hero["stamina"],narrative=char.narrative)

def pin(battle,reservations):
    if settings.enable_fate201:
        battle[m.FLAG]=1
        for h,ident in zip(battle["heroes"],reservations):h["weaponItemId"]=ident

def effective(char,battle,i):
    cs=curse202.active_codes(char);pre=deepcopy(battle);h=pre["heroes"][i]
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
    wear=m.effective_wear(w,conditions,spec)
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
    battle=effective(char,battle,i)
    choices=native.available(battle,i)
    if not m.enabled_for(battle):return choices,None
    q=quote(char,await owned(db,char.id),battle,i)
    return ([*choices,"incantation"],q) if q else (choices,None)

async def resolve(db,members,battle,pending):
    """Call only under existing session and sorted member locks after both commands."""
    if not m.enabled_for(battle) and not any(curse202.active_codes(c) for c in members):return native.turn(battle,pending)
    from app.api.mire_063 import owned
    pre=deepcopy(battle); effects=[None,None]; receipts=[None,None]; actions=list(pending)
    for i,char in enumerate(members):
        pre=effective(char,pre,i);h=pre["heroes"][i]
        if not native.standing(h):continue
        items=await owned(db,char.id,lock=True); cs=fate201.condition_state(char)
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
        cs["step"]+=1;f.expire_curses(cs);fate201.save_condition_state(char,cs)
    out=native.turn(pre,actions,incantation_effects=effects)
    out["magicReceipts201"]=receipts
    for i,receipt in enumerate(receipts):
        if receipt and receipt.get("code"):out["events"].append({"type":"incantation","actor":i,"target":i,"source":receipt["code"]})
    return out
