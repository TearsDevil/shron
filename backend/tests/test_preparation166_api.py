"""Pin rules at departure; opt-out never rewrites an active fight (disposable DB)."""
import pytest
from app.core.config import settings
from app.domains.world import mire063, ridge067
from app.models.game import Character
from . import test_mire063 as mire
from . import test_ridge067_integration as ridge
from .test_package5_integration import test_client
from .test_mire063 import isolated as mire_db
from .test_ridge067_integration import isolated as ridge_db

@pytest.mark.asyncio
@pytest.mark.parametrize('enabled',[False,True])
async def test_mire_departure_pins_revision(mire_db,monkeypatch,enabled):
    c, ss=mire_db
    monkeypatch.setattr(settings,'enable_gear160', True)
    monkeypatch.setattr(settings,'enable_preparation166',enabled)
    hero,h=await mire.player(c,ss)
    v=await mire.get(c,h)
    v=await mire.run(c,h,v,'investigate')
    monkeypatch.setattr(settings,'enable_preparation166',not enabled)
    for move in ('follow','read_tracks','inspect_patrol','approach_bolotnik','fight'):
        v=await mire.run(c,h,v,move)
    async with ss() as db:
        state=(await db.get(Character,hero)).narrative[mire063.KEY]
        assert state['preparation166'] is enabled
        assert bool(state['battle']['loadout'].get('preparation166')) is enabled
    await mire.run(c,h,v,'retreat')

@pytest.mark.asyncio
@pytest.mark.parametrize('enabled',[False,True])
async def test_ridge_departure_pins_revision(ridge_db,monkeypatch,enabled):
    c,ss=ridge_db
    monkeypatch.setattr(settings,'enable_gear160',True)
    monkeypatch.setattr(settings,'enable_preparation166',enabled)
    hero,h,_=await ridge.prepare(c,ss,'restore')
    v=await ridge.get(c,h)
    for move in ('talk','read_signal_track','depart'):
        v=await ridge.go(c,h,v,move)
    monkeypatch.setattr(settings,'enable_preparation166',not enabled)
    for move in ('ridge_low','ridge_low','face'):
        v=await ridge.go(c,h,v,move)
    async with ss() as db:
        state=(await db.get(Character,hero)).narrative[ridge067.KEY]
        assert state['preparation166'] is enabled
        assert bool(state['battle']['gearKit'].get('preparation166')) is enabled
    await ridge.go(c,h,v,'retreat')
