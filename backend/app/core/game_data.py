from __future__ import annotations

import asyncio
import hashlib
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, Field, model_validator

from app.core.config import settings
from app.core.equipment160_config import Equipment160Config

logger = logging.getLogger("skhron.game_data")


class MetaConfig(BaseModel):
    version: str
    season: int
    timezone: str


class CycleConfig(BaseModel):
    phase_switch_hour_msk: int = Field(ge=0, le=23)
    day_duration_hours: int = Field(gt=0)
    night_duration_hours: int = Field(gt=0)
    siege_wave_hours_msk: list[int]
    peddler_active_phase: Literal["DAY", "NIGHT"]


class HutConfig(BaseModel):
    max_players: int = Field(gt=0)
    base_door_hp: int = Field(gt=0)
    max_door_hp: int = Field(gt=0)
    rooms_order: list[str]


class CharacterConfig(BaseModel):
    base_hp: int = Field(gt=0)
    base_stamina: int = Field(gt=0)
    chill_stamina_regen_multiplier: float = Field(gt=0)
    min_skill_level: int = Field(ge=1)
    max_skill_level: int = Field(ge=1)
    onboarding_first_expedition_seconds: int = Field(gt=0)


class QualityFormulaConfig(BaseModel):
    skill_multiplier: float
    rng_min: int
    rng_max: int
    catalyst_rng_shift: int
    seer_trait_catalyst_bonus: int


class RarityTierConfig(BaseModel):
    label: str
    min_q: int
    max_q: int
    stat_multiplier: float
    durability_multiplier: float
    inherited_perks_count: int = Field(ge=0)
    grants_active_skill: bool
    requires_catalyst: bool
    requires_altar: bool


class FailedCraftConfig(BaseModel):
    base_material_loss_ratio: float = Field(ge=0.0, le=1.0)
    workbench_loss_reduction_per_level: float = Field(ge=0.0, le=1.0)
    scrap_by_material_group: dict[str, str]


class SalvageConfig(BaseModel):
    min_return_ratio: float = Field(ge=0.0, le=1.0)
    max_return_ratio: float = Field(ge=0.0, le=1.0)
    skill_bonus_per_level: float = Field(ge=0.0)
    cautious_trait_bonus: float = Field(ge=0.0)
    rare_component_recover_base: float = Field(ge=0.0, le=1.0)
    rare_component_recover_max: float = Field(ge=0.0, le=1.0)


class SkillExpConfig(BaseModel):
    craft_success_base: int = Field(ge=0)
    craft_fail_base: int = Field(ge=0)
    salvage_base: int = Field(ge=0)
    recipe_discovered_bonus: int = Field(ge=0)


class CraftingBalanceConfig(BaseModel):
    quality_formula: QualityFormulaConfig
    rarity_tiers: dict[Literal["TRASH", "COMMON", "FINE", "ENCHANTED", "MYTHIC"], RarityTierConfig]
    failed_craft: FailedCraftConfig
    salvage: SalvageConfig
    skill_exp: SkillExpConfig


class TraitConfig(BaseModel):
    label: str
    melee_damage_bonus: float = 0.0
    crit_chance_bonus: float = 0.0
    peddler_price_multiplier: float = 1.0
    weapon_wear_multiplier: float = 1.0
    pacify_chance_bonus: float = 0.0
    raid_morale_bonus: float = 0.0
    ambush_escape_penalty: float = 0.0
    ambush_chance_multiplier: float = 1.0
    salvage_yield_bonus: float = 0.0
    stealth_bonus: float = 0.0
    clue_find_multiplier: float = 1.0
    riddle_decipher_bonus: float = 0.0
    morok_resist_bonus: float = 0.0
    catalyst_roll_bonus: int = 0
    max_hp_multiplier: float = 1.0
    max_stamina_multiplier: float = 1.0


class BalanceFormulasConfig(BaseModel):
    meta: MetaConfig
    cycle: CycleConfig
    hut: HutConfig
    character: CharacterConfig
    crafting: CraftingBalanceConfig
    traits: dict[Literal["DARING", "FOLKSY", "CAUTIOUS", "SEER"], TraitConfig]


MaterialSlotType = Literal["BASE", "BINDING", "WORKING_PART", "CATALYST"]
MaterialGroupType = Literal["WOOD", "METAL", "FIBER", "BONE", "CATALYST", "FOOD"]


class PerkDefinition(BaseModel):
    name: str
    description: str
    modifiers: dict[str, float]


