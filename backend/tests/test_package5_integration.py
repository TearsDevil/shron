from __future__ import annotations
import hashlib
import hmac
import json
import os
import asyncio
from datetime import datetime, timedelta, timezone
import time
import urllib.parse
import uuid
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from app.core.config import settings
from app.core.database import get_db
from app.models.game import Character
from sqlalchemy import update
from app.core.game_data import game_data_manager
from app.main import app
def _build_signed_init_data(tg_id: int, first_name: str, bot_token: str) -> str:
    user_json = json.dumps({"id": tg_id, "first_name": first_name}, separators=(",", ":"))
    params = {
        "auth_date": str(int(time.time())),
        "query_id": "AAHdF6IQAAAAAN0XohDhrOrc",
        "user": user_json,
    }
    data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(params.items()))
    secret_key = hmac.new(b"WebAppData", bot_token.encode("utf-8"), hashlib.sha256).digest()
    signature = hmac.new(
        secret_key, data_check_string.encode("utf-8"), hashlib.sha256
    ).hexdigest()
    params["hash"] = signature
    return urllib.parse.urlencode(params)
@pytest.fixture()
async def test_client():
    url = os.getenv("SHRON_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Укажите SHRON_TEST_DATABASE_URL для отдельной тестовой базы PostgreSQL с миграциями")
    engine = create_async_engine(settings.use_async_postgres_driver(url))
    sessions = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    async def override_get_db():
        async with sessions() as session:
            yield session
    app.dependency_overrides[get_db] = override_get_db
    await game_data_manager.reload(trigger="pytest")
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
            yield client, sessions
    finally:
        app.dependency_overrides.clear()
        await engine.dispose()


@pytest.mark.asyncio
async def test_telegram_auth_signature_and_persistence(test_client, monkeypatch) -> None:
    test_client, _ = test_client
    tg_id = uuid.uuid4().int % 2**52
    monkeypatch.setattr(settings, "bot_token", "123456:TEST_BOT_TOKEN")
    monkeypatch.setattr(settings, "app_env", "production")
    # 1. Поддельный initData должен быть отклонён
    bad_res = await test_client.post(
        "/auth/telegram",
        json={"init_data": "auth_date=1700000000&user=%7B%22id%22%3A777%7D&hash=deadbeef"},
    )
    assert bad_res.status_code in (401, 403)
    # 2. Валидный подписанный initData создаёт игрока и избу
    signed = _build_signed_init_data(tg_id, "Добрыня", "123456:TEST_BOT_TOKEN")
    ok_res = await test_client.post("/auth/telegram", json={"init_data": signed})
    assert ok_res.status_code == 200
    body = ok_res.json()
    token = body["access_token"]
    assert body["snapshot"]["me"]["name"] == "Добрыня"
    assert body["snapshot"]["me"]["onboarding_step"] == 0
    # 3. Повторный вход того же игрока восстанавливает сохранённое состояние, а не создаёт дубль
    second_res = await test_client.post("/auth/telegram", json={"init_data": signed})
    assert second_res.status_code == 200
    assert second_res.json()["snapshot"]["me"]["id"] == body["snapshot"]["me"]["id"]
    snap_res = await test_client.get(
        "/hut/snapshot", headers={"Authorization": f"Bearer {token}"}
    )
    assert snap_res.status_code == 200
@pytest.mark.asyncio
async def test_anti_duplication_and_onboarding_flow(test_client, monkeypatch) -> None:
    test_client, sessions = test_client
    monkeypatch.setattr(settings, "app_env", "development")
    auth = await test_client.post(
        "/auth/telegram",
        json={"init_data": "", "dev_tg_id": uuid.uuid4().int % 2**52, "dev_name": "Ратибор"},
    )
    assert auth.status_code == 200
    headers = {"Authorization": f"Bearer {auth.json()['access_token']}"}
    # Шаг 0 -> 1: Растопка печи снимает Озноб и начисляет черту характера
    stove_1 = await test_client.post(
        "/hut/onboarding/stoke-stove", json={"choice": "DARING"}, headers=headers
    )
    assert stove_1.status_code == 200
    me_after_stove = stove_1.json()["snapshot"]["me"]
    assert me_after_stove["has_chill"] is False
    assert me_after_stove["onboarding_step"] == 1
    daring_before = me_after_stove["traits"]["DARING"]
    # Повторная растопка печи не должна повторно продвигать шаг или накручивать черту
    stove_dup = await test_client.post(
        "/hut/onboarding/stoke-stove", json={"choice": "DARING"}, headers=headers
    )
    assert stove_dup.status_code in (400, 409)
    snap_check = await test_client.get("/hut/snapshot", headers=headers)
    assert snap_check.json()["me"]["traits"]["DARING"] == daring_before
    # Попытка забрать награду за разведку до старта разведки должна блокироваться
    early_claim = await test_client.post("/hut/onboarding/claim-scout", headers=headers)
    assert early_claim.status_code in (400, 409)

    assert daring_before == 1
    assert (await test_client.post("/hut/onboarding/start-scout", headers=headers)).status_code == 200
    assert (await test_client.post("/hut/onboarding/claim-scout", headers=headers)).status_code == 400
    async with sessions() as session:
        await session.execute(update(Character).where(
            Character.id == uuid.UUID(me_after_stove["id"])
        ).values(expedition_ends_at=datetime.now(timezone.utc) - timedelta(seconds=1)))
        await session.commit()
    claims = await asyncio.gather(*[
        test_client.post("/hut/onboarding/claim-scout", headers=headers) for _ in range(2)
    ])
    assert sorted(r.status_code for r in claims) == [200, 400]
    assert (await test_client.post("/hut/onboarding/unlock-hatch", headers=headers)).json()["snapshot"]["me"]["onboarding_step"] == 3
    crafts = await asyncio.gather(*[
        test_client.post("/hut/onboarding/first-craft", headers=headers) for _ in range(2)
    ])
    assert sorted(r.status_code for r in crafts) == [200, 409]
    crafted = next(r.json() for r in crafts if r.status_code == 200)
    assert crafted["result"]["item"]["template_code"] == "knotted_cudgel"
    assert crafted["snapshot"]["me"]["onboarding_step"] == 4
    contribution = await test_client.post("/hut/onboarding/contribute", headers=headers, json={"target": "DOOR"})
    assert contribution.status_code == 200
    assert contribution.json()["snapshot"]["me"]["onboarding_step"] == 5
    assert (await test_client.post("/hut/onboarding/start-scout", headers=headers)).status_code == 400
