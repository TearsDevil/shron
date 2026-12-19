"""Finite common-find loop and exact-cost audit on the disposable Ridge DB."""
import asyncio

import pytest

from app.api import hunt_087
from app.domains.world import hunt087, hunt_trophies088
from app.models.game import Character
from .test_hunt087 import actor, get, go, isolated, local, send, test_client
from .test_mire060 import items_by_code


@pytest.mark.asyncio
async def test_ten_repeatable_finds_are_paid_and_cannot_replay_or_refund(local, monkeypatch):
    client, sessions = local
    who, headers = await actor(client, sessions)
    day = ["2099-01-01"]
    rolls = []
    loot_code = hunt087.REWARDS["bog_wraith"][0]

    def found_roll(_):
        rolls.append(10)
        return 10  # within cautious found interval; never settles a trophy

    monkeypatch.setattr(hunt087, "day", lambda: day[0])
    monkeypatch.setattr(hunt_087, "randbelow", found_roll)
    before = await items_by_code(sessions, who)
    async with sessions() as db:
        character = await db.get(Character, who)
        stamina, hp = character.stamina, character.hp

    v = await get(client, headers)
    assert v["dailyCap"] == hunt087.DAILY_CAP == 10
    for _ in range(9):
        v = await go(client,headers,v,"start",enemyId="bog_wraith")
        v = await go(client,headers,v,"cautious")
        assert v["status"]=="found" and v["receipt"]["loot"]==hunt087.cap_receipt("bog_wraith","found")
        v = await go(client,headers,v,"dismiss")

    assert v["remaining"]==1
    starts = await asyncio.gather(*(send(client,headers,v,"start",enemyId="bog_wraith") for _ in range(2)))
    assert all(r.status_code==200 for r in starts)
    assert sum(r.json()["applied"] for r in starts)==1
    v=await get(client,headers)
    assert v["remaining"]==0 and len(rolls)==10
    receipts=await asyncio.gather(*(send(client,headers,v,"cautious") for _ in range(2)))
    assert all(r.status_code==200 for r in receipts)
    assert sum(r.json()["applied"] for r in receipts)==1
    assert receipts[0].json()["receipt"]==receipts[1].json()["receipt"]
    v=await go(client,headers,await get(client,headers),"dismiss")
    assert (await send(client,headers,v,"start",enemyId="bog_wraith")).status_code==409
    assert len(rolls)==10

    after=await items_by_code(sessions,who)
    assert after[loot_code]==before[loot_code]+10
    assert all(after[code]==before[code] for code in hunt_trophies088.CODES)
    async with sessions() as db:
        character=await db.get(Character,who)
        assert character.hp==hp and character.stamina==stamina-10*hunt087.APPROACHES["cautious"].stamina
        assert hunt_trophies088.KEY not in character.narrative

    day[0]="2099-01-02"
    v=await get(client,headers)
    assert v["remaining"]==10
    v=await go(client,headers,v,"start",enemyId="bog_wraith")
    v=await go(client,headers,v,"abort")
    assert v["remaining"]==9 and v["receipt"]=={"loot":[]}
    v=await go(client,headers,v,"dismiss")
    assert v["remaining"]==9 and await items_by_code(sessions,who)==after
