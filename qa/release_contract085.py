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
    if version.split("+", 1)[0] in {"0.7.7", "0.7.8", "0.7.9", "0.7.10", "0.7.11", "0.7.12", "0.7.13", "0.7.15", "0.7.16", "0.7.17", "0.7.18", "0.7.19", "0.7.20", "0.7.21", "0.7.22", "0.7.23", "0.7.24", "0.7.25", "0.7.26", "0.7.27", "0.7.28", "0.7.29", "0.7.30", "0.7.31", "0.7.32", "0.7.33", "0.7.34", "0.7.35", "0.7.36", "0.7.37", "0.7.38", "0.7.39", "0.7.40", "0.7.41", "0.7.42", "0.7.43", "0.8.0", "0.8.1", "0.8.2", "0.8.3", "0.8.4", "0.8.5", "0.8.6", "0.8.7", "0.8.8", "0.8.9", "0.8.10", "0.8.11", "0.8.12", "0.8.13", "0.8.14", "0.8.15", "0.8.16", "0.8.17", "0.8.18", "0.8.19", "0.8.20", "0.8.21", "0.8.22", "0.8.23", "0.8.24", "0.8.25", "0.8.26", "0.8.27", "0.8.28", "0.8.29", "0.8.30", "0.8.31", "0.8.32", "0.8.33", "0.8.34", "0.8.35", "0.8.36", "0.8.37", "0.8.38", "0.8.39", "0.8.40", "0.8.41", "0.8.42", "0.8.43", "0.8.44", "0.8.45", "0.8.46", "0.8.47"}:
        hunt = release["hunt"]
        world = ast.parse(read("backend/app/domains/world/hunt087.py"))
        trophies = ast.parse(read("backend/app/domains/world/hunt_trophies088.py"))

        def assignment(tree, key):
            return next(n.value for n in tree.body if isinstance(n, ast.Assign) and
                        any(isinstance(t, ast.Name) and t.id == key for t in n.targets))

        assert hunt["daily_attempt_cap"] == ast.literal_eval(assignment(world, "DAILY_CAP"))
        assert hunt["pity_win"] == ast.literal_eval(assignment(trophies, "GUARANTEED_AT"))
        assert hunt["trophy_species"] == len(assignment(trophies, "TROPHIES").keys)
        route = ast.parse(read("backend/app/api/hunt_087.py"))
        calls = {ast.unparse(n.func) for n in ast.walk(route) if isinstance(n, ast.Call)}
        assert hunt["trophy_items_enabled"] == ("trophies.settle" in calls)
        assert any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "ZoneInfo" and
                   isinstance(n.args[0], ast.Constant) and n.args[0].value == hunt["daily_timezone"]
                   for n in ast.walk(world))
        if hunt["private_webp_published"]:
            from verify_shron091_assets import main as verify_hunt_assets
            assert verify_hunt_assets(ROOT / "frontend/public/assets") == 0
        else:
            assert not list((ROOT / "frontend/public/assets/hunt088-private").glob("*.webp")), (
                "Unapproved artwork in the release build checkout")
    print(f"Release contract: {version}, {release['revision']}")

if __name__ == "__main__":
    main()
