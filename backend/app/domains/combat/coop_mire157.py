"""Adapter from a locked, authentic Mire encounter to the duo turn engine."""

from app.domains.world import grave173

from copy import deepcopy

from fastapi import HTTPException

from app.domains.combat import gear_062 as gear, sandbox_061 as combat, supplies_062 as supplies
from app.domains.combat.appearance_120 import combat_appearance
from app.domains.world import hunt087, life153, mire063 as story, ridge067
from app.models.game import Character, CharacterStatus

KEY = "_coopBattle157"
ENCOUNTERS = {"bog_wraith": "backwater", story.BOSS: "sluice"}


def encounter(char, db):
    if char is None or char.status != CharacterStatus.EXPEDITION or char.hp <= 1:
        return None
    from app.domains.combat import coop_leshy179
    if foe := coop_leshy179.encounter(char,db):
        return foe
    raw = char.narrative or {}
    s = raw.get(story.KEY) or {}
    foe = s.get("activeEnemy")
    if (foe not in ENCOUNTERS or s.get("episode") != ENCOUNTERS[foe] or s.get("atHut", True)
            or s.get("status") != "prepare" or s.get("battle") or foe in s.get("defeated", ())
            or grave173.any_away(raw) or hunt087.away(raw) or ridge067.away(raw) or raw.get("edge")
            or story.runtime_mode(s, story.binding_scope(db.get_bind().url)) != "on"):
        return None
    if foe == story.BOSS and (not s.get("discovered") or not story.may_discover(s)
                             or s.get("rewardStatus", "none") != "none"):
        return None
    try:
        life153.ensure_alive(raw)
    except HTTPException:
        return None
    return foe


async def eligible(db, char_id):
    return encounter(await db.get(Character, char_id), db)


async def guard_native(db, char_id):
    from app.domains.combat.coop_battle157 import active

    if await active(db, char_id):
        raise HTTPException(409, "Сначала заверши совместную схватку")


async def reserve(db, char_id, session_id, foe):
    from app.api.mire_063 import gear_rows, owned, require, story_loadout
    from app.domains.combat import coop_leshy179, leshy179
    if foe == leshy179.ID:
        return await coop_leshy179.reserve(db,char_id,session_id)

    char = await db.get(Character, char_id, with_for_update=True)
    require(encounter(char, db) == foe, "Оба героя должны подготовиться к одной и той же схватке")
    raw = dict(char.narrative or {})
    s = raw[story.KEY]
    items = await owned(db, char_id, lock=True)
    kit = story_loadout(char, items, gear160=s.get("gear160") is True)
    native = combat.advance(combat.initial(), "start", kit, foe)
    life153.start_marker(native)
    medicine = next((item for item in items if supplies.candidate(item)
                     and item.template_code in {"field_wrap", "tonic"} and not item.equipped_slot), None)
    med_amount = supplies.CATALOG[medicine.template_code][2] if medicine else 0
    shown = gear.show(kit, native["condition"])
    used_slots = gear_rows(items)
    armor_slots = {piece["slot"] for piece in shown["armor"] if piece["protection"]}
    raw[KEY] = {"id": str(session_id), "revision": s["revision"], "foe": foe,
                "weapon": used_slots.get("weapon"), "armor": [item_id for slot, item_id in used_slots.items()
                                                              if slot in armor_slots],
                "aid": str(medicine.id) if medicine else None, "native": native}
    char.narrative = raw
    return {"id": str(char_id), "name": char.name, "hp": char.hp, "maxHp": char.max_hp,
            "stamina": min(char.stamina, kit["stamina"]), "maxStamina": kit["stamina"],
            "attack": shown["attack"], "armor": shown["defense"], "damageType": shown["damageType"],
            "attackCost": kit["costs"]["attack"], **({"gearKit": kit} if gear.is_versioned(kit) else {}), "aidCharges": int(bool(medicine)), "aidPower": med_amount,
            "art": {**combat_appearance(char), "weapon": shown["weapon"], "armor": shown["armor"],
                    "shield": shown["shield"]}}


async def settle(db, char_id, session_id, state, position, status):
    from app.api.mire_063 import owned, require, settle_combat_result
    from app.domains.combat import coop_leshy179, leshy179
    if state.get("foe") == leshy179.ID:
        return await coop_leshy179.settle(db,char_id,session_id,state,position,status)

    char = await db.get(Character, char_id, with_for_update=True)
    raw = dict(char.narrative or {})
    reservation = raw.get(KEY) or {}
    if reservation.get("id") != str(session_id):
        return
    s = deepcopy(raw.get(story.KEY) or {})
    # A solo command can proceed after a timed-out/disabled reservation. Never
    # overwrite an encounter that has moved on while a cleanup was pending.
    del raw[KEY]
    char.narrative = raw
    if s.get("revision") != reservation["revision"] or s.get("activeEnemy") != reservation["foe"]:
        return
    p = state["heroes"][position]
    if status == "expired" and state.get("round", 0) <= 1 and not (p.get("aidUsed") or p.get("weaponWear")
                                                                  or p.get("armorWear")):
        return
    items = await owned(db, char_id, lock=True)
    by_id = {str(item.id): item for item in items}
    aid_used = int(p.get("aidUsed", 0))
    if aid_used:
        item = by_id.get(reservation["aid"])
        require(aid_used == 1 and item is not None and supplies.candidate(item), "Припас изменился")
        item.quantity -= 1
        if not item.quantity:
            await db.delete(item)
    for ids, key in (([reservation["weapon"]], "weaponWear"), (reservation["armor"], "armorWear")):
        for i in ids:
            row = by_id.get(i)
            if row is not None:
                wear = int(p.get(key, 0))
                row.durability = min(row.durability, (row.max_durability *
                    max(0, gear.condition(row) - wear) + 99) // 100)
    char.hp = max(1, min(char.max_hp, int(p["hp"])))
    char.stamina = max(0, min(char.max_stamina, int(p["stamina"])))
    if status in {"expired", "cancelled"}:
        # A network interruption cannot itself create a defeat, a spark loss,
        # or narrative credit. Only already-resolved supplies/wear persist.
        return
    if p.get("retreated"):
        personal = "retreated"
    elif p.get("defeated") or p.get("down") or status == "defeat":
        personal = "defeat"
    elif status == "victory":
        personal = "victory"
    else:
        personal = "retreated"
    old = reservation["native"]
    nxt = {**old, "status": personal, "hp": char.hp, "stamina": char.stamina,
           "enemyHp": state["enemyHp"], "lastEvent": None}
    s.update(attempt=s["attempt"] + 1, battle=nxt)
    s.pop(life153.RECEIPT, None)
    before = set(s["chronicle"])
    await settle_combat_result(db, char, raw, s, old, nxt, items, joint=True)
    story.remember(s, "chronicle", {"victory": "Победа плечом к плечу.",
        "defeat": "Совместная схватка закончилась поражением.",
        "retreated": "Отступление из совместной схватки."}[personal])
    if p.get("aidUsed"):
        story.remember(s, "chronicle", "В совместной схватке выручил напарника.")
    char.biography_log = [*(char.biography_log or ()), *(
        {"ts": f"mire063:{s['revision'] + 1}", "text": entry}
        for entry in s["chronicle"] if entry not in before)]
    s["revision"] += 1
    char.narrative = {**raw, story.KEY: s}
