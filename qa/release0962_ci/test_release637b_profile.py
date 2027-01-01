import json
from fastapi import HTTPException
from app.core.config import settings
from app.main import fate_release_readiness
import pytest

def test_production_B_scope_only(monkeypatch):
    profile=json.loads((settings.game_data_dir/'release096_profile.json').read_text())
    assert 'enable_depth288' in profile['enabled_scope'] and 'enable_depth288' not in profile['deferred_flags']
    assert settings.enable_depth288 is False
    monkeypatch.setattr(settings,'app_env','production')
    for name in profile['deferred_flags']: monkeypatch.setattr(settings,name,False)
    for name in ('enable_fate213_relic','enable_fate210_last_ferry','enable_owner_reset211a','enable_owner_reset211b'):monkeypatch.setattr(settings,name,False)
    fate_release_readiness()
    monkeypatch.setattr(settings,'enable_depth288',True)
    fate_release_readiness()
    for name in ('enable_tikhovodie268','enable_tikhovodie273_art','enable_custody286','enable_village299','enable_difficulty260'):
        with monkeypatch.context() as isolated:
            isolated.setattr(settings,name,True)
            with pytest.raises(HTTPException) as exc:fate_release_readiness()
            assert exc.value.status_code==503
