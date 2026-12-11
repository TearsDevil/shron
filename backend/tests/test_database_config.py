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
