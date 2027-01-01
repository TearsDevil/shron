import json
from fastapi import HTTPException
from app.core.config import settings
from app.main import fate_release_readiness
from app.domains.world import adventure164 as a,tikhovodie268 as city
import pytest

def test_BD_production_scope(monkeypatch):
    profile=json.loads((settings.game_data_dir/'release096_profile.json').read_text())
    assert settings.enable_depth288 is False and settings.enable_tikhovodie268 is False and settings.enable_tikhovodie273_art is False
    assert all(k in profile['enabled_scope'] for k in ('enable_depth288','enable_tikhovodie268'))
    monkeypatch.setattr(settings,'app_env','production')
    for name in profile['deferred_flags']:monkeypatch.setattr(settings,name,False)
    for name in ('enable_fate213_relic','enable_fate210_last_ferry','enable_owner_reset211a','enable_owner_reset211b'):monkeypatch.setattr(settings,name,False)
    for name in ('enable_adventure164','five_sparks153_enabled','enable_depth284','enable_world_stories227'):monkeypatch.setattr(settings,name,True)
    monkeypatch.setattr(settings,'fate201_secret','synthetic-local-only-deterministic-secret')
    off=a.catalogue({});assert city.ID not in off
    for b,d in ((False,False),(True,False),(False,True),(True,True)):
        monkeypatch.setattr(settings,'enable_depth288',b);monkeypatch.setattr(settings,'enable_tikhovodie268',d);fate_release_readiness()
        cat=a.catalogue({});assert (city.ID in cat)==d
        s='ADV_164_01_EXTRA_SEAT';assert any(x['id'].startswith('X288_') for x in cat[s]['scenes'])==b
    for forbidden in ('enable_tikhovodie273_art','enable_custody286','enable_village299','enable_difficulty260'):
        with monkeypatch.context() as m:
            m.setattr(settings,forbidden,True)
            with pytest.raises(HTTPException) as e:fate_release_readiness()
            assert e.value.status_code==503
