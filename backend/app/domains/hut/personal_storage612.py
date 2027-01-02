"""Closed, server-authoritative personal workshop storage.

Each whole row occupies one slot; a showcase is solely a nullable position
on that same membership row. No Item mutation, award, ownership transfer,
or implicit stack merge occurs. Ordinary inventory and custody queries remain
filtered independently of the admission flag.
"""
from time import time
from math import dist
from fastapi import HTTPException
from sqlalchemy import select, insert, delete, update, func, or_, and_
from app.core.config import settings
from app.models.game import Character, Item, Hut, HutRoom
from app.domains.crafting import equipment160, ridge_gear163, cudgel266
from app.domains.world import custody201, fate200, floor172, pack261, mire063, storage612, storage_room648
from app.domains.hut.service import serialize_item
from app.domains.world.navigation_030 import DEFAULT_CELLAR_1_NAVMESH

CAPACITY, DISPLAY_CAPACITY, SLOTS = 30, 5, 10
ROOM=storage_room648.ROOM
POINTS=storage_room648.POINTS

def near_chest(char,slot=None):
    # Old saved chest membership may drain at the old native workbench only
    # while the new floor is disabled. No new claim/deposit/show there.
    if storage_room648.consistent(char,"cellar_1"):
        return not storage_room648.admitted() and floor172.at(char,"wp_workbench",DEFAULT_CELLAR_1_NAVMESH)
    if not storage_room648.consistent(char,ROOM):
        return False
    return (storage_room648.near(char,storage_room648.BENCH) or
            any(storage_room648.near(char,p) for p in (POINTS if slot is None else (POINTS[slot-1],))))
DRAIN_ACTIONS = {"withdraw", "hide", "release"}
chests, membership, receipts = storage612.chests, storage612.membership, storage612.receipts
PUBLIC_FIELDS = {"template_code","name","category","rarity","quantity","durability","max_durability","quality_score"}
# Curated DTO; the general inventory serializer is not a storage history contract.
OWNER_FIELDS = PUBLIC_FIELDS | {"id","equipped_slot","display_rarity","art_code","cudgelAppearance267","heldAppearance274","memory443","repair_cost","salvage_policy"}

def public_item(item):
    g=item.genetics or {}
    return dict(template_code=item.template_code,name=str(g.get("custom_name") or g.get("name") or item.template_code)[:128],
                category=ridge_gear163.public_category(item).value,rarity=item.rarity.value,quantity=item.quantity,
                durability=item.durability,max_durability=item.max_durability,quality_score=item.quality_score)

def known_history(item):
    # Existing 443 public projection is authoritative for modern history.
    # Legacy 266 with actual saved facts is still readable even when the
    # development flag is OFF; don't synthesize an observation or date.
    old=(item.genetics or {}).get(cudgel266.META)
    modern=old.get("journey443") if isinstance(old,dict) else None
    if isinstance(modern,dict):
        fields={"kind","at","location","result","role","source","before","after","breaks","used","prevented","saves","guard","damage","wear","contacts","shieldWear"}
        entries=[{k:v for k,v in row.items() if k in fields and isinstance(v,(str,int,float))}
                 for row in (modern.get("events") if isinstance(modern.get("events"),list) else []) if isinstance(row,dict) and isinstance(row.get("kind"),str)][-40:]
        result=dict(itemId=str(item.id),origin=modern["origin"] if isinstance(modern.get("origin"),str) and modern["origin"] else "Происхождение не записано",history=entries,notes=[])
        for name in ("creator","createdAt","journeys","repairs","breaks"):
            if name in modern and isinstance(modern[name],(str,int)):result[name]=modern[name]
        return result
    if not cudgel266.exact(item) or not isinstance(old,dict) or not old:
        return None
    visible={"kind","at","source","before","after","category","owner","opponent","outcome","location","result","role"}
    events=[{k:v for k,v in row.items() if k in visible and isinstance(v,(str,int,float))}
            for row in (old.get("history") if isinstance(old.get("history"),list) else []) if isinstance(row,dict) and isinstance(row.get("kind"),str)][-40:]
    out=dict(itemId=str(item.id),origin=old["origin"] if isinstance(old.get("origin"),str) and old["origin"] else "Происхождение не записано",
             history=events,notes=[],historySource="legacy266")
    for key,source in (("creator","author"),("createdAt","createdAt"),("repairs","repairs"),("breaks","breaks")):
        if source in old and isinstance(old[source],(str,int)):
            out[key]=old[source]
    trait=cudgel266.trait_id(item) if isinstance(old.get("trait"),str) else None
    if trait in cudgel266.TRAITS:
        name,description=cudgel266.TRAITS[trait]
        out["notes"]=[dict(id=trait,trait=trait,name=name,text=description,status="known",effective="recorded_legacy")]
    return out

