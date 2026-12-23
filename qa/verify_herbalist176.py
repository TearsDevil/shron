"""Verify only the approved derivative assets: bitstream, hash, dimensions, alignment."""
import hashlib
import json
from pathlib import Path
import struct
root=Path(__file__).resolve().parents[1]/"frontend/public/assets/176-herbalist"
manifest=json.loads((root/"manifest.json").read_text())
assert manifest["sceneId"]=="herbalist_4" and manifest["designSize"]==[540,960]
expected={"bg.webp","cauldron-cold.webp","cauldron-hot.webp","healer.webp","shelf.webp"}
assert {p.name for p in root.iterdir()}==expected|{"manifest.json"}
assert {r["file"] for r in manifest["files"]}==expected
def dimensions(data):
    assert data[:4]==b"RIFF" and data[8:12]==b"WEBP"
    assert int.from_bytes(data[4:8],"little")+8==len(data)
    p=12
    while p+8<=len(data):
        typ=data[p:p+4];n=int.from_bytes(data[p+4:p+8],"little");c=data[p+8:p+8+n]
        if typ==b"VP8X":return (1+int.from_bytes(c[4:7],"little"),1+int.from_bytes(c[7:10],"little"),bool(c[0]&0x10))
        if typ==b"VP8 ":
            assert c[3:6]==b"\x9d\x01\x2a"
            x,y=struct.unpack("<HH",c[6:10]);return x&0x3fff,y&0x3fff,False
        if typ==b"VP8L":
            assert c[0]==0x2f
            b=int.from_bytes(c[1:5],"little");return 1+(b&0x3fff),1+((b>>14)&0x3fff),bool((b>>28)&1)
        p+=n+8+(n%2)
    raise ValueError("missing WebP dimensions")
files={}
for row in manifest["files"]:
    data=(root/row["file"]).read_bytes()
    assert row["sha256"]==hashlib.sha256(data).hexdigest() and row["bytes"]==len(data)
    assert dimensions(data)==(row["width"],row["height"],row["alpha"]),row
    files[row["file"]]=row
cold,hot=files["cauldron-cold.webp"],files["cauldron-hot.webp"]
assert (cold["width"],cold["height"],cold["alpha"])==(hot["width"],hot["height"],hot["alpha"])
assert sum(x["bytes"] for x in files.values())<=1048576
print("SHR-176: 5 approved WebP assets verified,",sum(x["bytes"] for x in files.values()),"bytes")
