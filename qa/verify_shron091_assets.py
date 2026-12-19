#!/usr/bin/env python3
"""Check the exact 8 released hunt WebP files in a source or built asset directory."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys


def main(base: Path):
    families = {"hunt088-private": 8}
    try:
        manifest = json.loads(Path(__file__).with_name("shron091_assets_manifest.json").read_text())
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
                data = path.read_bytes()
                if len(data) != expected["bytes"] or data[:4] != b"RIFF" or data[8:12] != b"WEBP":
                    raise ValueError(f"asset format or size mismatch: {relative}")
                if hashlib.sha256(data).hexdigest() != expected["sha256"]:
                    raise ValueError(f"asset checksum mismatch: {relative}")
                observed.add(relative)
        if observed != set(files) or len(observed) != 8:
            raise ValueError("the approved 8-file set is not exact")
    except (OSError, ValueError, KeyError) as error:
        print(f"SHR-091: {error}", file=sys.stderr)
        return 2
    print("SHR-091: verified 8 release hunt trophy WebP")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    sys.exit(main(parser.parse_args().root))