def own_item(item,*,showcased=None):
    native=serialize_item(item)
    result={k:v for k,v in native.items() if k in OWNER_FIELDS}
    # Keep the legacy frontend InventoryItem shape without exposing stored
    # rule receipts, hidden counters, thresholds or owner fingerprints.
    result["genetics"]={}
    if showcased is not None:
        result["showcased"]=showcased
        history=known_history(item)
        if history is not None:
            result["history"]=history
    return result

def unavailable_owner(char):
    raw=char.narrative or {}
    sparks=raw.get("sparks153")
    # A persisted spirit is not alive merely because Five Sparks has been
    # disabled for an experiment. Keep the UUID and chest assigned until
    # native restoration of the SAME character or explicit future policy.
    return isinstance(sparks,dict) and sparks.get("sparks")==0

def admission():
    return storage_room648.admitted()

def require(ok, detail, status=409):
    if not ok:
        raise HTTPException(status, detail)

async def actors(db,user_id,*,lock=False):
    # Native authenticated user -> actual active character, never supplied
    # owner/hut. Same hut/Character lock order as existing shared stock.
    row=(await db.execute(select(Character.id,Character.hut_id).where(Character.user_id==user_id))).first()
    require(row is not None,"Персонаж не найден",404)
    ident,hut=row
    if lock:
        require(await db.scalar(select(Hut.id).where(Hut.id==hut).with_for_update(key_share=True)) is not None,"Изба недоступна")
    query=select(Character).where(Character.id==ident,Character.hut_id==hut).execution_options(populate_existing=True)
    char=await db.scalar(query.with_for_update() if lock else query)
    require(char is not None,"Состав избы изменился",404)
    return char

async def require_schema(db):
    require(storage_room648.runtime_scope(),"Недоступно",404)
    require(await storage612.async_mode(db)==storage612.REVISION,"Недоступно",404)

def pins(char):
    # No private trade runtime in release. Honor any already recorded active
    # claim defensively; never enable a new escrow or reservation mechanic.
    saved=(char.narrative or {}).get("trade448t") or {}
    if not isinstance(saved,dict): return set()
    return {str(uid) for value in saved.values() if isinstance(value,dict) and value.get("state")=="open"
            and isinstance(value.get("expires"),(float,int)) and value["expires"]>time()
            for uid in (value.get("pins") or {})}

def withdrawal_room(rows):
    # Storage-only transfer check, not inventory427 or a global carry cap.
    used=sum(i.quantity>0 and not i.equipped_slot for i in rows)
    limit=mire063.CARRY_LIMIT
    return used<limit,f"Рюкзак: {used}/{limit} мест. Освободи хотя бы одно место целиком."

async def owner_chest(db, char):
    return (await db.execute(select(chests).where(chests.c.hut_id==char.hut_id,chests.c.owner_char_id==char.id))).mappings().one_or_none()

async def gate(db, user_id, lock=False, request_id=None, *, at_bench=True):
    await require_schema(db)
    char = await actors(db,user_id,lock=lock)
    own = await owner_chest(db,char)
    known_receipt = request_id is not None and await db.scalar(select(receipts.c.request_id).where(receipts.c.owner_char_id==char.id,receipts.c.request_id==request_id)) is not None
    require(admission() or own is not None or known_receipt,"Недоступно",404)
    if storage_room648.consistent(char,ROOM):
        room=await storage_room648.room(db,char,ROOM)
        require(room is not None and room.is_unlocked and not unavailable_owner(char) and await storage_room648.free(db,char)
                and (not at_bench or near_chest(char)),"Подойди к своему сундуку в личной мастерской")
    else:
        require(not storage_room648.admitted() and (own is not None or known_receipt)
                and storage_room648.consistent(char,"cellar_1") and await storage_room648.open_cellar(db,char)
                and await storage_room648.free(db,char) and not unavailable_owner(char) and near_chest(char)
                and at_bench,"Личные сундуки находятся в отдельной мастерской")
    return char,own

