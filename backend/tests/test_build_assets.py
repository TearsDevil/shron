import mimetypes
import json

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.static_assets import BuildAssets, client_cache_policy


def static_fixture(dist, manifest=None, content=None):
    assets = dist / "assets"
    assets.mkdir()
    for path in ["battlePixi-Abc_123-.js", "mire-Bca123-x.webp", "manual-ZYX987ab.js", "index-Ab123Xy9.html",
                 "mutable.webp", "audio-12345678.mp3", "cards-CBA123xy.css", "private.png"]:
        (assets / path).write_bytes(b"fixture")
    (assets / "live127").mkdir()
    (assets / "live127" / "foe-0.webp").write_bytes(b"fixture")
    (assets / "live127" / "foe.json").write_bytes(b"{}")
    if manifest is not None:
        (dist / ".vite").mkdir()
        (dist / ".vite" / "manifest.json").write_text(json.dumps(manifest),encoding="utf-8")
    if content is not None:
        (dist / ".vite").mkdir(exist_ok=True)
        (dist / ".vite" / "content-assets147.json").write_text(json.dumps(content),encoding="utf-8")
    app = FastAPI()
    app.middleware("http")(client_cache_policy)
    app.mount("/assets", BuildAssets(dist))
    for path in ("/", "/health", "/v063/mire"):
        app.add_api_route(path, lambda: {"ok": True})
    return TestClient(app)


def test_immutable_requires_build_manifest_and_expected_types(tmp_path):
    client = static_fixture(tmp_path, {
        "battle": {"file": "assets/battlePixi-Abc_123-.js", "css": ["assets/cards-CBA123xy.css"], "assets": ["assets/mire-Bca123-x.webp","assets/mutable.webp","http://example.test/x.webp", "assets/ignored-Ab123Xy9.webp"]},
        "template": {"file": "assets/index-Ab123Xy9.html"},
        "audio": {"file": "assets/audio-12345678.mp3"},
    })
    for name in ("battlePixi-Abc_123-.js", "mire-Bca123-x.webp", "cards-CBA123xy.css"):
        path = "/assets/" + name
        response = client.get(path)
        assert response.status_code == 200
        assert response.headers["cache-control"] == "public, max-age=31536000, immutable"
        cached = client.get(path, headers={"If-None-Match": response.headers["etag"]})
        assert cached.status_code == 304 and "immutable" in cached.headers["cache-control"]
    for name in ("manual-ZYX987ab.js", "index-Ab123Xy9.html", "mutable.webp",
                 "audio-12345678.mp3", "private.png", "ignored-Ab123Xy9.webp"):
        response=client.get("/assets/"+name)
        assert response.headers.get("cache-control") == "no-cache"


def test_no_manifest_uses_existing_cache_behavior(tmp_path):
    client = static_fixture(tmp_path)
    assert client.get("/assets/battlePixi-Abc_123-.js").headers["cache-control"] == "no-cache"
    assert client.get("/").headers["cache-control"] == "no-store"
    assert client.get("/health").headers["cache-control"] == "no-store"
    assert "cache-control" not in client.get("/v063/mire").headers


def test_webp_type_does_not_depend_on_os_mime_database(tmp_path, monkeypatch):
    # Reproduce python:3.12-slim without a system entry for WebP.
    original = mimetypes.guess_type

    def missing_webp(path, *args, **kwargs):
        if str(path).lower().endswith(".webp"):
            return None, None
        return original(path, *args, **kwargs)

    monkeypatch.setattr(mimetypes, "guess_type", missing_webp)
    client = static_fixture(tmp_path)
    for endpoint, headers, status in (
        ("/assets/mutable.webp", {}, 200),
        ("/assets/mutable.webp", {"Range": "bytes=0-2"}, 206),
        ("/assets/missing.webp", {}, 404),
    ):
        response = client.get(endpoint, headers=headers)
        assert response.status_code == status
        assert (response.headers.get("content-type") == "image/webp") is (status != 404)
    assert client.head("/assets/mutable.webp").headers["content-type"] == "image/webp"

def test_versioned_art_has_bounded_freshness(tmp_path):
    client = static_fixture(tmp_path)
    for endpoint in ("/assets/live127/foe-0.webp", "/assets/live127/foe.json"):
        response = client.get(endpoint)
        assert response.status_code == 200
        cache = "public, max-age=300, must-revalidate"
        assert response.headers["cache-control"] == cache
        cached = client.get(endpoint, headers={"If-None-Match": response.headers["etag"]})
        assert cached.status_code == 304
        assert cached.headers["cache-control"] == cache
    missing = client.get("/assets/live127/not-found.webp")
    assert missing.status_code == 404 and "max-age" not in missing.headers.get("cache-control", "")


def test_content_alias_mime_range_and_wrong_revision(tmp_path):
    digest="ab"*12
    client=static_fixture(tmp_path,content={"assets/live127/foe-0.webp":digest,
        "assets/live127/foe.json":digest,"assets/audio-12345678.mp3":digest,
        "assets/../private.png":digest,"assets/mutable.webp":"bad"})
    base="/assets/by-content/"+digest+"/assets/"
    for file,mime in [("live127/foe-0.webp","image/webp"),("live127/foe.json","application/json"),
                      ("audio-12345678.mp3","audio/mpeg")]:
        result=client.get(base+file)
        untouched=client.get("/assets/"+file)
        assert result.status_code==200 and result.content==untouched.content
        assert result.headers["cache-control"]=="public, max-age=31536000, immutable"
        assert result.headers["content-type"]==mime
        assert client.head(base+file).headers["content-type"]==mime
        assert client.get(base+file,headers={"If-None-Match":result.headers["etag"]}).status_code==304
    partial=client.get(base+"audio-12345678.mp3",headers={"Range":"bytes=1-2"})
    assert partial.status_code==206 and partial.content==b"ix"
    assert partial.headers["content-range"]=="bytes 1-2/7"
    for wrong in (base.replace(digest,"cd"*12)+"live127/foe-0.webp",base+"mutable.webp",
                  base+"../private.png",base+"missing.webp"):
        response=client.get(wrong)
        assert response.status_code==404 and response.headers["cache-control"]=="no-store"
