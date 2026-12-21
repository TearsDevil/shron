from __future__ import annotations
import uuid
import json
import asyncio
import time
from app.api.talk import history
from app.models.game import Hut
from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from sqlalchemy import select
from app.core.database import AsyncSessionLocal
from app.domains.auth.telegram import decode_session_token
from app.domains.hut.service import HutService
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
        char = (await db.execute(select(Character).where(Character.user_id == user_id))).scalar_one_or_none()
        if char is None:
            await websocket.close(code=4404)
            return
        if char.hut_id != requested_hut_id:
            await websocket.close(code=4403)
            return
        hut_id = char.hut_id
        char_id = char.id
    active_sid = await ws_manager.connect(hut_id, char_id, websocket)
    try:
        online_ids = await ws_manager.get_online_char_ids(hut_id)
        async with AsyncSessionLocal() as db:
            snapshot = await HutService.build_snapshot(db=db, user_id=user_id, online_ids=online_ids)
            lines = history(await db.get(Hut, hut_id))
            # The snapshot already contains the same public resident projection.
            me_public = next((r for r in snapshot["residents"] if r["id"] == str(char_id)), None)
        await ws_manager.send_personal(hut_id, char_id, "HUT_SNAPSHOT", snapshot, session_id=active_sid)
        await ws_manager.send_personal(hut_id, char_id, "LETTERS", {"lines":lines}, session_id=active_sid)
        if me_public is not None and str(char_id) in await ws_manager.get_online_char_ids(hut_id):
            await ws_manager.broadcast_hut(hut_id, "PLAYER_JOINED", me_public, exclude_char_id=char_id)
        while True:
            event = await asyncio.wait_for(websocket.receive(), timeout=40)
            if event["type"] == "websocket.disconnect":
                break
            raw = event.get("text") or ""
            if len(raw)>256 or time.time() >= claims["exp"]:
                await websocket.close(code=4401)
                break
            msg = json.loads(raw)
            msg_type = msg.get("type") if isinstance(msg, dict) else None
            if msg_type == "PING":
                if ws_manager.visibility(hut_id, char_id, active_sid, msg.get("hidden") is True):
                    await ws_manager.broadcast_hut(hut_id,"PRESENCE",{
                        "id":str(char_id),"away":ws_manager.away(hut_id,char_id)
                    },exclude_char_id=char_id)
                await ws_manager.send_personal(hut_id, char_id, "PONG", {}, session_id=active_sid)
    except (TimeoutError, ValueError, KeyError):
        try:
            await websocket.close(code=4408)
        except RuntimeError:
            pass
    except WebSocketDisconnect:
        pass
    finally:
        await ws_manager.close_session(hut_id, char_id, active_sid)
