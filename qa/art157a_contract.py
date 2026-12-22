"""Check the public derivative allowlist, signatures and mobile texture sizes."""
import hashlib
import json
from pathlib import Path
import re

base = Path(__file__).resolve().parents[1] / "frontend"
folder = base / "public/assets/art157a"
m = json.loads((folder / "manifest.json").read_text())
assert m["packs"] == ["SHR-ART-065", "SHR-ART-066"]
assert len(m["assets"]) == m["total_files"]
assert sum(v["bytes"] for v in m["assets"].values()) == m["total_bytes"] < 1_000_000
assert {p.name for p in folder.iterdir()} == {"manifest.json", *(a["file"] for a in m["assets"].values())}
sources = [base / "src/ui/TrailIcon095.tsx", base / "src/ui/JourneyRemains155.tsx"]
sources += list((base / "src/coop156").glob("*.ts*")) + list((base / "src/coop157").glob("*.ts*"))
referenced = set(re.findall(r"""["'](\d{2}_[a-z_]+)["']""", "\n".join(p.read_text() for p in sources)))
assert referenced == set(m["assets"])
for icon, data in m["assets"].items():
    assert data["file"] == icon + ".webp"
    assert (data["width"], data["height"]) == ((504, 896) if "_fallen_" in icon else (128, 128))
    b = (folder / data["file"]).read_bytes()
    assert b[:4] == b"RIFF" and b[8:12] == b"WEBP"
    assert len(b) == data["bytes"] and hashlib.sha256(b).hexdigest() == data["sha256"]
print(f"{m['total_files']} approved WebP / {m['total_bytes']} bytes")
