from __future__ import annotations

import time
import unicodedata
import uuid
from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select

from app.api.hut import Database, UserId, load_character, router
from app.models.game import Character, Hut
from app.ws.manager import ws_manager


class Letter(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: Literal["send", "report"] = "send"
    id: uuid.UUID
    text: str = Field(default="", max_length=280)


def history(house):
    return (house.world_flags or {}).get("_talk", {}).get("lines", [])


def clean(value):
    return " ".join("".join(c for c in value if unicodedata.category(c)[0] != "C").split())


@router.post("/{hut_id}/talk")
async def talk(hut_id: uuid.UUID, body: Letter, user_id: uuid.UUID = UserId, db=Database):
    owner = await db.scalar(select(Character.hut_id).where(Character.user_id == user_id))
    if owner != hut_id:
        raise HTTPException(403, "Чужая изба")
    house = await db.get(Hut, hut_id, with_for_update=True)
    char = await load_character(db, user_id, lock=True)
    if not house or char.hut_id != hut_id:
        raise HTTPException(403, "Состав изменился")
    flags = dict(house.world_flags or {})
    room = dict(flags.get("_talk", {}))
    lines = history(house)
    key, sender = str(body.id), str(char.id)
    found = next((m for m in lines if m["id"] == key), None)
    now = int(time.time() * 1000)
    if body.kind == "report":
        if not found or found["sender"] == sender:
            raise HTTPException(409, "Запись недоступна")
        reports = room.get("reports", [])
        if any(r["by"] == sender and r["line"]["id"] == key for r in reports):
            return {"ok": True}
        if any(r["by"] == sender and now-r["at"] < 10000 for r in reports):
            raise HTTPException(429, "Подожди перед следующей жалобой")
        room["reports"] = [*reports[-49:], dict(by=sender, line=found, at=now)]
    else:
        value = clean(body.text)
        if not value:
            raise HTTPException(422, "Пустая строка")
        if found:
            if found["sender"] == sender and found["text"] == value:
                return found
            raise HTTPException(409, "Повтор номера")
        if sender in room.get("muted", []):
            raise HTTPException(403, "Отправка приостановлена")
        recent = [m for m in lines if m["sender"] == sender and now-m["at"] < 15000]
        if len(recent) >= 5 or any(now-m["at"] < 1200 or m["text"] == value for m in recent):
            raise HTTPException(429, "Подожди немного или измени сообщение")
        seq = room.get("seq", 0) + 1
        name = clean(char.name)[:32] if char.customization_completed else "Житель " + sender[:4]
        line = dict(id=key, sender=sender, name=name, text=value, at=now, seq=seq)
        room.update(lines=[*lines[-49:], line], seq=seq)
    house.world_flags = {**flags, "_talk": room}
    await db.commit()
    if body.kind == "report":
        return {"ok": True}
    await ws_manager.broadcast_hut(hut_id, "LETTER", line)
    return line
