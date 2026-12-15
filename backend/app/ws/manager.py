from __future__ import annotations
import logging
import time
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
    last_activity: float = field(default_factory=time.monotonic)
class HutConnectionManager:
    """
    Управляет каналами ws:hut:{hut_id} для живой синхронизации до 10 игроков в избе,
    поддерживая несколько вкладок одного игрока и отслеживая реальный онлайн.
    """
    def __init__(self, stale_timeout_sec: float = 45.0) -> None:
        self.stale_timeout_sec = stale_timeout_sec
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
            tab.away = hidden
        return before != self.away(hut_id, char_id)

    def touch(self, hut_id: uuid.UUID, char_id: uuid.UUID, session_id: str) -> None:
        entry = self._sessions.get(str(hut_id), {}).get(str(char_id), {}).get(session_id)
        if entry is not None:
            entry.last_activity = time.monotonic()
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
        if char_map is not None:
            char_map.pop(session_id, None)
            if not char_map:
                self._sessions[hut_key].pop(char_key, None)
                went_offline = True
                if not self._sessions[hut_key]:
                    self._sessions.pop(hut_key, None)
        return went_offline
    def purge_stale(self, hut_id: uuid.UUID | None = None) -> list[tuple[str, str]]:
        now = time.monotonic()
        offline_chars: list[tuple[str, str]] = []
        hut_keys = [str(hut_id)] if hut_id is not None else list(self._sessions.keys())
        for h_key in hut_keys:
            chars_map = self._sessions.get(h_key)
            if not chars_map:
                continue
            for c_key in list(chars_map.keys()):
                sessions = chars_map.get(c_key, {})
                for sid in list(sessions.keys()):
                    if now - sessions[sid].last_activity > self.stale_timeout_sec:
                        sessions.pop(sid, None)
                if not sessions:
                    chars_map.pop(c_key, None)
                    offline_chars.append((h_key, c_key))
            if not chars_map:
                self._sessions.pop(h_key, None)
        return offline_chars
    async def get_online_char_ids(self, hut_id: uuid.UUID) -> list[str]:
        self.purge_stale(hut_id)
        hut_key = str(hut_id)
        return list(self._sessions.get(hut_key, {}))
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
                await entry.websocket.send_json(message)
            except Exception:
                if await self.disconnect(entry.hut_id, entry.char_id, entry.session_id):
                    await self.broadcast_hut(entry.hut_id,"PLAYER_OFFLINE",{"char_id":str(entry.char_id)})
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
        broken: list[tuple[uuid.UUID, uuid.UUID, str]] = []
        for c_key, sessions in list(chars_map.items()):
            if exclude_key and c_key == exclude_key:
                continue
            for sid, entry in list(sessions.items()):
                try:
                    await entry.websocket.send_json(message)
                except Exception:
                    broken.append((entry.hut_id, entry.char_id, sid))
        for h_id, c_id, sid in broken:
            went_offline = await self.disconnect(h_id, c_id, sid)
            if went_offline:
                await self.broadcast_hut(
                    h_id,
                    "PLAYER_OFFLINE",
                    {"char_id": str(c_id)},
                    exclude_char_id=c_id,
                )
ws_manager = HutConnectionManager()
