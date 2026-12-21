"""Check the exact public-safe 151 package without requiring source PNG."""
import hashlib
import json
import math
import sys
from pathlib import Path


def main(root):
    manifest = json.loads((root / "foe.json").read_text())
    assert tuple(manifest[k] for k in ("version", "profile", "sourceCount", "complete")) == (1, "bellringer", 26, True)
    pages = manifest["pages"]
    assert len(pages) == 3
    names = [f"foe-{i}.webp" for i in range(len(pages))]
    assert [x["src"] for x in pages] == names
    assert {p.name for p in root.iterdir()} == {*names, "foe.json"}
    sizes = []
    for page in pages:
        raw = (root / page["src"]).read_bytes()
        assert raw[:4] == b"RIFF" and raw[8:16] == b"WEBPVP8X" and raw[20] & 16
        assert hashlib.sha256(raw).hexdigest() == page["sha256"]
        dimensions = tuple(1 + int.from_bytes(raw[i:i + 3], "little") for i in (24,27))
        assert all(0 < n <= 2048 for n in dimensions)
        sizes.append(dimensions)
    assert sum((root / p).stat().st_size for p in names) <= 3_400_000
    clips = manifest["clips"]
    families = ("idle", "ready", "incoming", "heavy", "guard")
    assert set(clips) == {*(base + suffix for base in families for suffix in ("", "2", "3")), "hurt", "stun", "transition2", "transition3", "fall"}
    count = 0
    for name, clip in clips.items():
        rows = clip["frames"]
        duration = clip["duration"]
        assert math.isfinite(duration) and 0 < duration <= 8 and 3 <= len(rows) <= 90
        assert rows[0][0] == 0 and abs(rows[-1][0] - duration) < .001
        assert len({tuple(row[1:6]) for row in rows}) >= 2
        for i, row in enumerate(rows):
            assert len(row) == 8 and all(math.isfinite(n) for n in row)
            t, p, x, y, w, h, dx, dy = row
            assert not i or rows[i-1][0] < t
            assert all(isinstance(n,int) for n in (p,x,y,w,h)) and 0 <= p < len(pages) and 0 < w <= 640 and 0 < h <= 640
            bound_w, bound_h = sizes[p]
            assert x >= 0 and y >= 0 and x + w <= bound_w and y + h <= bound_h
            assert 0 < dx < 1000 and 0 < dy < 1000
        if name.startswith(("incoming", "heavy")):
            assert 0 < clip["impact"] < duration and any(row[0] == clip["impact"] for row in rows)
        else:
            assert clip["impact"] is None
        count += len(rows)
    print(f"Bellringer: {len(clips)} clips, {count} atlas frames, {len(pages)} checksummed transparent pages {sizes}.")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