async def bag(db,char,lock=False):
    q=select(Item).where(Item.owner_char_id==char.id,Item.hut_id==char.hut_id,Item.quantity>0).order_by(Item.id).execution_options(populate_existing=True)
    if lock:q=q.with_for_update()
    return list((await db.scalars(q)).all())

def eligible(item,char,pins):
    # Exclude protected/quest-bound relics, equipped objects and selected/pinned
    # supplies. Ordinary rare gear remains eligible regardless of quality.
    return (item.owner_char_id==char.id and item.hut_id==char.hut_id and item.quantity>0 and not item.equipped_slot
            and not custody201.protected_item(item) and not fate200.protected(item)
            and not equipment160.is_protected(item) and not ridge_gear163.protected(item)
            and not (item.genetics or {}).get("questReward")
            and str(item.id) not in ((char.narrative or {}).get(pack261.HOME) or [])
            and str(item.id) not in pins)

async def projection_for(db,char,own):
    by_slot={row.slot: {"slot":row.slot,"name":row.name,"isOwner":row.owner_char_id==char.id,"display":[]}
             for row in (await db.execute(select(chests.c.slot,Character.name,chests.c.owner_char_id)
                        .join(Character,Character.id==chests.c.owner_char_id).where(chests.c.hut_id==char.hut_id)))}
    owner_items=[]
    q=storage612._storage_rows_query(char.hut_id)
    q=q.join(chests,and_(chests.c.hut_id==membership.c.hut_id,chests.c.slot==membership.c.slot))
    # Never identify private rows by a visible slot number alone. At READ
    # COMMITTED, a stale own slot may already have been reassigned.
    q=q.where(or_(membership.c.display_position.is_not(None),
                  and_(chests.c.owner_char_id==char.id,Item.owner_char_id==char.id) if own else False))
    for item,slot,pos in (await db.execute(q.order_by(membership.c.slot,membership.c.display_position,membership.c.item_id))).all():
        if pos is not None and slot in by_slot:
            by_slot[slot]["display"].append(dict(public_item(item),position=pos))
        if own and slot==own["slot"] and item.owner_char_id==char.id:
            owner_items.append(own_item(item,showcased=pos is not None))
    available=[]
    if own and admission():
        pinned=pins(char)
        available=[own_item(i) for i in await bag(db,char) if eligible(i,char,pinned)]
    return dict(enabled=True,admissionOpen=admission(),room=floor172.current_room(char),legacyDrain=storage_room648.consistent(char,"cellar_1"),capacity=CAPACITY,displayCapacity=DISPLAY_CAPACITY,
                slots=[dict(by_slot.get(s,{"slot":s,"name":None,"isOwner":False,"display":[]}),point=list(POINTS[s-1])) for s in range(1,SLOTS+1)],
                own={"slot":own["slot"],"used":len(owner_items),"items":owner_items} if own else None,
                availableItems=available)

async def projection(db,user_id):
    # Coherent view: serialize with all other same-hut storage operations.
    # No writes occur; the session releases its locks on response close.
    char,own=await gate(db,user_id,lock=True)
    return await projection_for(db,char,own)

async def scene(db,user_id):
    """Minimal labels for actual cellar floor; no item IDs or stock contents."""
    char,own=await gate(db,user_id,lock=True,at_bench=False)
    rows=await db.execute(select(chests.c.slot,chests.c.owner_char_id,Character.name,
              func.count(membership.c.display_position).label("display_count"))
        .join(Character,Character.id==chests.c.owner_char_id)
        .outerjoin(membership,and_(membership.c.hut_id==chests.c.hut_id,membership.c.slot==chests.c.slot))
        .where(chests.c.hut_id==char.hut_id)
        .group_by(chests.c.slot,chests.c.owner_char_id,Character.name))
    by_slot={r.slot:dict(slot=r.slot,name=r.name,isOwner=r.owner_char_id==char.id,displayCount=r.display_count) for r in rows}
    return dict(enabled=True,admissionOpen=admission(),
                slots=[dict(by_slot.get(s,dict(slot=s,name=None,isOwner=False,displayCount=0)),point=list(POINTS[s-1])) for s in range(1,SLOTS+1)])