class MaterialDefinition(BaseModel):
    name: str
    group: MaterialGroupType
    allowed_slots: list[MaterialSlotType]
    tier_value: int = Field(ge=0)
    is_catalyst: bool
    is_scrap: bool
    gene_perk: str | None = None


class MaterialsGenesConfig(BaseModel):
    perks: dict[str, PerkDefinition]
    materials: dict[str, MaterialDefinition]

    @model_validator(mode="after")
    def validate_gene_references(self) -> MaterialsGenesConfig:
        for mat_code, mat in self.materials.items():
            if mat.gene_perk is not None and mat.gene_perk not in self.perks:
                raise ValueError(
                    f"Материал '{mat_code}' ссылается на несуществующий перк '{mat.gene_perk}'"
                )
        return self


class RecipeSlotsConfig(BaseModel):
    base: str
    binding: str | None = None
    working_part: str | None = None
    catalyst_optional: bool = True


class RecipeDefinition(BaseModel):
    name: str
    category: Literal["WEAPON", "ARMOR", "TOOL", "CONSUMABLE"]
    equipped_slot: str | None = None
    required_workbench_level: int = Field(ge=1, le=3)
    requires_altar: bool = False
    slots: RecipeSlotsConfig
    base_stats: dict[str, float]
    repair_cost: dict[str,int] = Field(default_factory=dict)
    base_durability: int = Field(gt=0)
    active_skills_pool: list[str] = Field(default_factory=list)


class RiddleDefinition(BaseModel):
    title: str
    tier: int = Field(ge=1, le=5)
    unlocks_recipe_code: str
    folklore_text: str


class RecipesRiddlesConfig(BaseModel):
    recipes: dict[str, RecipeDefinition]
    riddles: dict[str, RiddleDefinition]

    @model_validator(mode="after")
    def validate_riddle_references(self) -> RecipesRiddlesConfig:
        for riddle_code, riddle in self.riddles.items():
            if riddle.unlocks_recipe_code not in self.recipes:
                raise ValueError(
                    f"Загадка '{riddle_code}' ссылается на несуществующий рецепт '{riddle.unlocks_recipe_code}'"
                )
        return self


class StarterRoomConfig(BaseModel):
    room_code: str
    name: str
    is_unlocked_by_default: bool = False
    unlock_requirements: dict[str, Any] = Field(default_factory=dict)
    default_stations: dict[str, int] = Field(default_factory=dict)


class StarterHutConfig(BaseModel):
    default_name_prefix: str
    initial_shared_storage: dict[str, int]
    rooms: list[StarterRoomConfig]


class StarterItemConfig(BaseModel):
    template_code: str
    name: str
    category: Literal["RESOURCE", "WEAPON", "ARMOR", "TOOL", "CONSUMABLE", "RIDDLE", "QUEST"]
    quantity: int = Field(ge=1)
    stamina_restore: int | None = None


class StarterCharacterConfig(BaseModel):
    spawn_x: float
    spawn_y: float
    spawn_room: str
    initial_skills: dict[str, dict[str, int]]
    initial_traits: dict[Literal["DARING", "FOLKSY", "CAUTIOUS", "SEER"], int]
    starter_items: list[StarterItemConfig]


class OnboardingChoiceConfig(BaseModel):
    text: str
    trait: Literal["DARING", "FOLKSY", "CAUTIOUS", "SEER"]
    trait_delta: int
    biography_entry: str


class OnboardingStep0Config(BaseModel):
    narrative: str


class OnboardingStep1Config(BaseModel):
    firewood_cost: int = Field(ge=1)
    housekeeping_exp: int = Field(ge=0)
    prompt: str
    choices: dict[Literal["DARING", "FOLKSY", "CAUTIOUS", "SEER"], OnboardingChoiceConfig]


class OnboardingStep2Config(BaseModel):
    location_code: str
    duration_seconds: int = Field(ge=1)
    incident_text: str
    blunt_weapons_exp: int = Field(ge=0)
    foraging_exp: int = Field(ge=0)
    biography_entry: str
    guaranteed_loot: list[StarterItemConfig]


class OnboardingStep3Config(BaseModel):
    required_key_code: str
    unlock_text: str
    biography_entry: str


class OnboardingStep4Config(BaseModel):
    target_recipe_code: str
    riddle_code: str
    biography_entry: str


class OnboardingStep5Config(BaseModel):
    required_material_code: str
    required_quantity: int = Field(ge=1)
    door_hp_gain: int = Field(ge=0)
    butchery_contribution_key: str
    reward_items: list[StarterItemConfig]
    completion_text: str
    biography_entry: str


