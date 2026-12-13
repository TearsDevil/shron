"""Rebuild only the 043 tiles with Pillow. Pass the original Gemini directory."""
import hashlib
import json
from pathlib import Path
import sys
from PIL import Image


def main(source):
    root = Path(__file__).resolve().parents[1]
    destination = root / "frontend/public/assets/043"
    destination.mkdir(parents=True, exist_ok=True)
    for entry in json.loads((root / "docs/043/atlas.json").read_text()):
        path = source / entry["source"]
        raw = path.read_bytes()
        digest = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
        if digest != entry["blob"]:
            raise ValueError(f"Source changed: {path.name}")
        with Image.open(path) as img:
            for key, box in entry["xyxy"].items():
                tile = img.crop(box)
                size = 420 if key in ("herbs", "forge") else 154 if key.startswith("master") else 100
                tile.thumbnail((size, size), Image.Resampling.LANCZOS)
                tile.save(destination / (key + ".webp"), "WEBP", quality=75)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
