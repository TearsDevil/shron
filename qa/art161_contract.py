"""Exact SHR-ART-068 derivative allowlist and catalog identity (no originals)."""
import hashlib
import json
from pathlib import Path
import re
root=Path(__file__).resolve().parents[1]
folder=root/"frontend/public/assets/161-items"
release=json.loads((root/"RELEASE_MANIFEST.json").read_text())
expected={"160_road_coat":("15340","58fe58670a781cb06b074a34ae8da2374b6d1c9cf4d467486181741bc965b52a"),
          "160_wolf_coat":("18936","a46605ddcbe7fd4bd2481003bb32b6919ae9127e677906f4aca0b14d37adb6c8")}
approved=release.get("art161",{}).get("webp",0)
art=(root/"frontend/src/ui/Artwork.tsx").read_text()
if approved:
    assert approved==2
    assert {p.name for p in folder.iterdir()}=={"manifest.json",*(k+".webp" for k in expected)}
    m=json.loads((folder/"manifest.json").read_text())
    assert m["pack"]=="SHR-ART-068" and m["version"]==1
    assert not re.search(r"https?://|drive\.google|\.png|\.jpg",json.dumps(m),re.I)
    assert {row["id"] for row in m["items"]}==set(expected)
    catalog={row["id"]:row for row in json.loads((root/"game_data/equipment160.json").read_text())["items"]}
    for row in m["items"]:
        key=row["id"]; data=(folder/(key+".webp")).read_bytes()
        assert catalog[key]["base"]=="hide_coat" and row["file"]==key+".webp"
        assert data[:4]==b"RIFF" and data[8:16]==b"WEBPVP8X" and data[20]&0x10
        assert (row["width"],row["height"])==(256,256)
        assert len(data)==row["bytes"]==int(expected[key][0])
        assert hashlib.sha256(data).hexdigest()==row["sha256"]==expected[key][1]
        assert f'/assets/161-items/{key}.webp' in art
    assert release["art161"]["bytes"]==34276
else:
    assert not folder.exists()
    assert "/assets/161-items/" not in art
print("SHR-ART-068 approved derivative contract:",approved,"files")
