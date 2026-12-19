import json

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.static_assets import BuildAssets, client_cache_policy


def static_fixture(dist, manifest=None):
    assets = dist / "assets"
    assets.mkdir()
    for path in ["battlePixi-Abc_123-.js", "mire-Bca123-x.webp", "manual-ZYX987ab.js", "index-Ab123Xy9.html",
                 "mutable.webp", "audio-12345678.mp3", "cards-CBA123xy.css", "private.png"]:
        (assets / path).write_bytes(b"fixture")
    if manifest is not None:
        (dist / ".vite").mkdir()
        (dist / ".vite" / "manifest.json").write_text(json.dumps(manifest),encoding="utf-8")
    app = FastAPI()
    app.middleware("http")(client_cache_policy)
    app.mount("/assets", BuildAssets(dist))
    for path in ("/", "/health", "/v063/mire"):
        app.add_api_route(path, lambda: {"ok": True})
    return TestClient(app)


def test_immutable_requires_build_manifest_and_expected_types(tmp_path):
    client = static_fixture(tmp_path, {
        "battle": {"file": "assets/battlePixi-Abc_123-.js", "assets": ["assets/mire-Bca123-x.webp","assets/mutable.webp","http://example.test/x.webp", "assets/ignored-Ab123Xy9.webp"]},
        "template": {"file": "assets/index-Ab123Xy9.html"},
        "css": {"file": "assets/cards-CBA123xy.css"},
        "audio": {"file": "assets/audio-12345678.mp3"},
    })
    for name in ("battlePixi-Abc_123-.js", "mire-Bca123-x.webp"):
        path = "/assets/" + name
        response = client.get(path)
        assert response.status_code == 200
        assert response.headers["cache-control"] == "public, max-age=31536000, immutable"
        cached = client.get(path, headers={"If-None-Match": response.headers["etag"]})
        assert cached.status_code == 304 and "immutable" in cached.headers["cache-control"]
    for name in ("manual-ZYX987ab.js", "index-Ab123Xy9.html", "mutable.webp", "cards-CBA123xy.css",
                 "audio-12345678.mp3", "private.png", "ignored-Ab123Xy9.webp"):
        response=client.get("/assets/"+name)
        assert response.headers.get("cache-control") == "no-cache"


def test_no_manifest_uses_existing_cache_behavior(tmp_path):
    client = static_fixture(tmp_path)
    assert client.get("/assets/battlePixi-Abc_123-.js").headers["cache-control"] == "no-cache"
    assert client.get("/").headers["cache-control"] == "no-store"
    assert client.get("/health").headers["cache-control"] == "no-store"
    assert "cache-control" not in client.get("/v063/mire").headers
