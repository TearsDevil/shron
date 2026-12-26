"""Only build-proven content-addressed JS/CSS/WebP get an immutable lease."""
import json
import re
from pathlib import Path

from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException

_ART = re.compile(r"(?:live(?:117|118|119|121|126|127|134)|world078-private|travel081-private|inventory080-private|041|0510|0511|0512|0519|052|0520|055|056|057|071)/[A-Za-z0-9._/-]+\.(?:png|jpe?g|webp|svg|json)")

# Vite appends its content hash, not a public directory's version label.
_HASHED = re.compile(r"assets/[A-Za-z0-9._-]+-[A-Za-z0-9_-]{8}\.(?:js|css|webp)")


def _hashed_build_assets(dist: Path) -> frozenset[str]:
    try:
        manifest = json.loads((dist / ".vite" / "manifest.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return frozenset()
    if not isinstance(manifest, dict):
        return frozenset()
    files: set[str] = set()
    for entry in manifest.values():
        if not isinstance(entry, dict):
            continue
        main = entry.get("file")
        assets = entry.get("assets")
        css = entry.get("css")
        for path in [main, *(assets if isinstance(assets, list) else []), *(css if isinstance(css, list) else [])]:
            if isinstance(path, str) and _HASHED.fullmatch(path):
                files.add(path.removeprefix("assets/"))
    return frozenset(files)


_MEDIA147 = re.compile(r"[A-Za-z0-9._/-]+\.(?:png|jpe?g|webp|svg|mp3|ogg|woff2?|json)", re.I)
_DIGEST147 = re.compile(r"[0-9a-f]{24}")


def _content_assets147(dist: Path) -> dict[str, str]:
    try:
        index = json.loads((dist / ".vite" / "content-assets147.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(index, dict):
        return {}
    result = {}
    for key, digest in index.items():
        name = key.removeprefix("assets/")
        if (key.startswith("assets/") and _MEDIA147.fullmatch(name)
                and all(part not in {"", ".", ".."} for part in name.split("/"))
                and isinstance(digest, str) and _DIGEST147.fullmatch(digest)):
            result[f"by-content/{digest}/{key}"] = name
    return result


class BuildAssets(StaticFiles):
    def __init__(self, dist: Path):
        super().__init__(directory=dist / "assets")
        self.immutable_paths = _hashed_build_assets(dist)
        self.content_paths147 = _content_assets147(dist)

    async def get_response(self, path, scope):
        source = self.content_paths147.get(path)
        if path.startswith("by-content/") and source is None:
            raise HTTPException(404, "Asset revision not found", headers={"Cache-Control": "no-store"})
        response = await super().get_response(source or path, scope)
        # Slim images may lack the system MIME entry. Keep range and cache semantics.
        if response.status_code in {200, 206}:
            mime = {".webp":"image/webp", ".mp3":"audio/mpeg", ".ogg":"audio/ogg",
                    ".woff2":"font/woff2", ".json":"application/json"}.get(Path(path).suffix.lower())
            if mime:
                response.headers["Content-Type"] = mime
        if (source is not None or path in self.immutable_paths) and response.status_code in {200, 206, 304}:
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        elif response.status_code in {200, 206, 304} and _ART.fullmatch(path):
            # Version-labelled public art is not content-addressed. Bound freshness
            # so replacements or a rollback do not leave long-lived stale assets.
            response.headers["Cache-Control"] = "public, max-age=300, must-revalidate"
        return response


async def client_cache_policy(request, call_next):
    response = await call_next(request)
    path = request.url.path
    if path in ("/", "/index.html", "/health", "/ready"):
        response.headers["Cache-Control"] = "no-store"
    elif path.startswith("/auth/") or request.headers.get("authorization"):
        # Preserve the endpoint's stronger/exact private policy, adding one
        # only if it has no no-store directive. Never make an authenticated
        # game projection cacheable across generations.
        current = response.headers.get("Cache-Control", "")
        directives = {part.strip().lower() for part in current.split(",")}
        if "no-store" not in directives or "public" in directives:
            response.headers["Cache-Control"] = "private, no-store"
    elif path.startswith("/assets/"):
        response.headers.setdefault("Cache-Control", "no-cache")
    return response
