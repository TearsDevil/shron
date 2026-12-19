"""Stage exact optimized, unpublished game artwork from an owner-provided directory."""
import argparse
from hashlib import sha256
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
ALLOWLIST = ROOT / "docs" / "SHRON_102_LOCAL_ASSETS.sha256"
TARGET = ROOT / "frontend" / "public" / "assets" / "102-private"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("optimized_source", type=Path)
    args = parser.parse_args()
    approved = [tuple(line.split()) for line in ALLOWLIST.read_text().splitlines() if line.strip()]
    if len(approved) != 9 or len({relative for _, relative in approved}) != 9:
        parser.error("Expected nine approved preview files")
    if TARGET.exists():
        existing = {p.relative_to(TARGET).as_posix() for p in TARGET.rglob("*") if not p.is_dir()}
        if existing - {relative for _, relative in approved}:
            parser.error("Preview target already contains files not listed for staging")
    for checksum, relative in approved:
        p = args.optimized_source / relative
        if not p.is_file():
            parser.error(f"Missing preview file: {relative}")
        content = p.read_bytes()
        if content[0:4] != b"RIFF" or content[8:12] != b"WEBP" or sha256(content).hexdigest() != checksum:
            parser.error(f"Invalid WebP or checksum mismatch: {relative}")
    for _, relative in approved:
        target = TARGET / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(args.optimized_source / relative, target)
    print("Staged 9 verified files for local build only; no reserve artwork copied.")


if __name__ == "__main__":
    main()