async def receipt_status(db,user_id,request_id):
    """Receipt lookup is read-only and independent of room/admission. No
    action can be initiated by reading a previously accepted receipt."""
    await require_schema(db)
    char=await actors(db,user_id)
    prior=await db.scalar(select(receipts.c.payload).where(receipts.c.owner_char_id==char.id,receipts.c.request_id==request_id))
    require(prior is not None,"Подтверждение запроса пока не найдено",404)
    return dict(receipt=dict(prior["result"],replayed=True))

async def command(db,user_id,body):
    char,own=await gate(db,user_id,lock=True,request_id=body.request_id)
    action,item_id=body.action,body.item_id
    require((item_id is not None)==(action not in {"claim","release"}),"Укажи один предмет",422)
    signature={"action":action,"item_id":str(item_id) if item_id else None}
    receipt_key=(receipts.c.owner_char_id==char.id,receipts.c.request_id==body.request_id)
    prior=await db.scalar(select(receipts.c.payload).where(*receipt_key))
    if prior:
        require(prior["signature"]==signature,"Этот номер запроса уже использован")
        return dict(prior["result"],replayed=True)
    require(admission() or action in DRAIN_ACTIONS,"Приём новых вещей закрыт")
    slot=own["slot"] if own else None
    if action=="claim":
        require(own is None,"У тебя уже есть личный сундук")
        used=set((await db.scalars(select(chests.c.slot).where(chests.c.hut_id==char.hut_id))).all())
        free=next((i for i in range(1,SLOTS+1) if i not in used),None)
        require(free is not None,"Все десять сундуков заняты")
        slot=free
        require(near_chest(char,slot),"Подойди к первому свободному сундуку или верстаку")
        await db.execute(insert(chests).values(hut_id=char.hut_id,slot=slot,owner_char_id=char.id))
    else:
        require(own is not None,"Сначала выбери свободный сундук")
        require(near_chest(char,slot),"Подойди к своему сундуку или верстаку")
        loc=(membership.c.hut_id==char.hut_id,membership.c.slot==slot)
        if action=="release":
            require(not await db.scalar(select(func.count()).select_from(membership).where(*loc)),"Сначала забери всё имущество")
            await db.execute(delete(chests).where(chests.c.hut_id==char.hut_id,chests.c.slot==slot,chests.c.owner_char_id==char.id))
        elif action=="deposit":
            require(await db.scalar(select(func.count()).select_from(membership).where(*loc))<CAPACITY,"Сундук заполнен")
            rows=await bag(db,char,lock=True)
            pinned=pins(char)
            i=next((r for r in rows if r.id==item_id and eligible(r,char,pinned)),None)
            require(i is not None,"Вещь недоступна для хранения",404)
            await db.execute(insert(membership).values(item_id=i.id,hut_id=char.hut_id,slot=slot))
        else:
            row=(await db.execute(select(membership).where(*loc,membership.c.item_id==item_id).with_for_update())).mappings().one_or_none()
            require(row is not None,"Вещь недоступна",404)
            if action=="withdraw":
                q=storage612._storage_rows_query(char.hut_id).where(*loc,membership.c.item_id==item_id,Item.owner_char_id==char.id)
                require((await db.execute(q.with_for_update(of=Item))).one_or_none() is not None,"Вещь недоступна")
                items=await bag(db,char,lock=True)
                ok,message=withdrawal_room(items)
                require(ok,message)
                await db.execute(delete(membership).where(*loc,membership.c.item_id==item_id))
            elif action=="hide":
                await db.execute(update(membership).where(*loc,membership.c.item_id==item_id).values(display_position=None))
            elif action=="show":
                if row["display_position"] is None:
                    used=set((await db.scalars(select(membership.c.display_position).where(*loc,membership.c.display_position.is_not(None)))).all())
                    pos=next((i for i in range(1,DISPLAY_CAPACITY+1) if i not in used),None)
                    require(pos is not None,"Пять мест витрины уже заняты")
                    await db.execute(update(membership).where(*loc,membership.c.item_id==item_id).values(display_position=pos))
    result=dict(signature,slot=slot)
    await db.execute(insert(receipts).values(owner_char_id=char.id,request_id=body.request_id,payload={"signature":signature,"result":result}))
    return dict(result,replayed=False)
