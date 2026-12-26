import pytest
from pydantic import ValidationError
from sqlalchemy.engine import make_url

from app.core.config import Settings


def test_legacy_supabase_url_reuses_password_through_session_pooler() -> None:
    settings = Settings(
        database_session_pooler_host="aws-1-eu-west-1.pooler.supabase.com",
        database_url="postgresql://postgres:[demo+p%40ss]@[db.fakeproject.supabase.co]:5432/postgres",
    )

    url = make_url(settings.database_url)
    assert url.drivername == "postgresql+asyncpg"
    assert url.username == "postgres.fakeproject"
    assert url.password == "demo+p@ss"
    assert url.host == "aws-1-eu-west-1.pooler.supabase.com"
    assert url.port == 5432
    assert url.query["ssl"] == "require"


def test_session_pooler_rejects_placeholder_without_logging_url() -> None:
    with pytest.raises(ValidationError) as caught:
        Settings(
            database_session_pooler_host="aws-1-eu-west-1.pooler.supabase.com",
            database_url="postgresql://postgres:[YOUR-DATABASE-PASSWORD]@[db.fakeproject.supabase.co]:5432/postgres",
        )
    assert "postgresql://" not in str(caught.value)


def test_standard_database_url_is_still_supported() -> None:
    settings = Settings(
        database_session_pooler_host="",
        database_url="postgres://postgres:demo@localhost:5432/test?sslmode=prefer",
    )
    assert settings.database_url == "postgresql+asyncpg://postgres:demo@localhost:5432/test?ssl=prefer"


def _pool_settings(**kw):
    return Settings(_env_file=None,**{**{
        "campaign228_id":"","campaign228_epoch":0,"campaign228_started_at":0,
        "database_pool_size":None,"database_max_overflow":None,"database_pool_timeout":None,
        "database_session_pooler_host":"",
    },**kw})


def test_legacy_defaults_and_explicit_pool_remain_compatible() -> None:
    assert _pool_settings().database_pool_options() == {
        "pool_size":15,"max_overflow":25,"pool_timeout":30}
    assert _pool_settings(database_pool_size=2,database_max_overflow=0,database_pool_timeout=7).database_pool_options() == {
        "pool_size":2,"max_overflow":0,"pool_timeout":7}


def test_bound_campaign_uses_safe_pool_and_explicit_limits() -> None:
    config={"campaign228_id":"11111111-1111-4111-8111-111111111111",
            "campaign228_epoch":2,"campaign228_started_at":100}
    assert _pool_settings(**config).database_pool_options() == {
        "pool_size":5,"max_overflow":5,"pool_timeout":10}
    assert _pool_settings(**config,database_pool_size=7,database_max_overflow=5).database_pool_options() == {
        "pool_size":7,"max_overflow":5,"pool_timeout":10}


@pytest.mark.parametrize("overrides",[
    {"database_pool_size":13,"database_max_overflow":0},
    {"database_pool_size":0},
    {"database_max_overflow":-1},
    {"database_pool_timeout":0},
])
def test_bad_pool_rejected_not_silently_unbounded(overrides) -> None:
    with pytest.raises(ValidationError):
        _pool_settings(campaign228_epoch=2,**overrides)


def test_dedicated_session_pooler_preserves_non_owner_login_and_tls() -> None:
    cfg = _pool_settings(
        campaign228_id="11111111-1111-4111-8111-111111111111",
        campaign228_epoch=2,
        campaign228_started_at=100,
        database_url="postgresql://writer228.fakeproject:demo%2Bpass%40word@aws-1-eu-west-1.pooler.supabase.com:5432/postgres?sslmode=require",
    )
    url = make_url(cfg.database_url)
    assert url.drivername == "postgresql+asyncpg"
    assert url.username == "writer228.fakeproject"
    assert url.password == "demo+pass@word"
    assert url.host == "aws-1-eu-west-1.pooler.supabase.com"
    assert url.port == 5432 and url.database == "postgres"
    assert url.query == {"ssl":"require"}


def test_legacy_conversion_not_allowed_for_dedicated_login_dsn() -> None:
    with pytest.raises(ValidationError):
        _pool_settings(database_session_pooler_host="aws-1-eu-west-1.pooler.supabase.com",
                       database_url="postgresql://writer228.fakeproject:demo@aws-1-eu-west-1.pooler.supabase.com:5432/postgres?sslmode=require")
