"""Disposable signed-browser fixture: real, already discovered story; no outcome seeded.

The player must still choose each stage through /v030/command.  This fixture is
strictly guarded against remote DBs or non-test Telegram accounts.
"""
from __future__ import annotations

import asyncio
import json
from copy import deepcopy
import sys
import time
from uuid import UUID

from sqlalchemy import delete, select
from app.core.config import settings
from app.core.database import AsyncSessionLocal, engine
from app.domains.world import expedition, life153, survival
from app.models.game import Character, CharacterStatus, Item, ItemCategory, User

width = int(sys.argv[2])
assert width in {320, 390}
assert (settings.app_env == "development" and settings.bot_token == "123456:LOCAL_TEST_BOT"
        and settings.enable_adventure164 and engine.url.host == "127.0.0.1"
        and engine.url.database == "shron_mire063_ridge067" and not engine.url.query)
story_number = int(sys.argv[3])
case = int(sys.argv[4])
assert story_number in {3, 4, 5, 6, 7, 8} and case in {0, 1}
actor = int(sys.argv[5])
assert 1701796000 <= actor < 1702796000


def first_story():
    pack = json.loads((settings.game_data_dir / "road_stories_164.json").read_text())
    return next(row for row in pack["stories"] if row["id"].startswith(f"ADV_164_{story_number:02}_"))


async def main():
    from app.core.game_data import game_data_manager
    await game_data_manager.reload("qa070")
    story = first_story()
    stamp = int(time.time())
    stage = {3:"S05",4:"S05",5:"S07",6:"S05",7:"S04",8:"S09"}[story_number] if case == 1 else story["start_scene"]
    region = next(i for i, row in enumerate(expedition.regions) if row["id"] == story["region"])
    async with AsyncSessionLocal() as db:
        char = await db.scalar(select(Character).join(User, User.id == Character.user_id)
                               .where(Character.id == UUID(sys.argv[1]), User.tg_id == actor))
        assert char and not char.bestiary084, "Only a fresh signed test player may be seeded"
        char.onboarding_step = 5
        char.customization_completed = True
        char.hp = char.max_hp
        char.stamina = char.max_stamina
        char.status = CharacterStatus.IDLE
        char.pos_x, char.pos_y, char.room_location = 185 / 540, 765 / 960, "izba"
        char.narrative = {
            "version": "0.3.0", "resident": True, "room": "izba", "position": [185, 765],
            "road_count": 8, "road_turn": 9, "journeys": 9, "revision": 0, "rest": stamp,
            "narrative": {"chapter_completed": True, "active_stage": 8,
                          "completed_stages": list(range(1, 9)), "server_flags": ["first_night_survived"]},
        }
        await db.execute(delete(Item).where(Item.owner_char_id == char.id))
        db.add(Item(hut_id=char.hut_id, owner_char_id=char.id, template_code="spiked_club",
                    category=ItemCategory.WEAPON, quantity=1, quality_score=70, durability=50,
                    max_durability=50, equipped_slot="MAIN_HAND",
                    genetics={"custom_name": "Шипованная дубина", "stats": {"dmg_max": 15}}))
        db.add(Item(hut_id=char.hut_id, owner_char_id=char.id, template_code="hide_coat",
                    category=ItemCategory.ARMOR, quantity=1, durability=60, max_durability=60,
                    equipped_slot="BODY", genetics={"stats": {"armor": 6}}))
        for code in ("dry_branch", "bast", "rags", "bone_splinters"):
            db.add(Item(hut_id=char.hut_id, owner_char_id=char.id, template_code=code,
                        category=ItemCategory.RESOURCE, quantity=5))
        await db.flush()
        raw = deepcopy(char.narrative)
        items = await survival.inventory(db, char)
        edge = dict(area="overgrown_edge", phase="day", visited=[], bag={}, event=None,
                    journey094=dict(hpLost=0, staminaSpent=0, spent={}),
                    stock=survival.stock(items), sick=False)
        life153.start_marker(edge)
        expedition.start(raw, edge, f"road:{region}:0", items)
        visited = next(expedition.pool(raw, edge, region))["id"]
        survival.add_material(edge, "dry_branch", 4)
        edge.update(visited=[visited], solved=1, notice="", adventure164={"id": story["id"], "stage": stage})
        raw["roadStories164"] = {story["id"]: {
            "stage": stage, "flags": [], "decisions": [], "endings": [],
            "rewarded": False, "firstSeenAt": stamp, "lastSeenAt": stamp,
        }}
        raw["edge"] = edge
        char.narrative = raw
        await db.commit()
    await engine.dispose()


asyncio.run(main())
