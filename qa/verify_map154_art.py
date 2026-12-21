"""Release verification of the six owner-approved SHR-ART-048 derivatives."""
import argparse
import hashlib
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("--root", type=Path, default=Path("frontend/public/assets/102-private"))
args = p.parse_args()
manifest = Path(__file__).with_name("map154_art_assets.sha256")
entries = {name: digest for digest, name in (line.split() for line in manifest.read_text().splitlines())}
assert len(entries) == 6 and all(name.startswith("map/") and name.endswith(".webp") for name in entries)
assert {q.relative_to(args.root).as_posix() for q in args.root.rglob("*") if q.is_file()} == set(entries)
for name, expected in entries.items():
    body = (args.root / name).read_bytes()
    assert body[:4] == b"RIFF" and body[8:12] == b"WEBP" and hashlib.sha256(body).hexdigest() == expected, name
print("SHR-ART-048: exactly six approved map derivatives match PR 76")
