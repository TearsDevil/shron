"""Server-owned two-player combat sessions. Only member snapshots leave this module."""
from __future__ import annotations

import asyncio
import json
import uuid

from sqlalchemy import select, text

from app.core.config import settings
from app.domains.world import coop156
from app.models.game import Character, Hut, Item
from app.domains.combat import leshy179 as leshy
from app.ws.manager import ws_manager

LIVE = {"invited", "active"}
INVITE_SECONDS, ROUND_SECONDS, COOLDOWN_SECONDS = 60, 28, 45
NAMES = {"bog_wraith": "Болотник", "story_gatekeeper": "Гатейник", leshy.ID: leshy.NAME}
DISABLED = {"enabled": False, "session": None, "peers": []}
require = coop156.require

def clock():
    return coop156.clock()

async def execute(db, sql, **params):
    return await db.execute(text(sql), params)

async def by_member(db, session_id, char_id, lock=False):
    return (await execute(db, """
        SELECT * FROM public.shron_coop_battle157
        WHERE id=:id AND (a_id=:actor OR b_id=:actor)
    """ + (" FOR UPDATE" if lock else ""), id=session_id, actor=char_id)).mappings().one_or_none()

async def actor_live(db, char_id):
    return (await execute(db, """
        SELECT s.* FROM public.shron_coop_battle_actor157 a
        JOIN public.shron_coop_battle157 s ON s.id=a.session_id WHERE a.char_id=:actor
    """, actor=char_id)).mappings().one_or_none()

async def active(db, char_id):
    if not settings.enable_coop157:
        return False
    row = await actor_live(db, char_id)
    return bool(row and row["status"] == "active" and row["expires_at"] > clock())

async def busy(db, char_id, *, include_expired=False):
    if not settings.enable_coop157:
        return False
    row = await actor_live(db, char_id)
    return bool(row and (include_expired or row["expires_at"] > clock()))

async def notify(row):
    await asyncio.gather(*(ws_manager.send_personal(row["hut_id"], char_id, "coop157:update", {})
                           for char_id in (row["a_id"], row["b_id"])))

async def presence_change(db, char_id):
    if row := await actor_live(db, char_id):
        partner = row["b_id"] if row["a_id"] == char_id else row["a_id"]
        await ws_manager.send_personal(row["hut_id"], partner, "coop157:update", {})

async def update(db, row, status, data, round_no, deadline):
    new = (await execute(db, """
        UPDATE public.shron_coop_battle157
        SET status=:status,state=CAST(:data AS jsonb), round_no=:round, expires_at=:expires
        WHERE id=:id RETURNING *
    """, id=row["id"], status=status, data=json.dumps(data, ensure_ascii=False),
        round=round_no, expires=deadline)).mappings().one()
    if status not in LIVE:
        await execute(db, "DELETE FROM public.shron_coop_battle_actor157 WHERE session_id=:id", id=row["id"])
    return new

async def finish(db, row, status, data, round_no):
    from app.domains.combat import coop_mire157
    if row["status"] == "active":
        for position, char_id in enumerate((row["a_id"], row["b_id"])):
            await coop_mire157.settle(db, char_id, row["id"], data["battle"], position, status)
    return await update(db, row, status, data, round_no, clock())

def disabled_leshy(row):
    from app.domains.world import leshy179 as chapter
    return row["foe"]==leshy.ID and (not settings.enable_coop157 or not chapter.enabled())


async def lock_hut(db,row):
    # Leshy's settlement can deliver bag materials / record actual death;
    # acquire its existing household FK lock before the ordered character
    # pair, exactly matching other chapter transitions.
    if row["foe"]==leshy.ID:
        await db.get(Hut,row["hut_id"],with_for_update=True)


async def after_finish(db,row):
    if row["foe"]==leshy.ID and row["status"] not in LIVE:
        from app.domains.hut.service import publish_resident
        for cid in (row["a_id"],row["b_id"]):
            if char:=await db.get(Character,cid):
                await publish_resident(db,char)


