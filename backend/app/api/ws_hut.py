from __future__ import annotations
import uuid
import json
import asyncio
import time
from app.api.talk import history_payload
from app.models.game import Hut
from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from sqlalchemy import select,text
from app.core.config import settings
from app.core import campaign228
from app.core.database import AsyncSessionLocal
from app.domains.combat import coop_battle157
from app.domains.auth.telegram import decode_session_token, validate_owner_session
from app.domains.hut.service import HutService
from app.domains.world import coop156, map_presence154
from app.models.game import Character
from app.ws.manager import ws_manager
router = APIRouter(tags=["websocket"])
@router.websocket("/ws/hut/{requested_hut_id}")
async def hut_websocket_endpoint(
    websocket: WebSocket,
    requested_hut_id: uuid.UUID,
) -> None:
    protocols = websocket.scope.get("subprotocols", [])
    if len(protocols) != 2 or protocols[0] != "shron":
        await websocket.close(code=4401)
        return
    try:
        claims = decode_session_token(protocols[1])
        user_id = uuid.UUID(str(claims["sub"]))
    except (HTTPException, KeyError, TypeError, ValueError):
        await websocket.close(code=4401)
        return
    async with AsyncSessionLocal() as db:
        try:
            await validate_owner_session(db,claims,lock=False)
            char = (await db.execute(select(Character).where(Character.user_id == user_id))).scalar_one_or_none()
        except HTTPException:
            await websocket.close(code=4401)
            return
        if char is None:
            await websocket.close(code=4404)
            return
        if char.hut_id != requested_hut_id:
            await websocket.close(code=4403)
            return
        hut_id = char.hut_id
        char_id = char.id
    active_sid = await ws_manager.connect(hut_id, char_id, websocket)
    last_map_request = 0.0

    async def publish_map(*, force=False, only=False):
        async with AsyncSessionLocal() as db:
            await map_presence154.try_publish(
                db, hut_id, force_char=char_id if force else None,
                session_id=active_sid if force else None, only_recipient=only,
            )

    async def refresh_needs():
        from app.domains.hut import needs170
        if not needs170.enabled():
            return
        async with AsyncSessionLocal() as db:
            house = await db.get(Hut,hut_id,with_for_update=True)
            if house and await needs170.advance(db,house,needs170.now()):
                await db.commit()
                await needs170.broadcast(hut_id)

    async def publish_coop_presence():
        if coop156.stories():
            async with AsyncSessionLocal() as db:
                await coop156.presence_change(db, char_id)
        if settings.enable_coop157:
            async with AsyncSessionLocal() as db:
                await coop_battle157.presence_change(db, char_id)

    try:
        await refresh_needs()
        online_ids = await ws_manager.get_online_char_ids(hut_id)
        async with AsyncSessionLocal() as db:
            snapshot = await HutService.build_snapshot(db=db, user_id=user_id, online_ids=online_ids)
            letters = history_payload(await db.get(Hut, hut_id))
            # The snapshot already contains the same public resident projection.
            me_public = next((r for r in snapshot["residents"] if r["id"] == str(char_id)), None)
        await ws_manager.send_personal(hut_id, char_id, "HUT_SNAPSHOT", snapshot, session_id=active_sid)
        await ws_manager.send_personal(hut_id, char_id, "LETTERS", letters, session_id=active_sid)
        if me_public is not None and str(char_id) in await ws_manager.get_online_char_ids(hut_id):
            await ws_manager.broadcast_hut(hut_id, "PLAYER_JOINED", me_public, exclude_char_id=char_id)
        await publish_map(force=True)
        await publish_coop_presence()
        while True:
            event = await asyncio.wait_for(websocket.receive(), timeout=40)
            if event["type"] == "websocket.disconnect":
                break
            raw = event.get("text") or ""
            if len(raw)>256 or time.time() >= claims["exp"]:
                await websocket.close(code=4401)
                break
            if campaign228.configured() or claims.get("tg") == settings.owner_reset211a_telegram_id:
                async with AsyncSessionLocal() as db:
                    try:
                        if campaign228.configured():
                            await db.execute(text("SELECT 1"))  # every PING checks active marker, even non-owner
                        await validate_owner_session(db,claims,lock=False)
                    except HTTPException:
                        await websocket.close(code=4401)
                        break
            msg = json.loads(raw)
            msg_type = msg.get("type") if isinstance(msg, dict) else None
            if msg_type == "PING":
                hidden = msg.get("hidden") is True
                changed = ws_manager.visibility(hut_id, char_id, active_sid, hidden)
                if changed:
                    await ws_manager.broadcast_hut(hut_id,"PRESENCE",{
                        "id":str(char_id),"away":ws_manager.away(hut_id,char_id)
                    },exclude_char_id=char_id)
                await ws_manager.send_personal(hut_id, char_id, "PONG", {}, session_id=active_sid)
                stamp = time.monotonic()
                force = not hidden and msg.get("map") is True and stamp - last_map_request >= 1
                if force:
                    last_map_request = stamp
                if changed or force:
                    await publish_map(force=force, only=not changed)
                if changed:
                    if not hidden:
                        await refresh_needs()
                    await publish_coop_presence()
    except HTTPException:
        try:
            await websocket.close(code=4401)
        except RuntimeError:
            pass
    except (TimeoutError, ValueError, KeyError):
        try:
            await websocket.close(code=4408)
        except RuntimeError:
            pass
    except WebSocketDisconnect:
        pass
    finally:
        count = len(await ws_manager.get_online_char_ids(hut_id))
        was_away = ws_manager.away(hut_id, char_id)
        await ws_manager.close_session(hut_id, char_id, active_sid)
        if count != len(await ws_manager.get_online_char_ids(hut_id)) or was_away != ws_manager.away(hut_id, char_id):
            try:
                await publish_map()
                await publish_coop_presence()
            except HTTPException:
                # A cutover/maintenance transaction closed the database fence.
                # Do not recreate any world state from an old disconnected tab.
                pass
