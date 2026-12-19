#!/usr/bin/env python3
"""Check the exact 44 released WebP files in a source or built asset directory."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    args = parser.parse_args()
    base = args.root
    families = {"world078-private": 10, "inventory080-private": 13,
                "ridge078-private": 6, "travel081-private": 15}
    try:
        manifest = json.loads(Path(__file__).with_name("shron083_assets_manifest.json").read_text())
        files = manifest["files"]
        observed = set()
        for family, count in families.items():
            dest = base / family
            if dest.is_symlink() or not dest.is_dir():
                raise ValueError(f"{family}: expected a real directory")
            members = list(dest.iterdir())
            if len(members) != count:
                raise ValueError(f"{family}: expected {count}, found {len(members)}")
            for path in members:
                if path.is_symlink() or not path.is_file() or not re.fullmatch(r"[a-z0-9_]+\.webp", path.name):
                    raise ValueError(f"{family}: unexpected file {path.name}")
                relative = path.relative_to(base).as_posix()
                expected = files.get(relative)
                if expected is None:
                    raise ValueError(f"asset not approved: {relative}")
                if path.stat().st_size != expected["bytes"]:
                    raise ValueError(f"asset size mismatch: {relative}")
                if hashlib.sha256(path.read_bytes()).hexdigest() != expected["sha256"]:
                    raise ValueError(f"asset checksum mismatch: {relative}")
                observed.add(relative)
        if observed != set(files) or len(observed) != 44:
            raise ValueError("the approved 44-file set is not exact")
    except (OSError, ValueError, KeyError) as error:
        print(f"SHR-083: {error}", file=sys.stderr)
        return 2
    print("SHR-083: verified 44 release WebP (10 map / 13 inventory / 6 ridge / 15 travel+events)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
