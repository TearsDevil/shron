from __future__ import annotations

import logging
from collections import defaultdict
from typing import Any
import uuid

from fastapi import WebSocket

logger = logging.getLogger("skhron.ws")


class HutConnectionManager:
    def __init__(self) -> None:
        self._rooms: dict[uuid.UUID, dict[uuid.UUID, set[WebSocket]]] = defaultdict(lambda: defaultdict(set))

    async def connect(self, hut_id: uuid.UUID, char_id: uuid.UUID, websocket: WebSocket) -> None:
        await websocket.accept()
        self._rooms[hut_id][char_id].add(websocket)

    def disconnect(self, hut_id: uuid.UUID, char_id: uuid.UUID, websocket: WebSocket) -> None:
        sockets = self._rooms.get(hut_id, {}).get(char_id)
        if sockets:
            sockets.discard(websocket)
            if not sockets:
                self._rooms[hut_id].pop(char_id, None)
            if not self._rooms[hut_id]:
                self._rooms.pop(hut_id, None)

    def online_character_ids(self, hut_id: uuid.UUID) -> set[uuid.UUID]:
        return set(self._rooms.get(hut_id, {}).keys())

    async def broadcast_to_hut(self, hut_id: uuid.UUID, payload: dict[str, Any]) -> None:
        room_map = self._rooms.get(hut_id)
        if not room_map:
            return
        stale: list[tuple[uuid.UUID, WebSocket]] = []
        for char_id, sockets in room_map.items():
            for ws in sockets:
                try:
                    await ws.send_json(payload)
                except Exception:
                    stale.append((char_id, ws))
        for char_id, ws in stale:
            self.disconnect(hut_id, char_id, ws)


hut_ws_manager = HutConnectionManager()
