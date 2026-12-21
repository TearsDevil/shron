"""Verify the four owner-approved release derivatives, also in the Vite build."""
import argparse
import hashlib
import json
from pathlib import Path

NAMES = {"spark-lit", "spark-empty", "navi-aura", "rite-glow"}
parser = argparse.ArgumentParser()
parser.add_argument("--dist", type=Path)
args = parser.parse_args()
root = Path("frontend/src/sparks153/art045")
assert {p.name for p in root.iterdir()} == {"manifest.json", *(n + ".webp" for n in NAMES)}
manifest = json.loads((root / "manifest.json").read_text())
assert set(manifest) == NAMES
for name, meta in manifest.items():
    file = root / (name + ".webp")
    data = file.read_bytes()
    assert data[:4] == b"RIFF" and data[8:12] == b"WEBP", name
    assert len(data) == meta["bytes"]
    assert hashlib.sha256(data).hexdigest() == meta["webp_sha256"]
    if args.dist:
        candidates = list((args.dist / "assets").glob(name + "-*.webp"))
        assert len(candidates) == 1 and candidates[0].read_bytes() == data, name
print("SHR-ART-045: 4 approved WebP verified" + (" in compiled client" if args.dist else ""))
