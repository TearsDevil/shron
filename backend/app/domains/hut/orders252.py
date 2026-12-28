"""One voluntary, finite-use communal preparation; caller holds character lock.

Personal materials are escrowed, not shared stock or currency. There is no XP,
reward, sale or extra loot grant. Return unused escrow exactly once.
"""
from __future__ import annotations

from copy import deepcopy
from collections import Counter
import math

from sqlalchemy import select
from app.models.game import Item, ItemCategory, ItemRarity
from app.domains.hut import needs170

KEY = "communeOrder252"
OFFER = {
    # Initial proposed tariffs (4/4/3 units) were dominated by the single-unit
    # effects. Final quotes deliberately use only one inexpensive material.
    "quiet_chest": {"name": "Тихий ларь", "cost": {"wood_chips": 1}, "kind": "road",
        "description": "Сохранит одну обычную единицу сырья при первой потере добычи из походной сумки. Трофеи, вещи и искры не защищает."},
    "dry_bed": {"name": "Сухая постель", "cost": {"rags": 1}, "kind": "sleep",
        "description": "Следующий полный сон будет короче на 10% после учёта тепла. Не сокращает лечение и восстановление искр."},
    "spare_wrap": {"name": "Запасная обмотка", "cost": {"rags": 1}, "kind": "road",
        "description": "Один раз уменьшит обычный износ оружия в походе на единицу. Надбавка за проклятие сохраняется. Если вещь цела и ремонт в избе доступен, обмотка обычно невыгодна."},
}

def saved(raw):
    state = (raw or {}).get(KEY) or {}
    return {"revision": int(state.get("revision", 0)), "active": deepcopy(state.get("active")),
            "last": deepcopy(state.get("last")), "request": deepcopy(state.get("request"))}

def store(raw, state):
    raw[KEY] = state

def usable(row):
    # Only ordinary personal stacks; no equipped, personalized or protected.
    return needs170.usable(row) and row.template_code in {code for x in OFFER.values() for code in x["cost"]}

def owned(items):
    counts = Counter()
    for row in items:
        if usable(row):
            counts[row.template_code] += row.quantity
    return counts

def public(raw, items, *, can_order):
    state = saved(raw)
    counts = owned(items)
    active = state["active"]
    # The escrow contains only the original server-owned stack metadata; it
    # is not needed by clients and is never accepted from a request.
    active = {k:v for k,v in active.items() if k != "escrow"} if active else None
    return {"revision": state["revision"], "active": active, "last": state["last"], "canOrder": can_order,
            "offers": [{"id": code, "name": d["name"], "description": d["description"],
                        "cost": [{"code": c,"required": n,"owned": counts[c]} for c,n in d["cost"].items()]}
                       for code,d in OFFER.items()]}

def lock_orders(raw, request_id, expected, code, verb):
    state = saved(raw)
    signature = [str(request_id), expected, code, verb]
    prior = state["request"]
    if prior and prior[0] == signature[0]:
        if prior != signature:
            raise ValueError("Этот запрос уже использован для другого заказа.")
        return state, None
    if state["revision"] != expected:
        raise ValueError("Заказ изменился. Обнови общину.")
    # Mutation persists request and revision only after all guards succeed.
    return state, signature

async def reserve(db, char, raw, state, signature, items, code):
    if state["active"]:
        raise ValueError("Сначала выполни или отмени прежний заказ.")
    quote = OFFER[code]["cost"]
    if not all(owned(items)[c] >= n for c,n in quote.items()):
        raise ValueError("Не хватает личных материалов.")
    escrow = []
    for c,n in quote.items():
        remaining = n
        for row in items:
            if row.template_code == c and usable(row) and remaining:
                take = min(remaining,row.quantity)
                escrow.append({"source":str(row.id),"code":c,"quantity":take,
                    "rarity":row.rarity.value,"quality":row.quality_score,
                    "durability":row.durability,"max_durability":row.max_durability,
                    "genetics":deepcopy(row.genetics or {})})
                row.quantity -= take
                remaining -= take
                if row.quantity == 0:
                    await db.delete(row)
        assert not remaining
    state.update(active={"id": signature[0],"code": code,"phase":"reserved","cost": dict(quote),"escrow":escrow},
                 revision=state["revision"]+1,request=signature)
    store(raw,state)

def _restore_shape(piece):
    """Only original ordinary resource attributes may be restored."""
    return dict(rarity=ItemRarity(piece["rarity"]),quality_score=piece["quality"],
                durability=piece["durability"],max_durability=piece["max_durability"],
                genetics=deepcopy(piece["genetics"]))

