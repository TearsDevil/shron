"""Public story contract, exercised solely on the disposable Mire PostgreSQL."""
import pytest
from sqlalchemy.engine import make_url

from app.core.config import settings
from app.domains.auth.telegram import bearer_claims
from app.domains.world import mire063 as story
from app.main import mire_readiness
from .test_mire063 import isolated, get, player, post, run, until_bolotnik
from .test_mire060 import game_view
from .test_package5_integration import _build_signed_init_data, test_client

MIRE = "/v063/mire"


async def telegram_headers(client, old, identity):
    login = await client.post("/auth/telegram", json={"init_data":_build_signed_init_data(
        bearer_claims(old["Authorization"])["tg"], "Проверка релиза", settings.bot_token)})
    assert login.status_code == 200, login.text
    data = login.json()
    assert data["snapshot"]["me"]["id"] == str(identity)
    return {"Authorization":f"Bearer {data['access_token']}"}


def configure(monkeypatch, *, mode="on", live=False):
    monkeypatch.setattr(settings, "secret_key", "test-only-signing-key-mire-064-not-a-real-credential")
    monkeypatch.setattr(settings, "bot_token", "123456:LOCAL_TEST_BOT")
    monkeypatch.setattr(settings, "enable_mire063_live", live)
    monkeypatch.setattr(settings, "mire063_mode", mode)


@pytest.mark.asyncio
async def test_live_requires_explicit_opt_in_and_verified_telegram_then_drains(isolated, monkeypatch):
    client,sessions = isolated
    configure(monkeypatch)
    cid, old = await player(client,sessions)
    eligible2, old2 = await player(client,sessions)
    monkeypatch.setattr(settings, "app_env", "production")

    # Production cannot mint a test ID. Ordinary endpoints keep existing sessions valid.
    assert (await client.post("/auth/telegram", json={"dev_tg_id":513})).status_code == 401
    assert (await client.post("/auth/telegram", json={"init_data":"auth_date=0&hash=invalid"})).status_code == 401
    signed = await telegram_headers(client, old, cid)
    signed2 = await telegram_headers(client, old2, eligible2)
    assert (await client.get(MIRE, headers=signed)).status_code == 404
    assert "mireStory" not in await game_view(client,signed)

    monkeypatch.setattr(settings, "enable_mire063_live", True)
    assert (await client.get(MIRE, headers=old)).status_code == 401
    assert (await client.get(MIRE, headers=signed)).json()["viewerId"] == str(cid)
    assert (await game_view(client,signed))["mireStory"] == {"canOpen":True,"mustResume":False}
    v = await until_bolotnik(client,signed,await get(client,signed))
    assert v["status"] == "combat"
    assert (await game_view(client,signed))["mireStory"] == {"canOpen":True,"mustResume":True}
    assert (await client.get(MIRE, headers=signed2)).json()["status"] == "available"
    assert (await client.get(MIRE, headers=signed2)).json().get("combat") is None
    blocked = [
        ("/hut/peddler/trade", {"template_code":"bast"}), ("/hut/community", {"revision":0,"code":"take_branch"}),
        ("/hut/onboarding/unlock-hatch", None), ("/hut/onboarding/stoke-stove",{"choice":"DARING"}),
        ("/night/duty", {"duty":"SLEEP"}), ("/v030/command", {"revision":0,"action":"rest"}),
    ]
    for path, body in blocked:
        resp = await client.post(path, headers=signed, json=body)
        assert resp.status_code == 409, (path, resp.text)
    assert await get(client,signed) == dict(v, commandApplied=False,
                                         combat=dict(v["combat"], commandApplied=False))

    monkeypatch.setattr(settings,"mire063_mode","drain")
    assert (await client.get(MIRE, headers=signed2)).status_code == 404
    assert (await client.post(MIRE+"/command", headers=signed2,
                              json={"revision":0,"action":"investigate"})).status_code == 404
    guarded = await run(client,signed,v,"guard")
    stale = await post(client,signed,v,"guard")
    assert stale.status_code == 200 and not stale.json()["commandApplied"]
    assert stale.json()["revision"] == guarded["revision"]
    assert stale.json()["combat"]["enemy"]["intent"] == guarded["combat"]["enemy"]["intent"]

    # Emergency removal of either switch allows safe exit, never another attempt.
    monkeypatch.setattr(settings,"mire063_mode","off")
    monkeypatch.setattr(settings,"enable_mire063_live",False)
    returned = await run(client,signed,guarded,"retreat")
    assert returned["status"] == "return"
    home = await run(client,signed,returned,"home")
    assert home["atHut"] and home["status"] == "paused"
    assert (await client.get(MIRE, headers=signed)).json()["status"] == "paused"
    repeat = await post(client,signed,returned,"home")
    assert repeat.status_code == 200 and not repeat.json()["commandApplied"]
    assert (await post(client,signed,home,"resume")).status_code == 409
    assert "mireStory" not in await game_view(client,signed)


@pytest.mark.asyncio
async def test_live_locked_until_original_mire_success_and_debrief(isolated, monkeypatch):
    client,sessions = isolated
    configure(monkeypatch, live=True)
    records = [await player(client,sessions,result,stage) for result,stage in [
        ("A_FULL","debrief"), ("C_RETREAT","prepare"), ("D_DEFEAT","prepare"), ("B_PARTIAL","goal"),
    ]]
    monkeypatch.setattr(settings,"app_env","production")
    for pos,(cid,old) in enumerate(records):
        signed = await telegram_headers(client,old,cid)
        state = await get(client,signed)
        assert state["status"] == ("available" if pos == 3 else "locked")
        assert ("mireStory" in await game_view(client,signed)) == (pos == 3)


def test_loopback_only_and_real_application_readiness(monkeypatch):
    configure(monkeypatch)
    valid = make_url("postgresql+asyncpg://tester@127.0.0.1/shron_mire063_qa")
    monkeypatch.setattr(settings,"app_env","development")
    assert story.binding_scope(valid) == "isolated"
    for target in (
        "postgresql+asyncpg://tester@localhost/shron_mire063_qa",
        "postgresql+asyncpg://tester@127.0.0.1/postgres",
        "postgresql+asyncpg://tester@127.0.0.1/shron_mire063_qa?host=example.com",
        "postgresql+asyncpg://tester@192.0.2.1/shron_mire063_qa",
    ):
        assert story.binding_scope(make_url(target)) is None
    monkeypatch.setattr(settings,"enable_mire063_live",True)
    from fastapi import HTTPException
    with pytest.raises(HTTPException) as fail:
        mire_readiness()
    assert fail.value.status_code == 503
    monkeypatch.setattr(settings,"app_env","production")
    assert mire_readiness() == {"mire_story_mode":"on", "mire_story_enabled":True}
    monkeypatch.setattr(settings,"secret_key",type(settings).model_fields["secret_key"].default)
    with pytest.raises(HTTPException) as fail:
        mire_readiness()
    assert fail.value.status_code == 503
