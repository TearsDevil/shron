"""Allowlist for owner-approved gameplay exports; no original material.
Run from the checkout; workshop pack may be added in the subsequent release.
"""
import json, hashlib, re
from pathlib import Path
root=Path(__file__).resolve().parents[1]
folder=root/"frontend/public/assets"
rarity={"common","uncommon","rare","epic","legendary","mythic","relic"}
workshop={"room.webp","hammer.webp","sparks.webp"}
def checked(p, expected):
    assert set(x.name for x in p.iterdir())==expected|{"manifest.json"}, p
    manifest=json.loads((p/"manifest.json").read_text())
    assert not re.search(r"https?://|drive\.google|\.png|\.jpg",json.dumps(manifest),re.IGNORECASE)
    return manifest
def asset(p,name,meta,alpha=None):
    raw=(p/name).read_bytes()
    assert raw[:4]==b"RIFF" and raw[8:12]==b"WEBP"
    assert len(raw)==meta["bytes"] and hashlib.sha256(raw).hexdigest()==meta["sha256"]
    if alpha:
        assert raw[12:16]==b"VP8X" and raw[20]&0x10, name
    return len(raw)
a=folder/"160-rarity"; b=folder/"160-workshop"
total=0
if a.exists():
    m=checked(a,{k+".webp" for k in rarity})
    assert m["pack"]=="SHR-ART-046" and set(m["assets"])==rarity
    for k,i in m["assets"].items():
        assert i["file"]==k+".webp" and (i["width"],i["height"])==(256,256)
        total+=asset(a,i["file"],i,True)
if b.exists():
    m=checked(b,workshop)
    assert set(m["files"])==workshop and set(m["hotspots"])=={"tools","anvil","grindstone","leather","materials","recipes"}
    assert m["canvas"]==[756,567]
    for name,i in m["files"].items():total+=asset(b,name,i,i["alpha"])
    for h in m["hotspots"].values():assert all(0<=v<=1 for v in [h["x"],h["y"],*h["bounds"]])
assert total<240_000
release=json.loads((root/"RELEASE_MANIFEST.json").read_text())
if release.get("art160"):
    assert release["art160"]["rarity_webp"]==(7 if a.exists() else 0)
    assert release["art160"]["workshop_webp"]==(3 if b.exists() else 0)
print("SHR-160 public WebP verified",total,"bytes")
