"""Reproduce the accepted E7 exports from untouched local source PNGs."""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image

ORIGINS = {
    "HUNTER": "hunter", "GUARD": "rogue_guardsman", "HERBALIST": "herbalist",
    "CRAFTSMAN": "craftsman", "WANDERER": "wanderer", "FISHERMAN": "fisherman",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sources", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    records = {}
    seen = set()
    for source_id, origin in ORIGINS.items():
        for gender in ("M", "F"):
            src = args.sources / f"E7_{source_id}_{gender}.png"
            with Image.open(src) as image:
                assert image.format == "PNG" and image.mode == "RGBA" and image.size == (1024, 1024), src
                image.verify()
            digest = hashlib.sha256(src.read_bytes()).hexdigest()
            assert digest not in seen, src
            seen.add(digest)
            key = f"{origin}-{gender}"
            dest = args.output / f"{key}.webp"
            with Image.open(src) as image:
                alpha = image.getchannel("A")
                assert alpha.getextrema() == (0, 255), src
                image.resize((384, 384), Image.Resampling.LANCZOS).save(
                    dest, format="WEBP", quality=84, method=6, alpha_quality=100,
                )
            with Image.open(dest) as webp:
                webp.load()
                assert webp.size == (384, 384) and webp.mode == "RGBA" and webp.getchannel("A").getextrema() == (0, 255)
            assert dest.stat().st_size <= 120 * 1024, dest
            records[key] = {"png_sha256": digest, "png_bytes": src.stat().st_size,
                            "transparent_percent": round(alpha.histogram()[0] * 100 / 1024**2, 1),
                            "webp_sha256": hashlib.sha256(dest.read_bytes()).hexdigest(),
                            "webp_bytes": dest.stat().st_size}
    print(json.dumps(records, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
