"""Private two-person, server-authoritative optional narrative sessions."""
from __future__ import annotations

from app.domains.world import grave173

import asyncio
import json
import logging
import time
import uuid
from datetime import datetime, timezone
from secrets import choice as select_story

from fastapi import HTTPException
from sqlalchemy import select, text

from app.core.config import settings
from app.domains.world import life153, map_presence154
from app.domains.world.coop156_content import fingerprint, pinned_story_0847
from app.models.game import Character, Hut
from app.ws.manager import ws_manager

INVITE_SECONDS = 90
COOLDOWN_SECONDS = 60
LIVE = frozenset({"invited", "active"})
log = logging.getLogger(__name__)


def stories():
    # Keep normal gameplay independent of a not-yet-authorized scenario pack.
    if not settings.enable_coop156:
        return {}
    from app.domains.world.coop156_content import catalogue
    return catalogue()


def current_content(row, catalogue):
    story = catalogue.get(row["story"])
    version = row["state"].get("version")
    if not story or not isinstance(version, str):
        return None
    # Existing exact-version behavior is unchanged. For the known production
    # 0.8.47 fingerprint only, reconstruct the original personal ending text
    # (QA029 adjusted grammatical gender), without modifying the saved state.
    return story if version == fingerprint(story) else pinned_story_0847(story, version)


def clock():
    return int(time.time())


def require(test, detail="Это совместное действие сейчас недоступно"):
    if not test:
        raise HTTPException(409, detail)


async def online(hut_id, char_id):
    return str(char_id) in (await ws_manager.get_online_char_ids(hut_id)) and not ws_manager.away(hut_id, char_id)


async def notify(row):
    # Audiences are exactly the two authenticated characters, not the hut or map.
    await asyncio.gather(*(ws_manager.send_personal(row["hut_id"], char_id, "coop156:update", {})
                           for char_id in (row["a_id"], row["b_id"])))


async def presence_change(db, char_id):
    """Existing socket join/away/leave only, no heartbeat database query."""
    if not stories():
        return
    try:
        row = (await db.execute(text("""
            SELECT s.* FROM public.shron_coop_actor156 a
            JOIN public.shron_coop156 s ON s.id=a.session_id WHERE a.char_id=:actor
        """), {"actor": char_id})).mappings().one_or_none()
        if row and row["expires_at"] > clock():
            partner = row["b_id"] if row["a_id"] == char_id else row["a_id"]
            await ws_manager.send_personal(row["hut_id"], partner, "coop156:update", {})
    except Exception:
        log.exception("Failed to refresh optional cooperative partner presence")


async def member_pair(db, a_id, b_id):
    # Gameplay already locks real character rows. Never lock Hut after these.
    chars = (await db.scalars(select(Character).where(Character.id.in_([a_id, b_id]))
                              .order_by(Character.id).with_for_update()
                              .execution_options(populate_existing=True))).all()
    return {char.id: char for char in chars}


async def eligible(db, a, b, region, *, must_online):
    require(a and b and a.hut_id == b.hut_id and a.onboarding_step >= 5 and b.onboarding_step >= 5,
            "Приглашение недоступно")
    hut = await db.get(Hut, a.hut_id)
    require(hut is not None, "Приглашение недоступно")
    from app.domains.world import ore174,floor176
    butchery_open = await ore174.room_open(db, hut.id) if hut.season_chapter < 2 and any(
        ore174.legacy_right(p.narrative, True, p.onboarding_step) for p in (a,b)) else False
    smeltery_open=await floor176.room_open(db,hut.id) if hut.season_chapter<3 and any(
        floor176.legacy_right(p.narrative,True,p.onboarding_step) for p in (a,b)) else False
    from app.domains.world import fate201
    for p in (a,b):fate201.require_awake251(p)
    for p in (a, b):
        require(not grave173.any_away(p.narrative),"Сначала заверши личное расследование Погоста")
        location, activity, _ = map_presence154.position(p)
        permitted = map_presence154.allowed_locations(p, hut.season_chapter, db.get_bind().url, butchery_open=butchery_open,smeltery_open=smeltery_open)
        require(region == location and region in permitted and activity not in {"combat", "rest", "wounded"}
                and not life153.spirit(p.narrative), "Участники должны быть в одной доступной области и вне боя")
        if must_online:
            require(await online(p.hut_id, p.id), "Участник сейчас недоступен")


