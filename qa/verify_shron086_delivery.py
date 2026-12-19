"""Prove the stock local release server actually delivers the two approved packs."""
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

ORIGIN = "http://127.0.0.1:58084"
QA = Path(__file__).resolve().parent


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def check(item):
    path, entry = item
    if not path.endswith(".webp") or not all(
        char in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_/." for char in path
    ) or not all(part not in ("", ".", "..") for part in path.split("/")):
        raise ValueError(f"Unexpected manifest path: {path!r}")
    url = f"{ORIGIN}/assets/{path}"
    # Local-only HTTP and no redirects: this test must never query production.
    with build_opener(ProxyHandler({}), NoRedirect()).open(url, timeout=15) as result:
        body = result.read(entry["bytes"] + 1)
        assert result.status == 200 and result.headers.get_content_type() == "image/webp", path
        assert (len(body), hashlib.sha256(body).hexdigest()) == (entry["bytes"], entry["sha256"]), path
    with build_opener(ProxyHandler({}), NoRedirect()).open(Request(url, headers={"Range": "bytes=0-11"}), timeout=15) as part:
        assert part.status == 206 and part.headers.get_content_type() == "image/webp", path
        assert part.headers["Content-Range"] == f"bytes 0-11/{entry['bytes']}", path
        assert part.read(13) == body[:12], path


def main():
    old, new = (
        json.loads((QA / f"shron{version}_assets_manifest.json").read_text())["files"]
        for version in ("083", "086")
    )
    assert (len(old), len(new)) == (44, 26) and not old.keys() & new.keys()
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(check, (old | new).items()))
    for forbidden in ("bestiary084-private/encounter_forest_hound.webp",):
        try:
            with build_opener(ProxyHandler({}), NoRedirect()).open(f"{ORIGIN}/assets/{forbidden}", timeout=15):
                raise AssertionError(f"Unexpected asset: {forbidden}")
        except HTTPError as error:
            assert error.code == 404, forbidden
    print("Approved WebP delivered: 44 prior + 26 new, full and partial MIME, SHA-256 and size")


if __name__ == "__main__":
    main()
