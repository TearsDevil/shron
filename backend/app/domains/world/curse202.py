"""Global consequences of the canonical 201 curse state, never another ledger.

An existing affliction remains effective even if new adventures are disabled;
characters without afflictions and the disabled feature have identical legacy
formulas. Projection is side-effect-free, no cure can be purchased via a GET.
"""
import math
from app.domains.world.fate200_catalog import CURSES, CURE_PRICE

TEXT = {
 "dead_grip":"Кисть не держит оружие. Можно защищаться и драться без него.",
 "mirror_flesh":"Чужой облик скрывает прежнее лицо. Родной облик не утрачен.",
 "mute":"Голос не слушается. Жестами всё ещё можно объясниться.",
 "rust_breath":"При использовании вещи быстрее изнашиваются.",
 "sleepless":"Силы восстанавливаются медленнее; отдых всё ещё помогает.",
 "crooked_sight":"Зрение обманывает, следы и работа с мелкими деталями даются труднее.",
 "hunter_shadow":"За спиной слышны шаги. В дороге труднее оставаться незамеченным.",
 "cold_blood":"Раны переносятся тяжелее.",
 "oath_bind":"Чужая клятва мешает доверию и убеждению.",
 "ash_thirst":"Долгое усилие быстрее иссушает силы.",
}

def state(char,now=None):
    if not ((getattr(char,"narrative",None) or {}).get("fate201Conditions") or (getattr(char,"narrative",None) or {}).get("ferry209Oath")):
        return {"curses":{},"now":0}
    from app.domains.world.fate201 import condition_state
    return condition_state(char,now)

def active_codes(char,now=None):
    from app.domains.world import relic252
    ordinary=frozenset(state(char,now)["curses"])
    return ordinary | relic252.local_codes(char,global_codes=ordinary)

def no_weapon(char):
    return "dead_grip" in active_codes(char)

def suppress_weapon(char,items):
    """For equipped use only. Never remove the row, slot or inventory ownership."""
    from app.domains.world import relic252
    usable=[i for i in items if relic252.code_of(i) is None or relic252.enabled()]
    return [i for i in usable if getattr(i.category,"value",i.category)!="WEAPON"] if no_weapon(char) else usable

def appearance(char):
    from app.domains.world.fate200 import effective_appearance
    return effective_appearance(char,state(char))

def public_curses(char,items=None):
    cs=state(char)
    from app.domains.world import relic252
    locals_=relic252.curse_rows(char,items,global_codes=cs["curses"])
    if not cs["curses"]:return locals_
    from app.domains.hut.service import resident_location
    room,home,_=resident_location(char)
    at_healer=(home and getattr(char,"status",None) is not None and
        getattr(char.status,"value",char.status)=="IDLE" and room=="herbalist_4")
    from app.domains.world.fate201 import away
    from app.domains.world import life153
    at_healer=at_healer and not away(char.narrative) and not life153.spirit(char.narrative)
    stock={}
    from app.domains.world import fate200 as f
    for i in items or []:
        if i.quantity>0 and not f.protected(i):stock[i.template_code]=stock.get(i.template_code,0)+i.quantity
    can_pay=all(stock.get(k,0)>=n for k,n in CURE_PRICE.items())
    methods={"npc":"Попросить помощь знахаря","rite":"Провести обряд","deed":"Искупить поступком"}
    oath=bool((char.narrative or {}).get("ferry209Oath"))
    rows=[dict(code=k,name=CURSES[k]["name"],description=("Данное Мирону слово не даёт удержать оружие. Ерофей ждёт на острове забытых; вернись к пристани в предании «Обратный перевоз» и расспроси Мирона о дороге. Обычный обряд эту клятву не отменяет." if oath and k=="dead_grip" else TEXT[k]),
         **({"recoveryPath":"ferry_oath211"} if oath and k=="dead_grip" else {}),
         remainingHours=None if oath and k=="dead_grip" else max(1,math.ceil((row["until_at"]-cs["now"])/3600)),
         cureMethods=[dict(id=m,label=methods[m],available=bool(at_healer and (m=="npc" or m=="rite" and can_pay)),
                           **({"cost":"Зола ×1, болотный янтарь ×1"} if m=="rite" else {}))
                       for m in CURSES[k]["methods"]] if not (oath and k=="dead_grip") else []) for k,row in cs["curses"].items()]
    for local in locals_:
        existing=next((x for x in rows if x["code"]==local["code"]),None)
        if existing:existing["description"]+=" "+local["description"]
        else:rows.append(local)
    return rows

def combat_recovery(codes,amount):
    return max(1,amount//2) if amount>0 and "sleepless" in codes else amount

def combat_wear(codes,amount):
    return amount+1 if amount>0 and "rust_breath" in codes else amount

def combat_damage(codes,amount):
    return amount+max(1,amount//5) if amount>0 and "cold_blood" in codes else amount

def combat_stamina(codes,delta):
    if delta>0:return combat_recovery(codes,delta)
    return delta-1 if delta<0 and "ash_thirst" in codes else delta

def combat_loadout(char,loadout):
    """Tag a new native battle only; old state can read live codes without
    changing the saved equipment identity. Agents use suppression separately."""
    from copy import deepcopy
    codes=active_codes(char)
    return {**deepcopy(loadout),"curse202":sorted(codes)} if codes else loadout

def recover(char,amount):return combat_recovery(active_codes(char),amount)
def wear(char,amount):return combat_wear(active_codes(char),amount)
def damage(char,amount):return combat_damage(active_codes(char),amount)
def stamina(char,delta):return combat_stamina(active_codes(char),delta)
def awareness(char):
    codes=active_codes(char)
    return .10*sum(c in codes for c in ("crooked_sight","hunter_shadow"))
def craft_penalty(char):
    return 2 if "crooked_sight" in active_codes(char) else 0

def effective_stat(name,value,codes):
    if name=="charisma" and "mute" in codes:return min(value,3)
    if name=="intellect" and "crooked_sight" in codes:return max(1,value-3)
    if name=="endurance" and "cold_blood" in codes:return max(1,value-2)
    if name=="charisma" and "oath_bind" in codes:return max(1,value-1)
    return value

def public_magic(char,items,cs):
    """Known actual equipped instance only, no raw binding/roll/cooldown leaks."""
    from app.domains.world import fate200 as f
    from app.core.game_data import game_data_manager
    w=next((i for i in items or [] if i.equipped_slot=="MAIN_HAND" and f.category(i)=="WEAPON" and f.owned(char,i)),None)
    code=f.incantation(w)
    if not code:return None
    row=f.INCANTATIONS[code]
    cfg=game_data_manager.current
    names=[]
    for resource,amount in row["price"].items():
        mat=cfg.get_material(resource)
        names.append(f"{mat.name if mat else resource} ×{amount}")
    if row["hp"]:names.append(f"здоровье −{row['hp']}")
    if row["stamina"]:names.append(f"силы −{row['stamina']}")
    from app.domains.combat.fate201_magic import effective_wear
    names.append(f"прочность −{effective_wear(w,cs,row,char=char,items=items)}")
    recipe=cfg.recipes_riddles.recipes.get(w.template_code)
    from app.domains.world import fate201
    return dict(name=row["name"],weaponName=(w.genetics or {}).get("custom_name") or (recipe.name if recipe else w.template_code),
        description=row["prose"],mode="Активный и ответный" if row.get("passive") else "Активный",
        cost=", ".join(names),available=fate201.enabled() and f.ready_magic(char,cs,[i for i in items if not f.protected(i)])==code)