class OnboardingStepsGroupConfig(BaseModel):
    step_0_intro: OnboardingStep0Config
    step_1_stove: OnboardingStep1Config
    step_2_scout: OnboardingStep2Config
    step_3_hatch: OnboardingStep3Config
    step_4_craft: OnboardingStep4Config
    step_5_community: OnboardingStep5Config


class OnboardingStarterConfig(BaseModel):
    starter_hut: StarterHutConfig
    starter_character: StarterCharacterConfig
    steps: OnboardingStepsGroupConfig


class RoomBounds(BaseModel):
    min_x: float
    max_x: float
    min_y: float
    max_y: float


class WorldRoom(BaseModel):
    label: str
    always_unlocked: bool
    bounds: RoomBounds


class WorldRules(BaseModel):
    rooms: dict[str, WorldRoom]
    movement: dict[str, float]
    provisions: dict[str, int]


class AppearanceCatalog(BaseModel):
    genders: list[Literal["MALE", "FEMALE"]]
    avatar_variants: list[int]
    hairstyles: dict[str, dict[str, Any]]
    clothing: dict[str, dict[str, Any]]
    headgear: dict[str, dict[str, Any]]


class NightDutyDefinition(BaseModel):
    label: str
    stamina_cost: int = 0
    base_door_repair: int = 0
    trap_damage_base: int = 0
    housekeeping_scale: float = 0
    base_defense_power: int = 0
    weapon_wear_on_wave: int = 0
    heal_per_guard: int = 0
    morok_cleanse_bonus: float = 0
    stamina_restore: int = 0
    hp_restore: int = 0


class SiegeRules(BaseModel):
    wave_hours_msk: list[int]
    wave_multipliers: dict[str, float]
    base_wave_power: int
    power_per_unlocked_room: int
    breach_plunder_ratio: float
    plunderable_resources: list[str]


class LootDefinition(BaseModel):
    template_code: str
    name: str
    category: str


class TunnelLoot(LootDefinition):
    weight: int = Field(gt=0)
    min_qty: int
    max_qty: int


class TunnelRules(BaseModel):
    min_stamina: int
    stamina_cost: int
    forbidden_weapon_tags: list[str]
    forbidden_armor_tags: list[str]
    base_success_chance: float
    cautious_trait_bonus: float
    daring_sabotage_bonus: float
    level_bonus_per_tier: float
    sabotage_wave_reduction_min: float
    sabotage_wave_reduction_max: float
    fail_hp_loss_min: int
    fail_hp_loss_max: int
    night_loot_pool: list[TunnelLoot] = Field(min_length=1)


class RaidLoot(LootDefinition):
    qty: tuple[int, int]


class RaidBoss(BaseModel):
    name: str
    location_code: str
    required_unlocked_room: str
    min_players: int
    max_players: int
    stamina_cost: int
    hp: int
    attack: int
    armor: int
    weakness_tag: str
    adds: list[str]
    chronicle_intro: str
    guaranteed_loot: list[RaidLoot]


class PeddlerOffer(BaseModel):
    template_code: str
    name: str
    stock: int = Field(gt=0)
    price_code: str
    price_qty: int = Field(gt=1)
    category: Literal["materials", "provisions", "blueprints", "rare"] = "materials"
    kind: Literal["basic", "rotating", "regional", "rare", "trust"] = "basic"
    region: Literal["home", "mire", "ridge"] = "home"
    rotation: int | None = Field(default=None, ge=0, le=2)
    resident: Literal["elder", "savvana", "velta"] | None = None
    rare: bool = False
    reward_category: Literal["RESOURCE", "CONSUMABLE", "RIDDLE", "ARMOR"] = "RESOURCE"


class MonstersBosses(BaseModel):
    night_duties: dict[str, NightDutyDefinition]
    siege_waves: SiegeRules
    tunnel: TunnelRules
    monsters: dict[str, dict[str, Any]]
    bosses_and_npc: dict[str, dict[str, Any]]
    raid_bosses: dict[str, RaidBoss]
    peddler_day_pool: list[PeddlerOffer]