async def expire(db, char_id):
    if not settings.enable_coop157:
        # Flag-off may have a pinned VIII reservation from an earlier process.
        # Do not query optional legacy tables for every old player's request.
        char=await db.get(Character,char_id)
        if not char or ((char.narrative or {}).get("_coopBattle157") or {}).get("foe")!=leshy.ID:
            return None
    row = await actor_live(db, char_id)
    if row and (row["expires_at"] <= clock() or disabled_leshy(row)):
        await lock_hut(db,row)
        await coop156.member_pair(db, row["a_id"], row["b_id"])
        row = await by_member(db, row["id"], char_id, lock=True)
        if row and row["status"] in LIVE and (row["expires_at"] <= clock() or disabled_leshy(row)):
            row = await finish(db, row, "cancelled" if disabled_leshy(row) else "expired", row["state"], row["round_no"])
            await db.commit()
            await notify(row)
            await after_finish(db,row)
            return row
        await db.rollback()
    return None

async def peers(db, char):
    from app.domains.combat import coop_mire157
    own = await coop_mire157.eligible(db, char.id)
    if own not in NAMES:
        return []
    ids = await ws_manager.get_online_char_ids(char.hut_id)
    ids = [uuid.UUID(str(i)) for i in ids if str(i) != str(char.id)][:32]
    if not ids:
        return []
    chars = (await db.scalars(select(Character).where(Character.hut_id == char.hut_id,
                                                   Character.id.in_(ids)))).all()
    return [{"id": str(other.id), "name": other.name} for other in chars
            if await coop156.online(other.hut_id, other.id)
            and not await busy(db, other.id)
            and await coop_mire157.eligible(db, other.id) == own]

def leshy_render_kit179d(actor, visual_items=()):
    """Read-only gear shown at the confirmed turn, never entry wear as current.

    Old/non-versioned checkpoints cannot attest current condition. Return no
    fitted props in that case; the existing entry art is still the identity
    and separately labelled kit. Do not persist this derived view.
    """
    from app.domains.combat import duo157, gear_062
    from app.domains.combat.appearance_120 import visual_accessories179d
    snapshot = duo157.equipment_condition(actor)
    if snapshot is None:
        return None
    shown = gear_062.show(actor["gearKit"], snapshot, boss166=True)
    from app.domains.world.visual182 import rare_overlay_armor187
    from app.domains.world.visual189 import project_prop189
    return {"weapon": project_prop189(shown["weapon"], visual_items, "MAIN_HAND", require_name=True),
            "shield": project_prop189(shown["shield"], visual_items, "OFF_HAND", require_name=True)} | {
        "armor": rare_overlay_armor187(shown["armor"], visual_items),
        "visualAccessories": visual_accessories179d(visual_items)
    }


