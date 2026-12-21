"""Private, isolated pre-battle checkpoint. No production or game-clock access."""
import asyncio
import sys
import time
from uuid import UUID

from app.core.config import settings
from app.core.database import AsyncSessionLocal, engine
from app.domains.world import mire063, ridge067, ridge_weather067
from app.models.game import Character, CharacterGender, CharacterStatus, Item, ItemCategory, User

assert ridge067.isolated(engine.url) and engine.url.host == "127.0.0.1"
assert settings.bot_token == "123456:LOCAL_TEST_BOT"


async def main():
    key = UUID(sys.argv[1])
    async with AsyncSessionLocal() as db:
        character = await db.get(Character, key)
        user = await db.get(User, character.user_id)
        assert user.tg_id == 1701510390 and not character.narrative
        character.onboarding_step = 5
        character.customization_completed = True
        character.gender = CharacterGender.MALE
        character.appearance = {**(character.appearance or {}), "preset": "preset_m_wanderer_0"}
        character.hp = character.max_hp
        character.stamina = character.max_stamina
        character.status = CharacterStatus.EXPEDITION
        state = ridge067.initial("burn")
        # Set the existing checkpoint before the boss; all fight turns are real.
        # Seed is based on this pre-battle revision; align first telegraph to listen.
        rev = (12 - key.int % 12) % 12 + 48
        state.update(step="tower_prep", away=True, revision=rev,
                     weather=ridge_weather067.initial_weather(), clues=list(ridge067.CLUES),
                     approach="low", battleApproach="shelter", checkpoint="tower_prep")
        character.narrative = {
            "version": "0.3.0", "resident": True, "room": "izba", "road_count": 8, "position": [185, 765],
            "revision": 0, "rest": int(time.time()),
            "narrative": {"chapter_completed": True, "active_stage": 8, "completed_stages": list(range(1, 9)),
                          "server_flags": ["first_night_survived"]},
            "mire060": {"state": "goal", "attempt": 1, "clue": True, "outcome": "A_FULL",
                        "receipt": {"mireOutcome": "A_FULL"}},
            mire063.KEY: {**mire063.initial(), "readyForNext": True, "atHut": True, "status": "complete",
                          "decision": "burn", "defeated": [mire063.BOSS], "rewardStatus": "granted"},
            ridge067.KEY: state,
        }
        # Set only legitimate loadout; do not change base stats or the boss.
        for template, category, slot, quantity in (
            ("knotted_cudgel", ItemCategory.WEAPON, "MAIN_HAND", 1),
            ("bark_buckler", ItemCategory.ARMOR, "OFF_HAND", 1),
            ("tonic", ItemCategory.CONSUMABLE, None, 2),
        ):
            db.add(Item(owner_char_id=key, hut_id=character.hut_id, template_code=template,
                        category=category, equipped_slot=slot, quantity=quantity,
                        durability=100, max_durability=100, quality_score=100))
        await db.commit()


asyncio.run(main())
