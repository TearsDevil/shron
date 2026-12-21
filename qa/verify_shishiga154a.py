"""Release gate for only the approved derived SHR-ART-064 atlas and manifest."""
import hashlib
import json
import math
import sys
from pathlib import Path

root = Path(sys.argv[1])
atlas = json.loads((root / "foe.json").read_text())
assert (atlas["version"], atlas["profile"], atlas["sourceCount"], atlas["complete"]) == (1, "shishiga", 24, True)
assert atlas["boneCount"] == 25
pages = atlas["pages"]
assert 1 <= len(pages) <= 4
names = [f"foe-{i}.webp" for i in range(len(pages))]
assert [row["src"] for row in pages] == names
assert {p.name for p in root.iterdir()} == {*names, "foe.json"}
sizes, pack_size = [], 0
for row in pages:
    data = (root / row["src"]).read_bytes()
    assert data[:4] == b"RIFF" and data[8:16] == b"WEBPVP8X" and data[20] & 16
    assert hashlib.sha256(data).hexdigest() == row["sha256"]
    size = tuple(1 + int.from_bytes(data[i:i+3], "little") for i in (24, 27))
    assert all(0 < n <= 2048 for n in size), size
    sizes.append(size)
    pack_size += len(data)
assert pack_size <= 3_400_000, pack_size
clips = atlas["clips"]
assert set(clips) == {"idle", "appear", "incoming", "heavy", "hurt", "leave", "fall"}
for name, clip in clips.items():
    duration, impact, frames = clip["duration"], clip["impact"], clip["frames"]
    assert math.isfinite(duration) and 0 < duration <= 8
    assert 3 <= len(frames) <= 90 and frames[0][0] == 0 and abs(frames[-1][0] - duration) < .001
    assert all(x[0] < y[0] for x,y in zip(frames,frames[1:]))
    assert len({tuple(row[1:]) for row in frames}) > 1
    if name in ("incoming", "heavy"):
        assert 0 < impact < duration and any(row[0] == impact for row in frames)
    else:
        assert impact is None
    for row in frames:
        assert len(row) == 8 and all(math.isfinite(x) for x in row)
        _, page, x, y, w, h, left, top = row
        assert all(type(n) is int for n in (page, x, y, w, h))
        assert 0 <= page < len(pages) and 0 < w <= 640 and 0 < h <= 640
        assert 0 <= x <= sizes[page][0] - w and 0 <= y <= sizes[page][1] - h
        assert 0 <= left < 1000 and 0 <= top < 1000
print(f"SHR-ART-064: 24 layers, 25 bones, {len(clips)} clips, {len(pages)} pages, {pack_size} WebP bytes.")
