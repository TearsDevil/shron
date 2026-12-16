from __future__ import annotations

from pathlib import Path
import uuid
import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.core.game_data import GameDataManager
from app.main import app
from app.services.auth_service import issue_session_token, parse_session_token, verify_telegram_init_data


@pytest.mark.asyncio
async def test_game_data_validation_and_reload() -> None:
    repo_game_data = Path(__file__).resolve().parents[2] / "game_data"
    mgr = GameDataManager(data_dir=repo_game_data)
    snap = await mgr.reload(trigger="test")
    assert snap.balance.meta.version == "0.5.14"
    assert "knotted_cudgel" in snap.recipes_riddles.recipes
    assert "riddle_cudgel" in snap.recipes_riddles.riddles
    assert len(snap.revision_hash) == 16


def test_session_token_roundtrip() -> None:
    uid = uuid.uuid4()
    token = issue_session_token(uid)
    parsed = parse_session_token(token)
    assert parsed == uid


def test_telegram_init_data_rejects_invalid() -> None:
    with pytest.raises(Exception):
        verify_telegram_init_data("invalid_query_string", "123456:ABCDEF")


def test_health_and_admin_auth() -> None:
    with TestClient(app) as client:
        res = client.get("/health")
        assert res.status_code == 200
        assert res.json()["status"] == "ok"

        bad = client.post("/admin/reload-config", headers={"X-Admin-Token": "wrong"})
        assert bad.status_code == 403

        good = client.post("/admin/reload-config", headers={"X-Admin-Token": settings.admin_reload_token})
        assert good.status_code == 200
        assert good.json()["status"] == "reloaded"
