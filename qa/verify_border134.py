"""Integrity and geometric bounds for the approved runtime files; no input art."""
import hashlib
import json
import math
import sys
from pathlib import Path


def main(root):
    m=json.loads((root/"foe.json").read_text())
    assert (m["version"],m["profile"],m["sourceCount"],m["complete"])==(1,"boundary_guard",20,True)
    names=[page["src"] for page in m["pages"]]
    assert 1<=len(names)<=3 and names==[f"foe-{i}.webp" for i in range(len(names))]
    assert {p.name for p in root.iterdir()} == {"foe.json",*names}
    sizes=[]
    for page in m["pages"]:
        raw=(root/page["src"]).read_bytes()
        assert raw[:4]==b"RIFF" and raw[8:16]==b"WEBPVP8X" and raw[20]&16
        assert hashlib.sha256(raw).hexdigest()==page["sha256"]
        sizes.append(tuple(1+int.from_bytes(raw[i:i+3],"little") for i in (24,27)))
    assert set(m["clips"])=={"idle","approach","ready","roar","incoming","heavy","hurt","fall"}
    assert m["clips"]["incoming"]["impact"]==.34 and m["clips"]["heavy"]["impact"]==.56
    count=0
    for key,c in m["clips"].items():
        rows=c["frames"]
        assert rows[0][0]==0 and abs(rows[-1][0]-c["duration"])<=1e-4
        for i,row in enumerate(rows):
            assert len(row)==8 and all(math.isfinite(n) for n in row)
            t,p,x,y,w,h,dx,dy=row
            assert not i or rows[i-1][0]<t
            assert 0<=p<len(sizes) and w>0 and h>0
            assert x>=0 and y>=0 and x+w<=sizes[p][0] and y+h<=sizes[p][1]
            assert -300<=dx and -260<=dy and dx+w<=240 and dy+h<=80
        if key in ("incoming","heavy"):
            assert c["impact"] in [r[0] for r in rows]
        count+=len(rows)
    print(f"Border Guard: {count} atlas frames, {len(sizes)} checksummed transparent pages {sizes}.")


if __name__=="__main__":
    main(Path(sys.argv[1]))
