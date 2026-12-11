from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    tz: str = "Europe/Moscow"
    secret_key: str = "skhron_dev_secret_key_change_in_prod"
    admin_reload_token: str = "change_me_super_secret_admin_token"

    bot_token: str = ""
    webapp_url: str = ""
    init_data_ttl_seconds: int = 86400

    database_url: str = "postgresql+asyncpg://skhron_user:skhron_pass@localhost:5432/skhron_db"
    redis_url: str = "redis://localhost:6379/0"

    game_data_dir: Path = Path("/app/game_data")
    game_data_auto_watch: bool = True
    game_data_watch_interval_sec: float = 2.0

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
