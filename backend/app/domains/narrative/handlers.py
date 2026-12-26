from __future__ import annotations
import logging
import uuid
from typing import Any
from sqlalchemy import select
from app.core.database import AsyncSessionLocal
from app.core.event_bus import (
    CraftFailed,
    ItemCrafted,
    ItemSalvaged,
    SkillExpGained,
    event_bus,
)
from app.core.game_data import game_data_manager
from app.models.game import Character
logger = logging.getLogger("skhron.narrative")
TRAIT_KEYS = ("DARING", "FOLKSY", "CAUTIOUS", "SEER")
def get_dominant_trait(traits: dict[str, Any] | None) -> str | None:
    if not traits:
        return None
    best_code: str | None = None
    best_val = 0
    for code in TRAIT_KEYS:
        val = int(traits.get(code, 0))
        if val > best_val:
            best_val = val
            best_code = code
    return best_code
def _compute_level_from_exp(exp: int, min_lvl: int, max_lvl: int) -> int:
    lvl = min_lvl
    threshold = 50
    acc = 0
    while lvl < max_lvl and exp >= acc + threshold:
        acc += threshold
        lvl += 1
        threshold = int(threshold * 1.25)
    return lvl
def apply_skill_exp(char: Character, skill_code: str, exp_delta: int) -> int:
    """Same native skill rule, available inside an already-locked transaction."""
    snapshot = game_data_manager.current
    min_lvl = snapshot.balance.character.min_skill_level
    max_lvl = snapshot.balance.character.max_skill_level
    skills = dict(char.skills or {})
    entry = dict(skills.get(skill_code, {"level": min_lvl, "exp": 0}))
    new_exp = int(entry.get("exp", 0)) + exp_delta
    new_level = _compute_level_from_exp(new_exp, min_lvl, max_lvl)
    entry["exp"] = new_exp
    entry["level"] = new_level
    skills[skill_code] = entry
    char.skills = skills
    return new_level


async def _grant_skill_exp(char_id: uuid.UUID, skill_code: str, exp_delta: int) -> None:
    if exp_delta <= 0:
        return
    async with AsyncSessionLocal() as db:
        char = (await db.execute(select(Character).where(Character.id == char_id).with_for_update())).scalar_one_or_none()
        if char is None:
            return
        new_level=apply_skill_exp(char,skill_code,exp_delta)
        await db.commit()
    await event_bus.publish(
        SkillExpGained(
            char_id=char_id,
            skill_code=skill_code,
            exp_gained=exp_delta,
            new_level=new_level,
        )
    )
async def _on_item_crafted(event: ItemCrafted) -> None:
    exp_cfg = game_data_manager.current.balance.crafting.skill_exp
    gain = exp_cfg.craft_success_base + (exp_cfg.recipe_discovered_bonus if event.is_new_discovery else 0)
    await _grant_skill_exp(event.char_id, "crafting", gain)
async def _on_craft_failed(event: CraftFailed) -> None:
    exp_cfg = game_data_manager.current.balance.crafting.skill_exp
    await _grant_skill_exp(event.char_id, "crafting", exp_cfg.craft_fail_base)
async def _on_item_salvaged(event: ItemSalvaged) -> None:
    exp_cfg = game_data_manager.current.balance.crafting.skill_exp
    gain = exp_cfg.salvage_base + (exp_cfg.recipe_discovered_bonus if event.discovered_recipe else 0)
    await _grant_skill_exp(event.char_id, "crafting", gain)
def register_domain_handlers() -> None:
    event_bus.subscribe(ItemCrafted, _on_item_crafted)
    event_bus.subscribe(CraftFailed, _on_craft_failed)
    event_bus.subscribe(ItemSalvaged, _on_item_salvaged)
