from sqlalchemy.engine import make_url

from app.core.config import settings
from app.domains.world import mire063, ridge067


def test_release_guard_preserves_existing_routes_and_blocks_new_ones(monkeypatch):
    def configure(**fields):
        for k, v in fields.items():
            monkeypatch.setattr(settings, k, v)
    live = make_url("postgresql+asyncpg://test@example.invalid/temporary")
    qa = make_url("postgresql+asyncpg://test@127.0.0.1/shron_mire063_ridge067")
    raw = {mire063.KEY: dict(status="complete", atHut=True, readyForNext=True,
            decision="restore", defeated=[mire063.BOSS])}
    configure(app_env="production", enable_ridge067=True, enable_ridge067_live=True,
              ridge067_mode="on", bot_token="isolated-test-value",
              secret_key="not-a-production-secret-local-function-test-only")
    assert ridge067.entry_flags(raw, live) == {"canOpen": True, "mustResume": False}
    assert not ridge067.isolated(qa)
    assert ridge067.entry_flags({}, live) is None
    for mode in ("off", "drain"):
        configure(ridge067_mode=mode)
        assert ridge067.entry_flags(raw, live) is None
        assert ridge067.runtime_mode({**raw, ridge067.KEY: dict(step="supply")}, live) is None
        for step in ("paused", "report", "complete"):
            saved = {**raw, ridge067.KEY: dict(step=step)}
            assert ridge067.runtime_mode(saved, live) == "drain"
            assert ridge067.entry_flags(saved, live)["canOpen"]
        assert ridge067.entry_flags({**raw, ridge067.KEY: dict(step="battle", away=True)}, live)["mustResume"]
    configure(app_env="development")
    assert ridge067.runtime_mode({}, qa) == "on"
    assert ridge067.runtime_mode(raw, live) is None