async def present(db, char, row, *, include_peers=False):
    from app.domains.combat import duo157, fate202_duo_magic as magic
    envelope = {"enabled": True, "session": None, "peers": []}
    if row is None:
        if include_peers:
            envelope["peers"] = await peers(db, char)
        return envelope
    idx = int(char.id == row["b_id"])
    both = (row["a_id"], row["b_id"])
    data = row["state"]
    battle = data.get("battle", {})
    actors = battle.get("heroes", data.get("preview", []))
    # Current visual-only gear is never persisted in the reserved combat
    # loadout. Restrict the read to these two authenticated session members,
    # their shared hut and the supported accessory slots. Include conflicting
    # rows so ambiguous old equipment fails closed.
    visual_by_owner = {}
    if any(a.get("gearKit") for a in actors):
        from app.domains.combat.appearance_120 import VISUAL_ACCESSORIES179D, VISUAL_ACCESSORIES181
        slots = set(VISUAL_ACCESSORIES179D) | {spec[0] for spec in VISUAL_ACCESSORIES181.values()} | {"BODY", "BOOTS", "FEET"}
        rows = (await db.scalars(select(Item).where(
            Item.owner_char_id.in_(both), Item.hut_id == row["hut_id"],
            Item.equipped_slot.in_(tuple(sorted(slots))), Item.quantity > 0
        ))).all()
        for item in rows:
            visual_by_owner.setdefault(item.owner_char_id, []).append(item)
    heroes = []
    for i, a in enumerate(actors):
        public = {key: a[key] for key in ("name", "hp", "maxHp", "stamina", "maxStamina",
                    "down", "defeated", "retreated", "art") if key in a}
        if row["foe"]==leshy.ID and "rooted" in a:
            public.update(rooted=bool(a["rooted"]),opening=bool(a.get("opening")))
        if a.get("gearKit"):
            public["renderKit"] = leshy_render_kit179d(a, visual_by_owner.get(both[i], ()))
        heroes.append({"id": str(both[i]), **public})
    events = [{k: e[k] for k in ("type", "actor", "target", "value", "action", "source",
                  "amount", "hp", "phase", "splash") if k in e} for e in battle.get("events", [])[-20:]]
    pending = data.get("pending", [None, None])
    allowed,q=await magic.available(db,char,battle,idx) if row["status"]=="active" and pending[idx] is None else ([],None)
    envelope["session"] = {
        "id": str(row["id"]), "status": row["status"], "round": row["round_no"],
        "foe": row["foe"], "name": NAMES[row["foe"]], "heroIndex": idx, "heroes": heroes,
        "enemyHp": battle.get("enemyHp", 0), "enemyMaxHp": battle.get("enemyMaxHp", 0),
        "phase": battle.get("phase", 1), "intent": battle.get("intent", ""),
        "role": ("sender", "recipient")[idx], "ownReady": pending[idx] is not None,
        "partnerOnline": await coop156.online(row["hut_id"], both[1 - idx]),
        "canAct":allowed,
        "events": events, "deadline": row["expires_at"],
    }
    if battle.get("balance159") == 1:
        envelope["session"]["balance159"] = 1
        envelope["session"]["tacticalHint"] = duo157.tactical_hint(battle, idx)
    if battle.get("foe") == leshy.ID:
        envelope["session"].update(
            phaseLabel=leshy.PHASES[battle["phase"]-1][0],
            intentLabel=leshy.INTENTS[battle["intent"]][0],
            barkDamaged=battle["phase"]==3,teamOpening=bool(battle.get("teamOpening")),
            tacticalHint=duo157.tactical_hint(battle,idx))
    if battle.get("foe")==leshy.ID or battle.get("balance159") == 1 or ("heroes" in battle and duo157.equipment_condition(battle["heroes"][idx]) is not None):
        envelope["session"]["costs"] = {a: duo157.action_cost(magic.effective(char,battle,idx), idx, a) for a in duo157.action_ids(battle)}
    if q:
        from app.domains.combat.fate201_magic import cost_label
        envelope["session"]["magicOffer"]={"label":cost_label(q[1],q[3]),"cost":q[4]}
        if magic.passive(q,battle,q[2]):
            envelope["session"]["magicOffer"]["passiveAction"]=q[2]
            envelope["session"].setdefault("costs",{})[q[2]]=q[4]
        envelope["session"].setdefault("costs",{})["incantation"]=q[4]
    own=(battle.get("magicReceipts201") or [None,None])[idx]
    if own:envelope["session"]["magicReceipt201"]=own
    return envelope

async def read(db, char):
    char_id = char.id
    expired = await expire(db, char_id)
    char = await db.get(Character, char_id)
    row = await actor_live(db, char_id) or expired
    if row is None:
        row = (await execute(db, """
            SELECT * FROM public.shron_coop_battle157
            WHERE (a_id=:actor OR b_id=:actor) AND expires_at>=:recent
            ORDER BY created_at DESC LIMIT 1
        """, actor=char_id, recent=clock() - 120)).mappings().one_or_none()
    out = await present(db, char, row, include_peers=True)
    if row is not None and row["status"] not in LIVE:
        out["peers"] = await peers(db, char)
    return out

