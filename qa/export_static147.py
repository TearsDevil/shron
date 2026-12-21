"""Export only already-published, Git-tracked media for a container-free edge pilot."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("dist", type=Path)
parser.add_argument("out", type=Path)
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
dist = args.dist.resolve()
out = args.out.resolve()
if out.exists():
    raise SystemExit("Use a new empty export path (refusing to overwrite).")
if out.is_relative_to(dist) or out.is_relative_to(root):
    raise SystemExit("Keep the isolated public export outside the checkout and dist.")
tracked = {line.removeprefix("frontend/public/")
           for line in subprocess.check_output(
               ["git","ls-files","-z","--","frontend/public/assets/"], cwd=root).decode().split("\0")
           if line.startswith("frontend/public/assets/")}
manifest = json.loads((dist / ".vite/content-assets147.json").read_text())
ok = re.compile(r"assets/(?:[A-Za-z0-9._-]+/)*[A-Za-z0-9._-]+\.(?:png|webp|jpe?g|svg|mp3|ogg|woff2?|json)", re.I)
total, biggest, files = 0, 0, []
for key, digest in manifest.items():
    source = dist / key
    original = root / "frontend/public" / key
    if (key not in tracked or not ok.fullmatch(key) or "." in Path(key).parts or ".." in Path(key).parts
            or source.resolve() != source or original.resolve() != original):
        raise SystemExit(f"Unapproved path: {key}")
    amount = source.stat().st_size
    if amount > 25 * 1024**2:
        raise SystemExit(f"Edge file limit: {key}")
    # Identical to already tracked public media; no private generated substitutions.
    raw = source.read_bytes()
    if raw != original.read_bytes() or hashlib.sha256(raw).hexdigest()[:24] != digest:
        raise SystemExit(f"Hash mismatch: {key}")
    del raw
    total += amount
    biggest = max(biggest,amount)
    files.append((source, out / f"assets/by-content/{digest}/{key}"))
if not files or total > 1024**3 or len(files) > 20000:
    raise SystemExit("Static edge release limit")
for source, dest in files:
    dest.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(source,dest)
(out / "_headers").write_text("""/assets/by-content/*
  Cache-Control: public, max-age=31536000, immutable
  Access-Control-Allow-Origin: *
  Access-Control-Expose-Headers: Content-Range, Accept-Ranges, ETag
  Timing-Allow-Origin: *
  X-Content-Type-Options: nosniff
/
  Cache-Control: no-store
""")
(out / "index.html").write_text("<!doctype html><meta charset=utf-8><title>Shron assets</title><p>Shron public media edge. Game login remains on Render.</p>")
print(json.dumps({"files":len(files),"bytes":total,"largest":biggest}))