class GameDataSnapshot(BaseModel):
    loaded_at: datetime
    revision_hash: str
    source_files: dict[str, str]
    balance: BalanceFormulasConfig
    materials_genes: MaterialsGenesConfig
    recipes_riddles: RecipesRiddlesConfig
    onboarding: OnboardingStarterConfig
    appearance_catalog: AppearanceCatalog
    world_rules: WorldRules
    monsters_bosses: MonstersBosses
    equipment160: Equipment160Config

    def get_material(self, code: str) -> MaterialDefinition | None:
        return self.materials_genes.materials.get(code)

    def get_perk(self, code: str) -> PerkDefinition | None:
        return self.materials_genes.perks.get(code)

    def get_riddle(self, code: str) -> RiddleDefinition | None:
        return self.recipes_riddles.riddles.get(code)

    def find_recipe_by_slots(self, base: str, binding: str | None, working_part: str | None):
        for code, recipe in self.recipes_riddles.recipes.items():
            slots = recipe.slots
            if (slots.base, slots.binding, slots.working_part) == (base, binding, working_part):
                return code, recipe
        return None

    def resolve_rarity_tier(self, quality_score: int, has_catalyst: bool, at_altar: bool):
        tiers = sorted(self.balance.crafting.rarity_tiers.items(), key=lambda entry: entry[1].min_q)
        for code, tier in reversed(tiers):
            if quality_score >= tier.min_q and (has_catalyst or not tier.requires_catalyst) and (
                at_altar or not tier.requires_altar
            ):
                return code, tier
        return tiers[0]

    @model_validator(mode="after")
    def validate_cross_file_integrity(self) -> GameDataSnapshot:
        materials = self.materials_genes.materials
        for group, scrap_code in self.balance.crafting.failed_craft.scrap_by_material_group.items():
            if scrap_code not in materials:
                raise ValueError(
                    f"В balance_formulas.yaml для группы '{group}' указан несуществующий утиль '{scrap_code}'"
                )

        slot_checks: list[tuple[str, MaterialSlotType]] = [
            ("base", "BASE"),
            ("binding", "BINDING"),
            ("working_part", "WORKING_PART"),
        ]
        for recipe_code, recipe in self.recipes_riddles.recipes.items():
            for attr_name, expected_slot in slot_checks:
                mat_code = getattr(recipe.slots, attr_name)
                if mat_code is None:
                    continue
                if mat_code not in materials:
                    raise ValueError(
                        f"Рецепт '{recipe_code}' использует неизвестный материал '{mat_code}' в слоте '{attr_name}'"
                    )
                mat_def = materials[mat_code]
                if expected_slot not in mat_def.allowed_slots:
                    raise ValueError(
                        f"Материал '{mat_code}' в рецепте '{recipe_code}' не разрешён для слота '{expected_slot}'"
                    )

        # Variant instances always retain a genuine canonical base recipe. Fixed
        # workshop purchases never match the old material-slot combinations.
        from app.domains.world.hunt_trophies088 import TROPHIES
        trophy_codes = {t.code for t in TROPHIES.values()}
        for entry in self.equipment160.items:
            baseline = self.recipes_riddles.recipes.get(entry.base)
            if baseline is None or baseline.category not in {"WEAPON", "ARMOR"} or not baseline.repair_cost:
                raise ValueError(f"{entry.id}: invalid equipment base")
            if entry.drop is not None and entry.drop not in TROPHIES:
                raise ValueError(f"{entry.id}: no such hunt target")
            if entry.craft:
                if set(entry.craft.cost) - materials.keys() - trophy_codes:
                    raise ValueError(f"{entry.id}: unknown material")
                from app.domains.hut.night230 import BONUSES, MATERIALS
                watch_variant = entry.id in BONUSES and entry.rarity == "RARE" and sum(
                    n for code,n in entry.craft.cost.items() if code in MATERIALS) >= 3
                if entry.rarity != "UNCOMMON" and not set(entry.craft.cost) & trophy_codes and not watch_variant:
                    raise ValueError(f"{entry.id}: high-tier recipe requires rare personal trophy or approved watch materials")
                if sum(n for code, n in entry.craft.cost.items() if code in materials and code not in MATERIALS) < 3:
                    raise ValueError(f"{entry.id}: needs ordinary components")
        if self.onboarding.steps.step_4_craft.target_recipe_code not in self.recipes_riddles.recipes:
            raise ValueError("Онбординг ссылается на несуществующий рецепт")
        if self.onboarding.steps.step_4_craft.riddle_code not in self.recipes_riddles.riddles:
            raise ValueError("Онбординг ссылается на несуществующую загадку")
        return self


