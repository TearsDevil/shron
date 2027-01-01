"""Render startup gate for the explicit 0.7.6 schema transition."""
import asyncio
import os
from app.core.config import settings

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.database import engine
from app.core.fate201_schema import CHECK_SQL
from app.core import campaign228
from fastapi import HTTPException

CHECK = text("""
SELECT EXISTS (
       SELECT 1 FROM pg_attribute
       WHERE attrelid = 'public.characters'::regclass
         AND attname = 'bestiary084' AND NOT attisdropped
         AND atttypid = 'jsonb'::regtype AND NOT attnotnull
         AND NOT atthasdef AND attgenerated = '' AND attidentity = ''
   )
""")


async def ready() -> bool:
    try:
        campaign228.release_requirements(require_bound=settings.app_env.lower()=="production" or os.getenv("RENDER")=="true" or bool(os.getenv("RENDER_SERVICE_ID")))
        async with engine.begin() as conn:
            # A bound world already read/locked its marker in the engine begin event.
            if not campaign228.configured():
                await conn.execute(text("SET TRANSACTION READ ONLY"))
            await campaign228.readiness(conn)
            await conn.execute(text("SET LOCAL statement_timeout = '4s'"))
            from app.domains.world import storage612
            await storage612.release_mode(conn)
            return (await conn.scalar(CHECK)) is True and (await conn.scalar(text(CHECK_SQL))) is True
    except (OSError, SQLAlchemyError, HTTPException):
        return False
    finally:
        await engine.dispose()


if __name__ == "__main__":
    try:
        verified = asyncio.run(asyncio.wait_for(ready(), timeout=12))
    except TimeoutError:
        verified = False
    if not verified:
        raise SystemExit("086 schema gate: expected 0005/OFF bridge or protected 0006 with custody and nullable characters.bestiary084 JSONB")
    print("086 schema gate: verified, starting service")
