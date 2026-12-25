import re
from pathlib import Path
from typing import Literal
from urllib.parse import parse_qsl, quote, unquote, urlencode, urlsplit, urlunsplit

from pydantic import ValidationInfo, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
    )

    app_env: str = "development"
    enable_owner_reset211a: bool = False
    enable_owner_reset211b: bool = False  # repeat generations; separate owner opt-in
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
    enable_adventure164: bool = False

    database_session_pooler_host: str = ""
    database_url: str = "postgresql+asyncpg://skhron_user:skhron_pass@localhost:5432/skhron_db"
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


settings = Settings()
