"""Versioned fixed equipment variants. The database enum remains legacy."""
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator

DisplayRarity = Literal["COMMON", "UNCOMMON", "RARE", "EPIC", "LEGENDARY", "MYTHIC", "RELIC"]
Profession = Literal["smith", "carpenter", "herbalist", "tanner", "hunter", "seer", "fisher"]
STAT_LIMITS = {"dmg_min": 30, "dmg_max": 30, "armor": 8, "block_chance_pct": 20,
               "stamina_save_pct": 20, "morok_resist_pct": 30, "chill_resist_pct": 35, "wear_reduction_pct": 20}


class Equipment160Craft(BaseModel):
    model_config = ConfigDict(extra="forbid")
    profession: Profession
    rank: int = Field(strict=True, ge=1, le=10)
    level: int = Field(strict=True, ge=1, le=3)
    cost: dict[str, int]

    @model_validator(mode="after")
    def paid(self):
        if len(self.cost) < 2 or sum(self.cost.values()) < 4 or any(type(n) != int or not 1 <= n <= 10 for n in self.cost.values()):
            raise ValueError("Equipment variants require substantial real material costs")
        return self


class Equipment160Item(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(pattern=r"^160_[a-z_]+$")
    base: str
    name: str = Field(min_length=8, max_length=80)
    rarity: DisplayRarity
    history: str = Field(min_length=15, max_length=240)
    stats: dict[str, int]
    durability: int = Field(strict=True, ge=20, le=150)
    craft: Equipment160Craft | None = None
    drop: str | None = None
    quality: int | None = Field(default=None, ge=40, le=90)
    unique: bool = False

    @model_validator(mode="after")
    def bounded(self):
        if (self.craft is None) == (self.drop is None):
            raise ValueError("Exactly one way of acquiring a variant is required")
        if (self.drop is not None) != (self.quality is not None):
            raise ValueError("Only recovered loot has fixed quality")
        if not self.stats or any(code not in STAT_LIMITS or not 0 < n <= STAT_LIMITS[code] for code, n in self.stats.items()):
            raise ValueError("Unbounded equipment stats")
        if self.stats.get("dmg_min", 0) > self.stats.get("dmg_max", 0):
            raise ValueError("Inverted damage range")
        if self.rarity in {"LEGENDARY", "MYTHIC", "RELIC"} and not self.unique:
            raise ValueError("Named high-tier equipment must be limited")
        return self


class Equipment160Config(BaseModel):
    model_config = ConfigDict(extra="forbid")
    revision: Literal[1] = Field(alias="schema")
    items: list[Equipment160Item]

    @model_validator(mode="after")
    def enough(self):
        from collections import Counter
        counts = Counter(item.rarity for item in self.items)
        if (len({item.id for item in self.items}) != len(self.items) or len(self.items) < 12
                or counts["UNCOMMON"] < 4 or counts["RARE"] < 4 or counts["EPIC"] < 2
                or sum(item.unique for item in self.items) < 2):
            raise ValueError("Missing or repeated equipment160 variants")
        return self
