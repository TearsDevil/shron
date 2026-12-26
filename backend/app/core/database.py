from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase, Session
from sqlalchemy import event
from app.core.campaign228 import begin_fence

from app.core.config import settings

engine = create_async_engine(
    settings.database_url,
    echo=False,
    pool_pre_ping=True,
    **settings.database_pool_options(),
)

event.listen(engine.sync_engine, "begin", begin_fence)

class InventorySafeSession(Session):
    """Item.get must recheck server custody even if the identity map has the UUID.

    Ordinary existing SELECT paths receive the independent custody ORM filter
    from the model; forcing a real SELECT here closes SQLAlchemy's shortcut.
    The trusted story command never uses get(), only a scoped locked query.
    """
    def get(self, entity, ident, **kwargs):
        if getattr(entity, "__tablename__", None) == "items":
            kwargs["populate_existing"] = True
        return super().get(entity, ident, **kwargs)

    def get_one(self, entity, ident, **kwargs):
        if getattr(entity, "__tablename__", None) == "items":
            kwargs["populate_existing"] = True
        return super().get_one(entity, ident, **kwargs)


AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    sync_session_class=InventorySafeSession,
    expire_on_commit=False,
    autoflush=False,
)


class Base(DeclarativeBase):
    pass


async def get_db() -> AsyncIterator[AsyncSession]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
