from __future__ import annotations
import asyncio
import logging
import uuid
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any
from fastapi import WebSocket
logger = logging.getLogger("skhron.ws")
@dataclass
class SocketSessionEntry:
    session_id: str
    hut_id: uuid.UUID
    char_id: uuid.UUID
    websocket: WebSocket
    away: bool = False
    send_lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    map_players: list[dict[str, Any]] | None = None
class HutConnectionManager:
    """
    Управляет каналами ws:hut:{hut_id} для живой синхронизации до 10 игроков в избе,
    поддерживая несколько вкладок одного игрока и отслеживая реальный онлайн.
    """
    def __init__(self) -> None:
        self._sessions: dict[str, dict[str, dict[str, SocketSessionEntry]]] = defaultdict(
            lambda: defaultdict(dict)
        )
    async def connect(
        self,
        hut_id: uuid.UUID,
        char_id: uuid.UUID,
        websocket: WebSocket,
        session_id: str | None = None,
    ) -> str:
        await websocket.accept(subprotocol="shron")
        hut_key = str(hut_id)
        char_key = str(char_id)
        sid = session_id or uuid.uuid4().hex
        self._sessions[hut_key][char_key][sid] = SocketSessionEntry(
            session_id=sid,
            hut_id=hut_id,
            char_id=char_id,
            websocket=websocket,
        )
        logger.info("WS подключен: hut=%s char=%s sid=%s", hut_key, char_key, sid)
        return sid
    def away(self, hut_id, char_id):
        tabs = self._sessions.get(str(hut_id), {}).get(str(char_id), {})
        return bool(tabs) and all(t.away for t in tabs.values())

    def visibility(self, hut_id, char_id, sid, hidden):
        before = self.away(hut_id, char_id)
        tab = self._sessions.get(str(hut_id), {}).get(str(char_id), {}).get(sid)
        if tab:
            if tab.away and not hidden:
                tab.map_players = None
            tab.away = hidden
        return before != self.away(hut_id, char_id)

    async def disconnect(
        self,
        hut_id: uuid.UUID,
        char_id: uuid.UUID,
        session_id: str,
    ) -> bool:
        """Удаляет конкретную вкладку/сессию. Возвращает True, если персонаж полностью ушёл в офлайн."""
        hut_key = str(hut_id)
        char_key = str(char_id)
        char_map = self._sessions.get(hut_key, {}).get(char_key)
        went_offline = False
        if char_map is not None and session_id in char_map:
            char_map.pop(session_id)
            if not char_map:
                self._sessions[hut_key].pop(char_key, None)
                went_offline = True
                if not self._sessions[hut_key]:
                    self._sessions.pop(hut_key, None)
        return went_offline
    async def get_online_char_ids(self, hut_id: uuid.UUID) -> list[str]:
        # A socket's receive deadline and finally own eviction. A read of the
        # roster must never silently remove a player without PLAYER_OFFLINE.
        return list(self._sessions.get(str(hut_id), {}))

    async def _send(self, entry: SocketSessionEntry, message: dict[str, Any]) -> None:
        async with asyncio.timeout(2):
            async with entry.send_lock:
                await entry.websocket.send_json(message)

    async def close_session(self, hut_id: uuid.UUID, char_id: uuid.UUID, session_id: str) -> None:
        before = self.away(hut_id, char_id)
        if await self.disconnect(hut_id, char_id, session_id):
            await self.broadcast_hut(
                hut_id, "PLAYER_OFFLINE", {"char_id": str(char_id)},
                exclude_char_id=char_id,
            )
        elif before != self.away(hut_id, char_id):
            await self.broadcast_hut(
                hut_id, "PRESENCE",
                {"id": str(char_id), "away": self.away(hut_id, char_id)},
                exclude_char_id=char_id,
            )

    async def invalidate_character_sessions(self, hut_id, char_id) -> None:
        """Owner reset: close pre-reset tabs without affecting another participant."""
        tabs = self._sessions.get(str(hut_id), {}).get(str(char_id), {})
        for sid, entry in tuple(tabs.items()):
            await self.close_session(hut_id, char_id, sid)
            try:
                async with asyncio.timeout(1):
                    await entry.websocket.close(code=4401)
            except (RuntimeError, OSError, TimeoutError):
                pass

    async def _close_broken(self, entry: SocketSessionEntry) -> None:
        await self.close_session(entry.hut_id, entry.char_id, entry.session_id)
        # Release the receive side too, so reconnect does not wait on a dead tab.
        try:
            async with asyncio.timeout(1):
                await entry.websocket.close(code=1011)
        except (RuntimeError, OSError, TimeoutError):
            pass

    async def send_map(self, hut_id, char_id, players, *, force_session=None):
        """Personalized, changed-only map frames; never send to hidden tabs."""
        tabs = self._sessions.get(str(hut_id), {}).get(str(char_id), {})
        for sid, entry in tuple(tabs.items()):
            if entry.away or (sid != force_session and entry.map_players == players):
                continue
            entry.map_players = players
            try:
                await self._send(entry, {"type": "MAP_PRESENCE", "payload": {"players": players}})
            except Exception:
                await self._close_broken(entry)

    async def send_personal(
        self,
        hut_id: uuid.UUID,
        char_id: uuid.UUID,
        event_type: str,
        payload: dict[str, Any],
        session_id: str | None = None,
    ) -> None:
        char_map = self._sessions.get(str(hut_id), {}).get(str(char_id), {})
        if not char_map:
            return
        if session_id is not None:
            targets = [char_map[session_id]] if session_id in char_map else []
        else:
            targets = list(char_map.values())
        message = {"type": event_type, "payload": payload}
        for entry in targets:
            try:
                await self._send(entry, message)
            except Exception:
                await self._close_broken(entry)
    async def broadcast_hut(
        self,
        hut_id: uuid.UUID,
        event_type: str,
        payload: dict[str, Any],
        exclude_char_id: uuid.UUID | None = None,
    ) -> None:
        hut_key = str(hut_id)
        chars_map = self._sessions.get(hut_key)
        if not chars_map:
            return
        message = {"type": event_type, "payload": payload}
        exclude_key = str(exclude_char_id) if exclude_char_id else None
        targets = [
            entry for c_key, sessions in chars_map.items() if c_key != exclude_key
            for entry in sessions.values()
        ]
        outcomes = await asyncio.gather(*(self._send(entry, message) for entry in targets),
                                        return_exceptions=True)
        for entry, result in zip(targets, outcomes, strict=True):
            if isinstance(result, Exception):
                await self._close_broken(entry)

ws_manager = HutConnectionManager()
