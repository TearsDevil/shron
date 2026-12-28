"""Exact 249 author requirement: intact club, light/deep wear tariffs and recipe separation."""
from collections import Counter
import pytest
from app.core.game_data import game_data_manager
from app.domains.crafting import economy167,mastery
from app.models.game import ItemCategory
from .test_economy167 import sample

@pytest.mark.asyncio
async def test_ordinary_single_knotted_club_35_quote_matches_author_boundary():
    cfg=await game_data_manager.reload("workshop249")
    item=sample("knotted_cudgel",ItemCategory.WEAPON,35,35)
    for remaining in range(36):
        item.durability=remaining
        total=sum(economy167.repair_quote(item,cfg).values())
        assert total==(0 if remaining==35 else 1 if remaining>=18 else 2),remaining
    ordinary=[slots for code,recipe,slots in mastery.patterns(cfg) if code=="knotted_cudgel"]
    assert any(Counter(code for code in slots if code)==Counter({"dry_branch":1,"bast":1}) for slots in ordinary)
