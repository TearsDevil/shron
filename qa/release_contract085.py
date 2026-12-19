"""Reject drift between release metadata, the API, client, and migration."""
import ast
import json
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
def read(path):
    return (ROOT / path).read_text(encoding="utf-8")

def main():
    release = json.loads(read("RELEASE_MANIFEST.json"))
    package = json.loads(read("frontend/package.json"))
    lock = json.loads(read("frontend/package-lock.json"))
    backend = tomllib.loads(read("backend/pyproject.toml"))
    version = release["version"]
    assert version == package["version"] == lock["version"] == lock["packages"][""]["version"] == backend["project"]["version"], "package/release version mismatch"
    tree = ast.parse(read("backend/app/main.py"))
    app = next(n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "FastAPI")
    assert version == ast.literal_eval(next(k.value for k in app.keywords if k.arg == "version")), "API/release version mismatch"
    migration_path = ROOT / "backend/alembic/versions"
    migrations = {}
    for p in migration_path.glob("*.py"):
        meta = {}
        for n in ast.parse(p.read_text(encoding="utf-8")).body:
            if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) and n.targets[0].id in {"revision", "down_revision"}:
                meta[n.targets[0].id] = ast.literal_eval(n.value)
        if "revision" in meta:
            migrations[meta["revision"]] = meta.get("down_revision")
    head = set(migrations) - set(migrations.values())
    assert head == {release["revision"]}, f"declared schema differs from migration head: {head}"
    ready = next(n for n in ast.walk(tree) if isinstance(n, ast.AsyncFunctionDef) and n.name == "ready")
    assert any(isinstance(n, ast.Constant) and n.value == release["revision"] for n in ast.walk(ready)), "API readiness/release schema mismatch"
    print(f"Release contract: {version}, {release['revision']}")

if __name__ == "__main__":
    main()
