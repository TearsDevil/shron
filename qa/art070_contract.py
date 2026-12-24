"""Check exactly the 18 permitted game WebPs and sanitized manifest."""
from pathlib import Path
import argparse
import hashlib
import json
from art165_contract import dimensions

KEYS = (
    "070_03_01_PROCESSION", "070_03_02_CONTRACT",
    "070_04_01_MERCHANT", "070_04_02_GOODS",
    "070_05_01_CAMP", "070_05_02_BOOTS",
    "070_06_01_APIARY", "070_06_02_DIARY",
    "070_07_01_DOUBLE", "070_07_02_MEMORY",
    "070_08_01_CROSSROADS", "070_08_02_EVIDENCE",
    "070_03_03_BURIED_ALIVE", "070_04_03_SOUL_DRAINED",
    "070_05_03_FORGOTTEN", "070_06_03_ETERNAL_WORK",
    "070_07_03_BURIED_BY_SELF", "070_08_03_CURSED_RING",
)

def main(root):
    directory=root/"070-adventures"
    manifest=json.loads((directory/"manifest.json").read_text())
    assert set(manifest)=={"package","schema","format","count","sourceBytesTotal","bytesTotal","files"}
    assert manifest["package"]=="SHR-ART-070" and manifest["schema"]==1 and manifest["format"]=="webp" and manifest["count"]==18
    assert {p.name for p in directory.iterdir()}=={k+".webp" for k in KEYS}|{"manifest.json"}
    assert len(manifest["files"])==18 and {row["key"] for row in manifest["files"]}==set(KEYS)
    total=0;hashes=set()
    for row in manifest["files"]:
        assert set(row)=={"key","path","width","height","bytes","sha256"}
        data=(directory/(row["key"]+".webp")).read_bytes()
        assert row["path"]=="/assets/070-adventures/"+row["key"]+".webp"
        assert dimensions(data)==(row["width"],row["height"])==(1344,756)
        assert len(data)==row["bytes"] and hashlib.sha256(data).hexdigest()==row["sha256"]
        assert len(data)<250000
        hashes.add(row["sha256"]);total+=len(data)
    assert len(hashes)==18 and total==manifest["bytesTotal"]==2832268
    assert manifest["sourceBytesTotal"]==15712729 and total<manifest["sourceBytesTotal"]*.19
    print(f"SHR-ART-070: 18 distinct WebP, {total} bytes, 1344×756, sanitized manifest")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[1]/"frontend/public/assets")
    main(p.parse_args().root)
