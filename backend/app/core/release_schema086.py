"""Render startup gate for the explicit 0.7.6 schema transition."""
import asyncio

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.database import engine

CHECK = text("""
SELECT (SELECT array_agg(version_num::text) FROM public.alembic_version)
           = ARRAY['0004_bestiary084']::text[]
   AND EXISTS (
       SELECT 1 FROM pg_attribute
       WHERE attrelid = 'public.characters'::regclass
         AND attname = 'bestiary084' AND NOT attisdropped
         AND atttypid = 'jsonb'::regtype AND NOT attnotnull
         AND NOT atthasdef AND attgenerated = '' AND attidentity = ''
   )
""")


async def ready() -> bool:
    try:
        async with engine.begin() as conn:
            await conn.execute(text("SET TRANSACTION READ ONLY"))
            await conn.execute(text("SET LOCAL statement_timeout = '4s'"))
            return (await conn.scalar(CHECK)) is True
    except (OSError, SQLAlchemyError):
        return False
    finally:
        await engine.dispose()


if __name__ == "__main__":
    try:
        verified = asyncio.run(asyncio.wait_for(ready(), timeout=12))
    except TimeoutError:
        verified = False
    if not verified:
        raise SystemExit("086 schema gate: expected 0004_bestiary084 and nullable characters.bestiary084 JSONB")
    print("086 schema gate: verified, starting service")
