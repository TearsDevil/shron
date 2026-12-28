"""Release review policy for exact 0.9.4. No publishing or deploying."""
import hashlib
import json
from pathlib import PurePosixPath

BASE = "4ad3f4a4293a2fb63273f232a7c5f191412ef9dc"
BASE_TREE = "8bf0774d6176eb0d6a9fa76c9e948d0f04dfb68e"
MANIFEST = "RELEASE_094_MANIFEST.json"
WORKFLOW = ".github/workflows/shron094-release.yml"
ASSET_ROOT = "frontend/public/assets/"
ART_MANIFESTS = ("qa/art245/manifest.json", "qa/art246/manifest.json",
                 "qa/art245d/manifest.json", "qa/art247/manifest.json")
PROTECTED = ("backend/alembic", "ops", "backend/app/core/campaign228.py",
             "backend/app/core/release_schema086.py",
             "backend/app/api/owner_reset211a.py", "backend/app/domains/auth/telegram.py",
             "qa/release228/publication228.json", "game_data/road_stories_234_source.json",
             "qa/road233/packaging.json", "qa/night234t/manifest.json",
             "qa/release234w/private_assets.json")
RAW_SUFFIXES = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".psd", ".xcf", ".zip",
                ".bundle", ".7z", ".rar", ".gif", ".bmp", ".svg", ".mp4", ".mov",
                ".wav", ".mp3", ".flac", ".ogg", ".log", ".sqlite", ".db", ".patch"}
PRIVATE_BYTES = (b"libfile"+b"_", b"drive."+b"google.com", b"/workspace"+b"/scratch/",
                 b"potapovalexandr999"+b"@gmail.com", b"download_"+b"url", b"completion_"+b"token")
ART_FIELDS = {"file", "bytes", "sha256", "width", "height", "mode", "id", "scene"}
ART_HEADER = {"scope", "approvedForPublic", "count", "bytes", "webpCount", "layoutCount",
              "frames", "anchor", "minTransparentMargin", "masterSha256", "itemCodes",
              "nodeMappings", "spriteAvailable", "spriteAtlasAvailable", "walkSvgIncluded",
              "base", "items"}
NEW_ART_COUNT = 66
NEW_LAYOUT_COUNT = 1

def sha(data):
    return hashlib.sha256(data).hexdigest()

def canonical(data):
    return (json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode()

def under(path, prefix):
    return path == prefix or path.startswith(prefix + "/")

def protected(path):
    return any(under(path,p) for p in PROTECTED)

def is_private(path):
    return (path == "PROJECT_STATE.md" or path.startswith("docs/") or
            any(under(path, f"qa/{pack}/evidence") for pack in ("buffy245", "buffy246", "buffy247", "art247")) or
            path in {"qa/buffy245/README.md","qa/buffy246/README.md","qa/buffy247/README.md",
                     "qa/buffy245/balance.json","qa/buffy245/visual_results.json","qa/buffy246/visual_results.json",
                     "qa/buffy247/balance.json","qa/buffy247/visual_results.json",
                     "qa/buffy246/source-intake.json","qa/art245/verify.py",
                     "qa/art245d/verify.py","qa/art246/verify.py","qa/art247/verify.py",
                     "qa/art247/source-intake.json","qa/release247/prepare_clean.py"} or
            path.startswith("qa/release247/evidence/"))

def allowed_runtime(path):
    if path == MANIFEST or protected(path) or is_private(path):
        return False
    if path.startswith(ASSET_ROOT):
        return path.startswith((ASSET_ROOT+"buffy245/",ASSET_ROOT+"buffy246/"))
    if path in {"Dockerfile","Dockerfile.dockerignore","CHANGELOG.md",WORKFLOW,
                "backend/pyproject.toml","frontend/package.json","frontend/package-lock.json",
                "game_data/materials_genes.json"}:
        return True
    if path in ART_MANIFESTS:
        return True
    if path.startswith(("backend/app/","backend/tests/","frontend/src/","frontend/build/",
                        "game_data/buffy245/","game_data/buffy246/","qa/release247/")):
        return PurePosixPath(path).suffix.lower() not in RAW_SUFFIXES
    if path.startswith(("qa/art245/","qa/art245d/","qa/art246/","qa/art247/",
                         "qa/buffy245/","qa/buffy246/","qa/buffy247/")):
        return PurePosixPath(path).suffix.lower() in {".py",".mjs"} and not is_private(path)
    return False

def project_art_manifest(path, data):
    """Keep only build contract/test data, not private source names or reservation tables."""
    m=json.loads(data)
    if path == "qa/art247/manifest.json":
        # Exact owner-provided manifest is the contract, guards check its exact digest.
        return data
    projected={k:v for k,v in m.items() if k in ART_HEADER}
    projected["files"]=[{k:v for k,v in row.items() if k in ART_FIELDS} for row in m["files"]]
    return canonical(projected)

def validate_text(path,data):
    if PurePosixPath(path).suffix.lower() in RAW_SUFFIXES|{".webp"}:
        raise ValueError(f"Unapproved raw/binary path {path}")
    if any(v in data for v in PRIVATE_BYTES):
        raise ValueError(f"Private pointer in {path}")
    data.decode("utf-8")   # No hidden binary masters.

def art_rows(manifests):
    rows={}
    for path in ART_MANIFESTS:
        m=json.loads(manifests[path])
        if m["approvedForPublic"] is not False:
            raise ValueError(f"{path}: review is not publication approval")
        entries=m["items"] if path=="qa/art247/manifest.json" else m["files"]
        for entry in entries:
            name=("buffy246/" if path=="qa/art247/manifest.json" else "")+entry["file"]
            pp=PurePosixPath(name)
            if pp.is_absolute() or len(pp.parts)!=2 or pp.parts[0] not in {"buffy245","buffy246"}:
                raise ValueError(f"Invalid asset path {name}")
            key=ASSET_ROOT+name
            if key in rows: raise ValueError(f"Duplicate asset {key}")
            kind="layout" if name=="buffy246/sprite-layout.json" else "image"
            if kind=="image" and pp.suffix!=".webp": raise ValueError(f"Not WebP {key}")
            rows[key]={"path":key,"bytes":entry["bytes"],"sha256":entry["sha256"],
                       "kind":kind,"contract":path}
    if sum(r["kind"]=="image" for r in rows.values()) != NEW_ART_COUNT or sum(r["kind"]=="layout" for r in rows.values()) != NEW_LAYOUT_COUNT:
        raise ValueError("Unexpected cumulative 0.9.4 derivative count")
    return rows

def check_art(row,data):
    if len(data)!=row["bytes"] or sha(data)!=row["sha256"]:
        raise ValueError(f"Derivative hash/size differs: {row['path']}")
    if row["kind"]=="image" and (data[:4]!=b"RIFF" or data[8:12]!=b"WEBP"):
        raise ValueError(f"Not WebP: {row['path']}")
    if row["kind"]=="layout":
        layout=json.loads(data)
        if layout["config"]["src"]!="/assets/buffy246/sprite.webp" or len(layout["cells"])!=80:
            raise ValueError("Accepted atlas contract changed")