class GameDataManager:
    REQUIRED_FILES = (
        "balance_formulas.yaml",
        "materials_genes.json",
        "recipes_riddles.json",
        "onboarding_starter.json",
        "appearance_catalog.json",
        "world_rules.json",
        "monsters_bosses.json",
        "equipment160.json",
    )

    def __init__(self, data_dir: Path) -> None:
        self.data_dir = data_dir.resolve()
        self._snapshot: GameDataSnapshot | None = None
        self._reload_lock = asyncio.Lock()
        self._watcher_task: asyncio.Task[None] | None = None
        self._last_mtimes: dict[str, float] = {}

    @property
    def current(self) -> GameDataSnapshot:
        if self._snapshot is None:
            raise RuntimeError("GameDataSnapshot ещё не инициализирован. Вызовите reload() при старте.")
        return self._snapshot

    def _compute_mtimes(self) -> dict[str, float]:
        mtimes: dict[str, float] = {}
        for filename in self.REQUIRED_FILES:
            file_path = self.data_dir / filename
            if not file_path.exists():
                raise FileNotFoundError(f"Обязательный файл конфига не найден: {file_path}")
            mtimes[filename] = file_path.stat().st_mtime
        return mtimes

    def _load_snapshot_from_disk(self) -> tuple[GameDataSnapshot, dict[str, float]]:
        mtimes = self._compute_mtimes()
        hasher = hashlib.sha256()
        source_hashes: dict[str, str] = {}

        raw_texts: dict[str, str] = {}
        for filename in self.REQUIRED_FILES:
            file_path = self.data_dir / filename
            content = file_path.read_text(encoding="utf-8")
            raw_texts[filename] = content
            file_digest = hashlib.sha256(content.encode("utf-8")).hexdigest()[:12]
            source_hashes[filename] = file_digest
            hasher.update(content.encode("utf-8"))

        balance_raw: Any = yaml.safe_load(raw_texts["balance_formulas.yaml"])
        materials_raw: Any = json.loads(raw_texts["materials_genes.json"])
        recipes_raw: Any = json.loads(raw_texts["recipes_riddles.json"])
        onboarding_raw: Any = json.loads(raw_texts["onboarding_starter.json"])

        snapshot = GameDataSnapshot(
            loaded_at=datetime.now(timezone.utc),
            revision_hash=hasher.hexdigest()[:16],
            source_files=source_hashes,
            balance=BalanceFormulasConfig.model_validate(balance_raw),
            materials_genes=MaterialsGenesConfig.model_validate(materials_raw),
            recipes_riddles=RecipesRiddlesConfig.model_validate(recipes_raw),
            onboarding=OnboardingStarterConfig.model_validate(onboarding_raw),
            appearance_catalog=AppearanceCatalog.model_validate_json(raw_texts["appearance_catalog.json"]),
            world_rules=WorldRules.model_validate_json(raw_texts["world_rules.json"]),
            monsters_bosses=MonstersBosses.model_validate_json(raw_texts["monsters_bosses.json"]),
            equipment160=Equipment160Config.model_validate_json(raw_texts["equipment160.json"]),
        )
        return snapshot, mtimes

    async def reload(self, trigger: str = "manual") -> GameDataSnapshot:
        async with self._reload_lock:
            loop = asyncio.get_running_loop()
            new_snapshot, new_mtimes = await loop.run_in_executor(
                None, self._load_snapshot_from_disk
            )
            self._snapshot = new_snapshot
            self._last_mtimes = new_mtimes
            logger.info(
                "GameData загружен [trigger=%s, rev=%s, materials=%d, recipes=%d, riddles=%d]",
                trigger,
                new_snapshot.revision_hash,
                len(new_snapshot.materials_genes.materials),
                len(new_snapshot.recipes_riddles.recipes),
                len(new_snapshot.recipes_riddles.riddles),
            )
            return new_snapshot

    async def start_watcher(self, interval_sec: float = 2.0) -> None:
        if self._watcher_task is not None and not self._watcher_task.done():
            return

        async def _watch_loop() -> None:
            while True:
                await asyncio.sleep(interval_sec)
                try:
                    current_mtimes = self._compute_mtimes()
                    if current_mtimes != self._last_mtimes:
                        await self.reload(trigger="file_watcher")
                except Exception as exc:
                    logger.error(
                        "Ошибка Hot-Reload при изменении файлов game_data/ (старый конфиг сохранён): %s",
                        exc,
                    )

        self._watcher_task = asyncio.create_task(_watch_loop(), name="game_data_watcher")

    async def stop_watcher(self) -> None:
        if self._watcher_task is not None:
            self._watcher_task.cancel()
            try:
                await self._watcher_task
            except asyncio.CancelledError:
                pass
            self._watcher_task = None


game_data_manager = GameDataManager(data_dir=settings.game_data_dir)
