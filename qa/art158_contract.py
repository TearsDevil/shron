"""Approved public derivatives only; verify the manifest and content addresses."""
import hashlib
import json
from pathlib import Path
import re
import struct

root=Path(__file__).resolve().parents[1]
folder=root/"frontend/public/assets/art158"
manifest=json.loads((folder/"manifest.json").read_text())
kinds={"arrival","hunt","boss","death","return","rare","discovery","craft","victory","legend"}
assert manifest["pack"]=="SHR-ART-067"
assert set(manifest["assets"])==kinds
assert {p.name for p in folder.iterdir()}=={"manifest.json",*(f"{k}.webp" for k in kinds)}
total=0
for kind, entry in manifest["assets"].items():
    assert set(entry)=={"file","width","height","bytes","sha256"}
    assert entry["file"]==f"{kind}.webp"
    data=(folder/entry["file"]).read_bytes()
    assert data[:4]==b"RIFF" and data[8:12]==b"WEBP"
    assert data[12:16]==b"VP8X" and data[20]&0x10, "alpha required"
    assert (int.from_bytes(data[24:27],"little")+1,int.from_bytes(data[27:30],"little")+1)==(128,128)
    assert (entry["width"],entry["height"])==(128,128)
    assert hashlib.sha256(data).hexdigest()==entry["sha256"]
    assert entry["bytes"]==len(data)
    total+=len(data)
assert manifest["total_bytes"]==total<100_000
release=json.loads((root/"RELEASE_MANIFEST.json").read_text())["chronicle158"]["art067"]
assert release["webp"]==10 and release["bytes"]==total and not release["migration_required"]
shipped=(root/"frontend/src/chronicle158/marks.ts").read_text()
assert set(re.findall(r'"([a-z]+)"', shipped))==kinds
assert r"art158\/" in (root/"frontend/build/contentAssets147.mjs").read_text()
print(f"SHR-ART-067: {len(kinds)} transparent 128px WebPs, {total} bytes, all hashes verified.")
