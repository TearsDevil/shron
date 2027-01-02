import re
from pathlib import Path
from typing import Literal
from urllib.parse import parse_qsl, quote, unquote, urlencode, urlsplit, urlunsplit

from pydantic import Field, ValidationInfo, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
    )

    app_env: str = "development"
    # 228: fixed physical-world binding, defaults off. Operator never switches it in-process.
    campaign228_id: str = ""
    campaign228_epoch: int = 0
    campaign228_started_at: int = 0
    enable_first_evening224: bool = False  # explicit fresh private admission; saved introductions drain
    enable_origin222: bool = False  # QA013: native new creation only
    enable_elite226: bool = False  # newly started road Lovchiy, no global difficulty changes
    enable_raid_damage249: bool = False  # isolated balance: explicit damage only; small-party acceptance required
    enable_siege226: bool = False  # closed 226 watch; no legacy attendance-derived costs
    enable_card702_dead_village: bool = False
    enable_card702_drowned_mill: bool = False
    enable_card702_idol_shrine: bool = False
    enable_card702_tikhovodie: bool = False
    enable_card702_graveyard: bool = False  # new ambient Graveyard only; independent drain
    enable_card714_mire_v4_live: bool = False  # separate exact cohort; authorized P4 pins drain even OFF
    enable_card714_mire_v4_accessory_live: bool = False  # exact two shapes; separate P4AL provenance and drain
    enable_card714_mire_v4_accessory_local: bool = False  # isolated accessory extension, not release admission
    enable_card714_mire_v4_local: bool = False  # isolated P4 paid magic and curse/trait pilot
    enable_card714_mire_v3_local: bool = False  # separate isolated P3 pilot; never live
    enable_card714_mire_v2_local: bool = False  # successor of isolated Mire P2; never live
    enable_card714_mire_local: bool = False  # isolated Mire P2 prototype; never live
    enable_card711_spiked_club: bool = False  # closed Blackwoods-only crafted club gate
    enable_card702_retained: bool = False  # new encounters only; pinned sessions drain independently
    enable_card663_release: bool = False  # fresh verified ambient admission only
    enable_card631_quality: bool = False  # exact role quality pilot, admissions only
    enable_card603_quality: bool = False  # exact standard weapon craft successor; old pins unchanged
    enable_card586_quality: bool = False  # exact measured craft differential on fresh native pin only
    enable_card560_ambient: bool = False  # exact reviewed ambient card admission only
    enable_night230: bool = False  # new rewards/events admission; existing fairness/receipts always persist
    enable_stove222: bool = False  # 226A warm/cold sleep; existing sleep deadlines drain
    enable_wood226: bool = False  # 226B regional salvage and alternative fuel
    enable_wear222: bool = False  # 225C closed QA; newly started ordinary solo Mire only
    enable_owner_reset211a: bool = False
    enable_owner_reset211b: bool = False  # 0.9 refuses both reset flags
    owner_reset211a_telegram_id: int = 0
    enable_combat_061: bool = False
    enable_combat_062_inventory: bool = False
    hunt087_accept_new: bool = True
    five_sparks153_enabled: bool = False
    legacy155_enabled: bool = False
    enable_mire063_live: bool = False
    enable_ridge067: bool = False
    enable_ridge067_live: bool = False
    ridge067_mode: Literal["off","on","drain"] = "off"
    enable_voices072: bool = False
    enable_voices072_live: bool = False
    mire063_mode: Literal["off","on","drain"] = "off"
    tz: str = "Europe/Moscow"
    secret_key: str = "skhron_dev_secret_key_change_in_prod"
    admin_reload_token: str = "change_me_super_secret_admin_token"

    bot_token: str = ""
    webapp_url: str = ""
    feedback_telegram_url: str = ""
    init_data_ttl_seconds: int = 86400
    enable_asset_pilot150: bool = True
    enable_coop156: bool = False
    enable_equipment160: bool = False
    enable_coop157: bool = False
    enable_duo_balance159: bool = False
    enable_gear160: bool = False
    enable_peddler168: bool = True
    enable_grave173: bool = True  # native chapter; no floor 3 physical unlock
    enable_floor194: bool = False  # physical F5 default off
    enable_floor194_charge: bool = False  # owner-approved, explicit new payment only
    enable_floor176: bool = True  # false evacuates from fourth floor without losing shared payment
    enable_rune193: bool = False  # IX candidate opt-in, safe drain on disable
    enable_leshy179: bool = False  # Docker 0.8.29 opts in; operator false safely evacuates
    enable_leshy179_art_ready: bool = False  # Docker 0.8.29 contains accepted art; independent kill switch
    enable_shrine178: bool = True  # flag-off safely returns active seventh-chapter travelers
    enable_starosta177: bool = True  # flag-off safely returns active sixth-chapter travelers
    enable_memory175: bool = True  # personal fifth chapter; flag-off returns travelers safely
    enable_floor174: bool = True  # false evacuates from third floor without removing payments
    enable_floor172: bool = True  # false evacuates to cellar; keep personal and shared progress
    enable_needs170: bool = True  # optional, additive hut aggregate; false pauses
    enable_traits169: bool = True  # only new solo kits and departures
    enable_preparation166: bool = True  # only new boss expeditions with gear160; set false to stop rollout
    enable_chronicle158: bool = False
    enable_decision_memory196: bool = False  # enable only after private additive SQL
    enable_world_progression222: bool = False  # isolated birth-cohort experiment, not release
    enable_equip274_visual: bool = False  # closed appearance only
    enable_cudgel266: bool = False  # private one-family lifecycle
    enable_cudgel266_new_naming: bool = True  # only effective with master; close naming without denying repair
    enable_tikhovodie268: bool = False  # closed city only, no global hardcore
    enable_tikhovodie273_art: bool = False  # private witnessed scenic derivatives only
    enable_balance275: bool = False
    enable_economy280: bool = False  # optional alternative household maintenance
    enable_custody286: bool = False  # native road-to-prison entry; admitted fate201 runs drain
    enable_depth288: bool = False  # closed append-only new branches; admitted stages drain
    enable_depth284: bool = False  # closed append-only new story branches; admitted stages drain
    enable_context279: bool = False  # private authored contextual outcomes
    enable_balance278: bool = False  # private route-cost pilot
    enable_storage_room648: bool = False  # 0.9.7 separate native workshop; explicit admission
    enable_personal_storage612: bool = False  # membership protected even while OFF
    enable_village588: bool = False  # independent C native admission; prior pins drain
    enable_village299: bool = False
    enable_village331: bool = False
    enable_village300: bool = False
    enable_village301: bool = False
    enable_village312: bool = False
    enable_village313: bool = False
    enable_village314: bool = False
    enable_village315: bool = False
    enable_village316: bool = False
    enable_village317: bool = False
    enable_banks281: bool = False
    enable_hearth276: bool = False
    enable_craft277: bool = False
    enable_art346: bool = False
    enable_personal337: bool = False
    enable_author336t: bool = False
    enable_yard335: bool = False
    enable_housing347: bool = False
    enable_raid340: bool = False
    enable_author349t: bool = False
    enable_author350t: bool = False
    enable_author353t: bool = False
    enable_author354t: bool = False
    enable_author355t: bool = False
    enable_author356t: bool = False
    enable_author357t: bool = False
    enable_author358t: bool = False
    enable_author359t: bool = False
    enable_regional363: bool = False  # isolated new birth cohort only
    enable_author364t: bool = False
    enable_author365t: bool = False
    enable_author366t: bool = False
    enable_author367t: bool = False
    enable_author368t: bool = False
    enable_author369t: bool = False
    enable_author370t: bool = False
    enable_author341t: bool = False
    enable_author334t: bool = False
    enable_author333t: bool = False
    enable_author332t: bool = False
    enable_author325t: bool = False  # private author admission
    enable_author326t: bool = False  # private author admission
    enable_author327t: bool = False  # private author admission
    enable_author328t: bool = False  # private author admission
    enable_author329t: bool = False  # private author admission
    enable_tales275: bool = False
    enable_wisdom266: bool = False  # private contextual explanation, no game-rule changes
    enable_pack261: bool = False  # new locked road pouch and load prototype
    enable_maintenance261: bool = False  # voluntary resident maintenance prototype
    enable_difficulty260: bool = False  # isolated opt-in authored hazard pilot
    enable_adventure164: bool = False
    enable_world_stories227: bool = False  # five additional local routes; saved stages always readable
    enable_content235236: bool = False  # closed admission; admitted legends remain readable
    enable_marineris234w: bool = False  # closed NPC admission; persisted stages drain
    enable_buffy245: bool = False  # closed cat admission; persisted stories/claims drain
    enable_buffy_nights246: bool = False  # new seven-night admission only
    enable_buffy_marineris246: bool = False  # closed joint admission; accepted stories drain
    enable_road_content232: bool = False  # closed admission of 231/232; accepted tales drain
    enable_fate201: bool = False  # opt-in mechanics; preserve true for compatible admission-only drain
    enable_fate201_new_tales: bool = True  # only effective with master true; closes fresh starts without disabling mechanics
    enable_fate209: bool = False  # separate private second-tale admission; active runs drain
    enable_fate212: bool = False  # closed Felix content; existing runs drain
    enable_fate215_discovery: bool = False  # natural invitations; independent closed candidate gate
    enable_fate213: bool = False  # Scribe battle admission only; active battles drain
    enable_relic252: bool = False  # closed authored four relics; separate from experimental 213
    enable_fate213_relic: bool = False  # experimental ability, never automatically enabled
    enable_fate210_last_ferry: bool = False  # private experiment; no new rescues until approved
    fate203_progression: Literal["slow", "moderate", "intensive"] = "moderate"
    fate201_secret: str = ""  # persistent private >=32 characters; no test fallback

    database_session_pooler_host: str = ""
    database_url: str = "postgresql+asyncpg://skhron_user:skhron_pass@localhost:5432/skhron_db"
    # Supavisor Nano supplies a default pool of 15 per role. Limit the new
    # campaign runtime to a smaller, predictable number of held sessions.
    database_pool_size: int | None = Field(default=None, ge=1, le=60)
    database_max_overflow: int | None = Field(default=None, ge=0, le=60)
    database_pool_timeout: int | None = Field(default=None, ge=1, le=120)
    redis_url: str = "redis://localhost:6379/0"

    game_data_dir: Path = Path("/app/game_data")
    game_data_auto_watch: bool = True
    game_data_watch_interval_sec: float = 2.0

    @field_validator("database_url", mode="before")
    @classmethod
    def use_configured_session_pooler(cls, url: str, info: ValidationInfo) -> str:
        pooler = info.data.get("database_session_pooler_host")
        if not pooler:
            return url
        if not re.fullmatch(r"aws-\d+-[a-z0-9-]+\.pooler\.supabase\.com", pooler):
            raise ValueError("Ожидался адрес Session pooler Supabase")
        authority, _, target = url.rpartition("@")
        identity, _, credential = authority.partition("://")[2].partition(":")
        match = re.fullmatch(
            r"(?:db\.([a-z0-9]+)\.supabase\.co|\[db\.([a-z0-9]+)\.supabase\.co\])"
            r"(?::5432)?/postgres(?:\?.*)?",
            target,
        )
        if not match or identity != "postgres" or not credential:
            raise ValueError("Ожидалась существующая строка прямого подключения Supabase")
        project = match.group(1) or match.group(2)
        password = unquote(credential.removeprefix("[").removesuffix("]"))
        if not password or password.upper() in {"YOUR-PASSWORD", "YOUR-DATABASE-PASSWORD"}:
            raise ValueError("В DATABASE_URL отсутствует пароль базы Supabase")
        return f"postgresql://postgres.{project}:{quote(password, safe='')}@{pooler}:5432/postgres?ssl=require"

    @field_validator("database_url")
    @classmethod
    def use_async_postgres_driver(cls, url: str) -> str:
        for scheme in ("postgresql://", "postgres://"):
            if url.startswith(scheme):
                url = "postgresql+asyncpg://" + url.removeprefix(scheme)
                break
        parts = urlsplit(url)
        params = [("ssl" if key == "sslmode" else key, val) for key, val in parse_qsl(parts.query)]
        return urlunsplit(parts._replace(query=urlencode(params)))

    def database_pool_options(self) -> dict[str, int]:
        # A partial world config must not inadvertently use the legacy larger
        # pool; the separate world guard rejects malformed binding at startup.
        bound = bool(self.campaign228_id or self.campaign228_epoch or self.campaign228_started_at)
        size = self.database_pool_size if self.database_pool_size is not None else (5 if bound else 15)
        overflow = self.database_max_overflow if self.database_max_overflow is not None else (5 if bound else 25)
        timeout = self.database_pool_timeout if self.database_pool_timeout is not None else (10 if bound else 30)
        if bound and size + overflow > 12:
            raise ValueError("Новая кампания: pool_size + max_overflow не более 12 подключений на runtime")
        return {"pool_size": size, "max_overflow": overflow, "pool_timeout": timeout}

    @model_validator(mode="after")
    def validate_pool_options(self):
        self.database_pool_options()
        return self



settings = Settings()