async def eligible_pair(db, members, a_id, b_id):
    from app.domains.combat import coop_mire157
    a, b = members.get(a_id), members.get(b_id)
    require(a and b and a.hut_id == b.hut_id, "Напарник недоступен")
    from app.domains.world import fate201
    fate201.require_awake251(a);fate201.require_awake251(b)
    require(await coop156.online(a.hut_id, a.id) and await coop156.online(b.hut_id, b.id),
            "Напарник недоступен")
    foe = await coop_mire157.eligible(db, a.id)
    require(foe in NAMES and foe == await coop_mire157.eligible(db, b.id),
            "Оба героя должны подготовиться к одной и той же схватке")
    if coop156.stories():
        for cid in (a_id, b_id):
            other = await coop156.actor_live(db, cid)
            require(not other or other["expires_at"] <= clock(), "Совместная история ещё идёт")
    return a, b, foe

async def invite(db, char, target_id):
    a_id = char.id
    require(target_id != a_id)
    # Expire only with the full ordered pair locked, before locking the new pair.
    for cid in (a_id, target_id):
        await expire(db, cid)
    # Candidate VIII uses the same lock order as its native story. Old
    # Mire invitations retain their existing behaviour.
    if ((char.narrative or {}).get("leshy179") or {}).get("step")=="challenge":
        await db.get(Hut,char.hut_id,with_for_update=True)
    members = await coop156.member_pair(db, a_id, target_id)
    a, b, foe = await eligible_pair(db, members, a_id, target_id)
    require(not await busy(db, a_id, include_expired=True)
            and not await busy(db, target_id, include_expired=True), "Участник уже занят")
    last = (await execute(db, "SELECT MAX(created_at) FROM public.shron_coop_battle157 WHERE a_id=:actor",
                          actor=a_id)).scalar_one()
    now = clock()
    require(last is None or now - last >= COOLDOWN_SECONDS, "Подожди перед следующим приглашением")
    sid = uuid.uuid4()
    data = json.dumps({"preview": [{"name": p.name} for p in (a, b)]}, ensure_ascii=False)
    row = (await execute(db, """
        INSERT INTO public.shron_coop_battle157
        (id,hut_id,a_id,b_id,foe,status,created_at,expires_at,state)
        VALUES (:id,:hut,:a,:b,:foe,'invited',:now,:expires,CAST(:data AS jsonb)) RETURNING *
    """, id=sid, hut=a.hut_id, a=a_id, b=target_id, foe=foe,
         now=now, expires=now + INVITE_SECONDS, data=data)).mappings().one()
    await execute(db, "INSERT INTO public.shron_coop_battle_actor157 (char_id,session_id) VALUES (:a,:id),(:b,:id)",
                  a=a_id, b=target_id, id=sid)
    out = await present(db, a, row)
    await db.commit()
    await notify(row)
    await after_finish(db,row)
    return out