async def refund(db,char,cost,escrow=None):
    from app.core.game_data import game_data_manager
    await db.flush()
    # Existing 252 orders recorded only the price. Retain their old count
    # refund; no guessing a vanished old source's quality or genetics.
    if escrow is None:
        escrow=[dict(code=code,quantity=n,source=None,rarity="COMMON",quality=50,
                     durability=100,max_durability=100,
                     genetics={"custom_name":game_data_manager.current.get_material(code).name})
                for code,n in cost.items()]
    if not isinstance(escrow,list) or any(type(p.get("quantity")) is not int or p["quantity"]<=0 for p in escrow):
        raise ValueError("Повреждена запись материалов заказа.")
    totals=Counter()
    for piece in escrow:totals[piece["code"]]+=piece["quantity"]
    if dict(totals)!=cost:
        raise ValueError("Материалы заказа не совпадают с резервом.")
    for piece in escrow:
        code,n=piece["code"],piece["quantity"]
        shape=_restore_shape(piece)
        probe=Item(template_code=code,category=ItemCategory.RESOURCE,quantity=n,**shape)
        if not usable(probe):
            raise ValueError("Повреждена запись материалов заказа.")
        rows=(await db.scalars(select(Item).where(Item.owner_char_id==char.id, Item.hut_id==char.hut_id,
                 Item.template_code==code, Item.category==ItemCategory.RESOURCE)
                 .order_by(Item.id).with_for_update())).all()
        # Merge back into the original remaining stack where possible; never
        # promote/downgrade a stack, alter a found/custody UUID, or mutate
        # personalized resources. A fully consumed ordinary stack gets a new
        # normal UUID, with its exact former attributes (not fabricated grade).
        same=[r for r in rows if usable(r) and all(getattr(r,k)==v for k,v in shape.items())]
        found=next((r for r in same if str(r.id)==piece.get("source")),same[0] if same else None)
        if found:
            found.quantity += n
        else:
            db.add(Item(owner_char_id=char.id,hut_id=char.hut_id,template_code=code,
                        category=ItemCategory.RESOURCE,quantity=n,**shape))
        await db.flush()

def close(raw,state,used,reason):
    active=state["active"]
    title=OFFER[active["code"]]["name"]
    state.update(active=None,revision=state["revision"]+1,
                 last={"code": active["code"],"used":used,"message":f"{title}: {reason}"})
    store(raw,state)
    return state["last"]["message"]

async def cancel(db,char,raw,state,signature):
    active=state["active"]
    if not active or active["phase"]!="reserved":
        raise ValueError("Начатый заказ нельзя отменить.")
    await refund(db,char,active["cost"],active.get("escrow"))
    state["request"]=signature
    return close(raw,state,False,"материалы возвращены.")

def pin(raw,edge):
    state=saved(raw)
    active=state["active"]
    if not active or active["phase"]!="reserved" or OFFER[active["code"]]["kind"]!="road":
        return
    active["phase"]="road"
    state["revision"]+=1
    edge[KEY]={"id":active["id"],"code":active["code"],"used":False}
    store(raw,state)

def ready(edge, code):
    row=(edge or {}).get(KEY) or {}
    return row if row.get("code")==code and not row.get("used") else None

def protect_loss(edge,code,item,amount):
    """Deduct one fewer unit; no addition, no substitution, no protection of
    story/trophy or owned stacks. Mark immediately so a second loss is real."""
    from app.domains.world import life153
    if amount>0 and (row:=ready(edge,"quiet_chest")) and life153.eligible_material(code,item):
        row.update(used=True,description=f"Тихий ларь сохранил: {item.get('name',code)} ×1.")
        return amount-1
    return amount

def weapon_wear(edge,item,amount):
    if (amount>0 and (row:=ready(edge,"spare_wrap")) and item.category==ItemCategory.WEAPON
            and item.equipped_slot=="MAIN_HAND" and item.durability>=amount):
        row.update(used=True,description="Обмотка сохранила одну единицу обычной прочности оружия.")
        return amount-1
    return amount

async def finish_road(db,char,raw,edge):
    state=saved(raw)
    active=state["active"]
    pinned=edge.get(KEY) or {}
    if not active or active["phase"]!="road" or active["id"]!=pinned.get("id"):
        return None
    if pinned.get("used"):
        return close(raw,state,True,pinned["description"])
    await refund(db,char,active["cost"],active.get("escrow"))
    return close(raw,state,False,"случай не наступил, материалы возвращены.")

def sleep_duration(raw,duration,now):
    state=saved(raw)
    active=state["active"]
    if active and active["code"]=="dry_bed" and active["phase"]=="reserved":
        shorter=math.ceil(duration*.9)
        # If a medical recovery floor leaves no time saved, escrow remains
        # pending for a genuinely useful next sleep instead.
        recovery=math.ceil(raw.get("recover_until",0))
        if max(now+shorter,recovery)<max(now+duration,recovery):
            active["phase"]="sleep"
            state["revision"]+=1
            store(raw,state)
            return shorter
    return duration

def finish_sleep(raw):
    state=saved(raw);active=state["active"]
    if active and active["code"]=="dry_bed" and active["phase"]=="sleep":
        return close(raw,state,True,"сон завершён быстрее.")
    return None

def interrupt_sleep(raw):
    state=saved(raw);active=state["active"]
    if active and active["phase"]=="sleep":
        active["phase"]="reserved"
        state["revision"]+=1
        store(raw,state)
