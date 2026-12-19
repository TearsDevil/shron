"""Public contract for the optionally staged SHR-DEV-102 preview artwork."""
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
read = lambda name: (ROOT / name).read_text(encoding="utf-8")
manifest = read("docs/SHRON_102_LOCAL_ASSETS.sha256")
landmarks = read("frontend/src/ui/world102Art.ts")
combat = read("frontend/src/combat061/Battle098.tsx")
catalog = read("game_data/expeditions_045.json")
assets = {}
for row in manifest.splitlines():
    match = re.fullmatch(r"([a-f0-9]{64}) {2}((map|combat)/([a-z0-9_]+)\.webp)", row)
    assert match, row
    _, relative, group, stem = match.groups()
    assert stem not in assets, relative
    assets[stem] = group
ids = dict(re.findall(r'\["(REG_045_[A-Z_]+)",\s*make\("([a-z0-9_]+)"', landmarks))
assert len(ids) == 6 and all('"'+route+'"' in catalog for route in ids), ids
assert set(ids.values()) == {stem for stem,path in assets.items() if path == "map"}
assert {e for e in re.findall(r'\b(\w+):"\d\d_\w+"', combat)} == {"poisoned", "cursed", "exposed"}
assert set(re.findall(r'\w+:"(\d\d_\w+)"', combat)) == {stem for stem,path in assets.items() if path == "combat"}
assert 'VITE_SHRON_ART102' in landmarks and 'VITE_SHRON_ART102' in combat
assert subprocess.check_output(["git","ls-files","--","frontend/public/assets/102-private"],cwd=ROOT) == b""
print("ART-102 contract: six existing routes, three server effect IDs, no unpublished art tracked.")