async def update(db, row, *, status=None, stage=None, state=None, expires_at=None):
    vals = {"id": row["id"], "status": status or row["status"],
            "stage": row["stage"] if stage is None else stage,
            "state": json.dumps(row["state"] if state is None else state, ensure_ascii=False),
            "expires": row["expires_at"] if expires_at is None else expires_at}
    new = (await db.execute(text("""
        UPDATE public.shron_coop156 SET status=:status, stage=:stage, state=CAST(:state AS jsonb),
            expires_at=:expires WHERE id=:id RETURNING *
    """), vals)).mappings().one()
    if vals["status"] not in LIVE:
        await db.execute(text("DELETE FROM public.shron_coop_actor156 WHERE session_id=:id"), {"id": row["id"]})
    return new


async def actor_live(db, char_id, *, locked=False):
    return (await db.execute(text("""
        SELECT s.* FROM public.shron_coop_actor156 a
        JOIN public.shron_coop156 s ON s.id=a.session_id WHERE a.char_id=:char
    """ + (" FOR UPDATE OF s" if locked else "")), {"char": char_id})).mappings().one_or_none()


async def by_member(db, session_id, char_id, *, locked=False):
    # The existence or stage of sessions outside the pair is not disclosed.
    return (await db.execute(text("""
        SELECT * FROM public.shron_coop156 WHERE id=:id AND (a_id=:char OR b_id=:char)
    """ + (" FOR UPDATE" if locked else "")), {"id": session_id, "char": char_id})).mappings().one_or_none()


async def present(db, char, row, catalogue, *, partner=None):
    location, activity, _ = map_presence154.position(char)
    hut = await db.get(Hut, char.hut_id)
    from app.domains.world import ore174,floor176
    butchery_open = await ore174.room_open(db, hut.id) if (hut and hut.season_chapter < 2
        and ore174.legacy_right(char.narrative, True, char.onboarding_step)) else False
    smeltery_open=await floor176.room_open(db,hut.id) if (hut and hut.season_chapter<3
        and floor176.legacy_right(char.narrative,True,char.onboarding_step)) else False
    allowed = map_presence154.allowed_locations(char, hut.season_chapter, db.get_bind().url,
                 butchery_open=butchery_open,smeltery_open=smeltery_open) if hut else set()
    launchable = (
        location in allowed and activity not in {"combat", "rest", "wounded"}
        and not life153.spirit(char.narrative)
        and any(location in item["regions"] for item in catalogue.values())
    )
    base = {"enabled": True, "session": None, "regions": [location] if launchable else []}
    if not row or not (story := current_content(row, catalogue)) or row["hut_id"] != char.hut_id:
        return base
    role = 0 if row["a_id"] == char.id else 1
    partner_id = row["b_id"] if role == 0 else row["a_id"]
    partner = partner or await db.get(Character, partner_id)
    if not partner or partner.hut_id != char.hut_id or row["region"] not in allowed:
        return base
    allowed_appearance = map_presence154.public_player(partner, (None, None, None))["appearance"]
    public = {
        "id": str(row["id"]), "status": row["status"], "incoming": role == 1, "regionId": row["region"],
        "title": story["title"], "minutes": story["minutes"],
        "stage": row["stage"], "expiresAt": row["expires_at"],
        "partner": {
            "id": str(partner.id), "name": partner.name, "gender": partner.gender.value,
            "online": await online(row["hut_id"], partner.id),
            **({"preset": allowed_appearance["preset"]} if "preset" in allowed_appearance else {}),
        },
    }
    state = row["state"]
    if row["status"] == "active":
        stage = story["stages"][row["stage"]]
        picks, hints = state.get("picks", [None, None]), state.get("hints", [False, False])
        flags = set(state.get("flags", ()))
        echoes = [item["text"] for item in stage.get("echoes", ()) if flags.issuperset(item["requires"])]
        public.update(role=story["roles"][role], description=" ".join((stage["text"], *echoes)), privateText=stage["private"][role],
                      ready=picks[role] is not None, partnerReady=picks[1-role] is not None,
                      choices=stage["choices"][role] if picks[role] is None else [])
    if row["status"] == "finished":
        ending = story["endings"][state["ending"]]
        public["ending"] = {"title": ending["title"], "text": ending["text"]}
        if "results" in state:
            public["ending"]["personal"] = state["results"][role]
        elif "results" in ending:
            public["ending"]["personal"] = ending["results"][role]
    return {**base, "session": public}


