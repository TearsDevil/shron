"""Verify exactly the approved gameplay derivatives (also in Docker dist)."""
from pathlib import Path
import argparse
import hashlib
import json
import struct

KEYS = (
    "069_01_01_FOREST_HUT", "069_01_02_SUPPER", "069_01_03_BUCKLE",
    "069_01_04_CELLAR", "069_01_05_ESCAPE", "069_01_06_SECRET",
    "069_02_01_WELL", "069_02_02_DEPTH", "069_02_03_VOICE",
    "069_02_04_ROPE", "069_02_05_SHADOW", "069_02_06_MEDALLION",
)

def dimensions(data):
    assert data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    offset = 12
    while offset + 8 <= len(data):
        tag = data[offset:offset+4]
        size = int.from_bytes(data[offset+4:offset+8],"little")
        value = data[offset+8:offset+8+size]
        if tag == b"VP8X":
            return 1+int.from_bytes(value[4:7],"little"),1+int.from_bytes(value[7:10],"little")
        if tag == b"VP8 ":
            assert value[3:6]==b"\x9d\x01\x2a"
            w,h=struct.unpack_from("<HH",value,6)
            return w&0x3fff,h&0x3fff
        if tag == b"VP8L":
            assert value[0]==0x2f
            bits=int.from_bytes(value[1:5],"little")
            return (bits&0x3fff)+1,((bits>>14)&0x3fff)+1
        offset += 8 + size + size%2
    raise AssertionError("WEBP has no picture")

def main(root):
    folder=root/"069-adventures"
    manifest=json.loads((folder/"manifest.json").read_text())
    assert set(manifest)=={"package","schema","format","count","sourceBytesTotal","bytesTotal","files"}
    assert manifest["package"]=="SHR-ART-069" and manifest["schema"]==1 and manifest["format"]=="webp" and manifest["count"]==12
    assert {p.name for p in folder.iterdir()}=={k+".webp" for k in KEYS}|{"manifest.json"}
    assert {row["key"] for row in manifest["files"]}==set(KEYS) and len(manifest["files"])==12
    total=0
    hashes=set()
    for row in manifest["files"]:
        assert set(row)=={"key","path","width","height","bytes","sha256"}
        data=(folder/(row["key"]+".webp")).read_bytes()
        assert row["path"]=="/assets/069-adventures/"+row["key"]+".webp"
        assert dimensions(data)==(row["width"],row["height"])==(1440,810)
        assert len(data)==row["bytes"] and hashlib.sha256(data).hexdigest()==row["sha256"]
        assert len(data)<300_000
        hashes.add(row["sha256"])
        total+=len(data)
    assert len(hashes)==12 and total==manifest["bytesTotal"]==2_040_136
    assert manifest["sourceBytesTotal"]==36_077_849 and total<manifest["sourceBytesTotal"]*.06
    print(f"SHR-ART-069: 12 distinct WebP, {total} bytes, no originals/links")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[1]/"frontend/public/assets")
    main(parser.parse_args().root)
