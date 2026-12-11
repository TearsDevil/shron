from __future__ import annotations
import uuid
from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from sqlalchemy import select
from app.core.database import AsyncSessionLocal
from app.domains.auth.telegram import decode_session_token
from app.domains.hut.service import HutService, serialize_character_public
from app.models.game import Character
from app.ws.manager import ws_manager
router = APIRouter(tags=["websocket"])
@router.websocket("/ws/hut")
async def hut_websocket_endpoint(
    websocket: WebSocket,
    token: str = "",
    session_id: str | None = None,
) -> None:
    try:
        claims = decode_session_token(token)
        user_id = uuid.UUID(str(claims["sub"]))
    except HTTPException:
        await websocket.close(code=4401)
        return
    async with AsyncSessionLocal() as db:
        char = (await db.execute(select(Character).where(Character.user_id == user_id))).scalar_one_or_none()
        if char is None:
            await websocket.close(code=4404)
            return
        hut_id = char.hut_id
        char_id = char.id
    active_sid = await ws_manager.connect(hut_id, char_id, websocket, session_id=session_id)
    online_ids = await ws_manager.get_online_char_ids(hut_id)
    async with AsyncSessionLocal() as db:
        snapshot = await HutService.build_snapshot(db=db, user_id=user_id, online_ids=online_ids)
        me_public = serialize_character_public(
            (await db.execute(select(Character).where(Character.id == char_id))).scalar_one(),
            online_ids,
        )
    await ws_manager.send_personal(hut_id, char_id, "HUT_SNAPSHOT", snapshot, session_id=active_sid)
    await ws_manager.broadcast_hut(hut_id, "PLAYER_JOINED", me_public, exclude_char_id=char_id)
    try:
        while True:
            msg = await websocket.receive_json()
            ws_manager.touch(hut_id, char_id, active_sid)
            msg_type = str(msg.get("type") or "")
            if msg_type == "PING":
                await ws_manager.send_personal(hut_id, char_id, "PONG", {"ts": active_sid}, session_id=active_sid)
            elif msg_type == "MOVE":
                payload = msg.get("payload") or msg
                room_code = str(payload.get("room_location") or "izba")
                pos_x = float(payload.get("pos_x") or 0.45)
                pos_y = float(payload.get("pos_y") or 0.65)
                async with AsyncSessionLocal() as db:
                    c = (await db.execute(select(Character).where(Character.id == char_id).with_for_update())).scalar_one()
                    c.room_location = room_code
                    c.pos_x = max(0.05, min(0.95, pos_x))
                    c.pos_y = max(0.15, min(0.92, pos_y))
                    await db.commit()
                    await db.refresh(c)
                    cur_online = await ws_manager.get_online_char_ids(hut_id)
                    pub = serialize_character_public(c, cur_online)
                move_payload = {
                    "char_id": str(char_id),
                    "room_location": pub["room_location"],
                    "pos_x": pub["pos_x"],
                    "pos_y": pub["pos_y"],
                    "resident": pub,
                }
                await ws_manager.send_personal(hut_id, char_id, "MOVE_CONFIRMED", move_payload, session_id=active_sid)
                await ws_manager.broadcast_hut(hut_id, "PLAYER_MOVED", move_payload, exclude_char_id=char_id)
    except WebSocketDisconnect:
        went_offline = await ws_manager.disconnect(hut_id, char_id, active_sid)
        if went_offline:
            await ws_manager.broadcast_hut(
                hut_id,
                "PLAYER_OFFLINE",
                {"char_id": str(char_id)},
                exclude_char_id=char_id,
            )