async def read(db, char, catalogue):
    now = clock()
    row = await actor_live(db, char.id)
    if row and (row["expires_at"] <= now or not current_content(row, catalogue)):
        row = await actor_live(db, char.id, locked=True)
        if row and (row["expires_at"] <= now or not current_content(row, catalogue)):
            row = await update(db, row, status="expired")
            await db.commit()
            await notify(row)
    if not row:
        # Project only the newest terminal result, even if contemporary
        # invitations were created in the same server second.
        order = ("created_at DESC, creation_order DESC NULLS LAST, id DESC"
                 if settings.enable_chronicle158 else "created_at DESC, id DESC")
        row = (await db.execute(text(f"""
            SELECT * FROM public.shron_coop156 WHERE a_id=:actor OR b_id=:actor
            ORDER BY {order} LIMIT 1
        """), {"actor": char.id})).mappings().one_or_none()
    return await present(db, char, row, catalogue)


async def invite(db, char, target_id, region, catalogue):
    require(target_id != char.id, "Нельзя пригласить себя")
    candidates = [story for story in catalogue.values() if region in story["regions"]]
    require(candidates, "В этой области нет совместной истории")
    members = await member_pair(db, char.id, target_id)
    a, b = members.get(char.id), members.get(target_id)
    await eligible(db, a, b, region, must_online=True)
    from app.domains.combat import coop_battle157
    require(not await coop_battle157.busy(db, a.id) and not await coop_battle157.busy(db, b.id),
            "Участник уже приглашён в совместный бой")
    now = clock()
    bound = (await db.execute(text("""
        SELECT s.* FROM public.shron_coop156 s
        WHERE EXISTS (SELECT 1 FROM public.shron_coop_actor156 a WHERE a.session_id=s.id AND a.char_id IN (:a,:b))
        ORDER BY s.id FOR UPDATE
    """), {"a": a.id, "b": b.id})).mappings().all()
    expired = []
    for row in bound:
        if row["expires_at"] <= now or not current_content(row, catalogue):
            expired.append(await update(db, row, status="expired"))
        else:
            require(False, "У одного из участников уже есть приглашение или совместная история")
    last = await db.scalar(text("SELECT MAX(created_at) FROM public.shron_coop156 WHERE a_id=:a"), {"a": a.id})
    require(last is None or now - last >= COOLDOWN_SECONDS, "Немного подожди перед следующим приглашением")
    story = select_story(candidates)
    params = {"id": uuid.uuid4(), "hut": a.hut_id, "a": a.id, "b": b.id, "story": story["id"],
              "region": region, "now": now, "expires": now + INVITE_SECONDS,
              "state": json.dumps({"version": fingerprint(story)})}
    row = (await db.execute(text("""
        INSERT INTO public.shron_coop156 (id,hut_id,a_id,b_id,story,region,status,created_at,expires_at,state)
        VALUES (:id,:hut,:a,:b,:story,:region,'invited',:now,:expires,CAST(:state AS jsonb)) RETURNING *
    """), params)).mappings().one()
    await db.execute(text("""
        INSERT INTO public.shron_coop_actor156 (char_id,session_id) VALUES (:a,:id),(:b,:id)
    """), params)
    await db.commit()
    for old in expired:
        await notify(old)
    await notify(row)
    return await present(db, a, row, catalogue, partner=b)