async def command(db, char, sid, round_no, action):
    from app.domains.combat import coop_mire157, duo157, fate202_duo_magic as magic
    from app.domains.world import chronicle158
    cid = char.id
    initial = await by_member(db, sid, cid)
    require(initial is not None, "Схватка недоступна")
    ids = initial["a_id"], initial["b_id"]
    await lock_hut(db,initial)
    members = await coop156.member_pair(db, *ids)
    row = await by_member(db, sid, cid, lock=True)
    require(row is not None and cid in members, "Схватка недоступна")
    char = members[cid]
    idx = ids.index(cid)
    status, data, current = row["status"], row["state"], row["round_no"]
    if status not in LIVE or round_no < current:
        return await present(db, char, row)
    require(round_no == current, "Ход ещё не наступил")
    if disabled_leshy(row):
        row = await finish(db,row,"cancelled",data,current)
    elif row["expires_at"] <= clock():
        row = await finish(db, row, "expired", data, current)
    elif status == "invited":
        if action in ("decline", "cancel"):
            require((idx,action) in ((0,"cancel"), (1,"decline")))
            row = await finish(db, row, "cancelled" if idx == 0 else "declined", data, current)
        else:
            require(action == "accept" and idx == 1)
            _, _, foe = await eligible_pair(db, members, *ids)
            require(foe == row["foe"], "Схватка изменилась")
            heroes = [await coop_mire157.reserve(db, p, sid, foe) for p in ids]
            data = {"battle": duo157.initial(foe, heroes, balance159=settings.enable_duo_balance159,
                      **({"seed":sid.int % 12} if foe==leshy.ID else {})), "pending": [None, None]}
            from app.domains.combat import coop_leshy179
            key=coop_leshy179.KEY if foe==leshy.ID else coop_mire157.KEY
            magic.pin(data["battle"], [((members[p].narrative or {}).get(key) or {}).get("weapon") for p in ids])
            row = await update(db, row, "active", data, 1, clock() + ROUND_SECONDS)
    else:
        from app.domains.world import fate201
        for member in members.values():fate201.require_awake251(member)
        pending, battle = data["pending"], data["battle"]
        if pending[idx] is not None:
            require(pending[idx] == action, "Действие уже выбрано")
            return await present(db, char, row)
        allowed,_=await magic.available(db,char,battle,idx)
        require(action in allowed, "Действие недоступно")
        pending[idx] = action
        if all(pending[pos] is not None or not duo157.available(battle, pos)
               for pos in range(2)):
            battle = await magic.resolve(db,[members[p] for p in ids],battle,pending)
            for event in battle["events"]:
                if event["type"] == "rescue":
                    actor, target = event["actor"], event["target"]
                    from app.domains.world import xp203
                    await xp203.award(db,members[ids[actor]],"rescue","duo:"+row["foe"])
                    await chronicle158.record(db, "rescue", [members[ids[actor]], members[ids[target]]],
                                              f"rescue:{sid}:{current}:{actor}", landmark="rescue")
            data = {"battle": battle, "pending": [None, None]}
            status = battle["status"]
            if status == "active":
                row = await update(db, row, status, data, current + 1, clock() + ROUND_SECONDS)
            else:
                require(status in ("victory", "defeat", "retreated"), "Неизвестный исход")
                row = await finish(db, row, status, data, current + 1)
                if status == "victory":
                    victors = [members[ids[i]] for i, h in enumerate(battle["heroes"])
                               if not (h.get("retreated") or h.get("defeated") or h.get("down"))]
                    if len(victors) == 2:
                        await chronicle158.record(db, "victory", victors, f"victory:{sid}")
                    if row["foe"] == "story_gatekeeper" and victors:
                        await chronicle158.record(db, "boss", victors, f"boss:duo:{sid}",
                                                  landmark=f"boss:{row['foe']}")
        else:
            row = await update(db, row, status, data, current, row["expires_at"])
    out = await present(db, char, row)
    await db.commit()
    await notify(row)
    await after_finish(db,row)
    return out


async def evacuate_leshy(db):
    """Drain VIII shared sessions safely when the release gate is disabled.

    Called before native character evacuation. Existing historical raid and
    Mire sessions are invisible to this function.
    """
    from app.domains.world import leshy179 as chapter
    if settings.enable_coop157 and chapter.enabled():
        return 0
    if not await db.scalar(text("SELECT to_regclass('public.shron_coop_battle157')")):
        return 0
    rows=(await execute(db,"""
        SELECT id,hut_id,a_id,b_id,foe FROM public.shron_coop_battle157
        WHERE foe=:foe AND status IN ('invited','active') ORDER BY hut_id,id
    """,foe=leshy.ID)).mappings().all()
    n=0
    for initial in rows:
        await lock_hut(db,initial)
        await coop156.member_pair(db,initial["a_id"],initial["b_id"])
        row=await by_member(db,initial["id"],initial["a_id"],lock=True)
        if row is not None and row["foe"]==leshy.ID and row["status"] in LIVE:
            done=await finish(db,row,"cancelled",row["state"],row["round_no"])
            await db.commit()
            await notify(done)
            await after_finish(db,done)
            n+=1
        else:
            await db.rollback()
    return n