async def command(db, char, session_id, stage_no, action, choice, catalogue):
    row = await by_member(db, session_id, char.id)
    require(row is not None)
    members = await member_pair(db, row["a_id"], row["b_id"])
    a, b = members.get(row["a_id"]), members.get(row["b_id"])
    require(a and b and a.hut_id == b.hut_id == row["hut_id"])
    row = await by_member(db, session_id, char.id, locked=True)
    require(row is not None)
    story = current_content(row, catalogue)
    role = 0 if row["a_id"] == char.id else 1
    partner = b if role == 0 else a
    now = clock()
    if row["status"] not in LIVE:
        return await present(db, char, row, catalogue, partner=partner)
    if row["expires_at"] <= now or not story:
        row = await update(db, row, status="expired")
    elif action == "leave":
        row = await update(db, row, status="left")
    elif row["status"] == "invited":
        require(role == 1 and action in {"accept", "decline"})
        if action == "decline":
            row = await update(db, row, status="declined")
        else:
            await eligible(db, a, b, row["region"], must_online=True)
            row = await update(db, row, status="active", expires_at=now + 60 * story["minutes"])
    else:
        if action == "accept" and role == 1:
            return await present(db, char, row, catalogue, partner=partner)
        from app.domains.world import fate201
        fate201.require_awake251(a);fate201.require_awake251(b)
        require(action in {"choose", "hint"} and stage_no <= row["stage"], "Сверь этап совместной истории")
        if stage_no < row["stage"]:
            return await present(db, char, row, catalogue, partner=partner)
        # Rejoining a valid accepted session is supported even if the partner's
        # socket is temporarily away. No choice can finish from a different region.
        await eligible(db, a, b, row["region"], must_online=False)
        stage = story["stages"][row["stage"]]
        state = dict(row["state"])
        picks, hints = list(state.get("picks", [None, None])), list(state.get("hints", [False, False]))
        if action == "hint":
            if hints[role]:
                return await present(db, char, row, catalogue, partner=partner)
            hints[role] = True
            row = await update(db, row, state={**state, "hints": hints})
        else:
            require(choice in {item["id"] for item in stage["choices"][role]}, "Неизвестный вариант")
            if picks[role] is not None:
                require(picks[role] == choice, "Выбор на этом этапе уже сделан")
                return await present(db, char, row, catalogue, partner=partner)
            picks[role] = choice
            if None in picks:
                row = await update(db, row, state={**state, "picks": picks})
            else:
                edge = stage["transitions"]["|".join(picks)]
                flags = set(state.get("flags", ())) | set(edge.get("flags", ()))
                branch = next((v for v in edge.get("variants", ()) if set(v["requires"]) <= flags), edge)
                from app.domains.world import decision_memory196 as memory196, expedition
                region_label = next((r["name"] for r in expedition.regions if r["id"] == row["region"]), None) or {
                    "shelter":"Схрон", "overgrown_edge":"Заросшая опушка", "rotting_marsh":"Гнилая Топь",
                    "burnt_graveyard":"Погост", "ancient_sanctum":"Древнее Капище", "swamp_gate":"Старая гать",
                    "belltower":"Сухой Кряж",
                }.get(row["region"], "Совместное приключение")
                ending = branch.get("ending")
                for index, member in enumerate((a, b)):
                    selected = next(c for c in stage["choices"][index] if c["id"] == picks[index])
                    if ending:
                        end = story["endings"][ending]
                        result = " ".join(filter(None, (end["text"], (end.get("results") or [None, None])[index])))
                        outcome_id = ending
                    else:
                        new_stage = story["stages"][branch["next"]]
                        echoes = [item["text"] for item in new_stage.get("echoes", ()) if flags.issuperset(item["requires"])]
                        result = " ".join((new_stage["text"], *echoes, new_stage["private"][index]))
                        outcome_id = f"stage:{branch['next']}"
                    await memory196.record(db, member, scope="coop156", location_id=row["region"],
                        location_label=region_label, story_id=story["id"], story_label=story["title"],
                        stage_id=str(row["stage"]), stage_label=f"Этап {row['stage']+1}",
                        decision_id=selected["id"], decision_label=selected["label"], result=result,
                        changes=[], source=f"coop156:{row['id']}:{row['stage']}", outcome_id=outcome_id)
                if ending:
                    outcome = story["endings"][ending]
                    results = outcome.get("results")
                    chronicle = outcome.get("chronicle")
                    for index, member in enumerate((a, b)):
                        from app.domains.world import xp203
                        if quality:=xp203.coop_quality(ending):
                            await xp203.award(db,member,"coop",story["id"],quality=quality)
                        if chronicle or results:
                            report = results[index] if results else None
                            entry = " ".join(filter(None, (chronicle or story["title"] + ".", report)))
                            member.biography_log = [*(member.biography_log or ()), {
                                "ts": datetime.fromtimestamp(now, timezone.utc).isoformat(), "text": entry,
                            }]
                    from app.domains.world import chronicle158
                    pair = ":".join(sorted((str(a.id), str(b.id))))
                    await chronicle158.record(db, "adventure", [a, b], f"adventure:{pair}:{row['story']}")
                    row = await update(db, row, status="finished", state={
                        "version": state["version"], "flags": sorted(flags), "ending": ending,
                        **({"results": results} if results else {}),
                    })
                else:
                    row = await update(db, row, stage=branch["next"], state={"version": state["version"], "flags": sorted(flags)})
    await db.commit()
    await notify(row)
    return await present(db, char, row, catalogue, partner=partner)
