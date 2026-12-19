"""Local opt-in art staging; never run it for public CI or add its outputs to Git."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

PACK_SHA = "6ab36b3554ed51a0f07f9d4792fbfe683b5aeba90caaddf7ab5d84aa83ca10a5"
SKETCHES = {
    "01_shishiga_tangled_amulet", "04_mavka_withered_wreath", "05_slope_wolf_pelt",
    "06_bell_raven_feather_ring", "07_boundary_guard_stone_shard", "08_leech_master_gland",
    "09_mire_hunter_bone_hook", "10_frost_wanderer_ice_heart", "11_lost_sentinel_broken_badge",
}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    opt = parser.parse_args()
    base = Path(__file__).resolve().parents[1] / "frontend/public/assets"
    if hashlib.sha256(opt.archive.read_bytes()).hexdigest() != PACK_SHA:
        raise SystemExit("Private pack checksum mismatch")
    with ZipFile(opt.archive) as pack:
        rows = json.loads(pack.read("manifest.json"))["items"]
        payload = {}
        for row in rows:
            path = PurePosixPath(row["file"])
            if len(path.parts) != 2 or path.suffix != ".webp":
                raise SystemExit(f"Unexpected manifest path: {path}")
            folder = path.parts[0]
            if folder == "reference-only-trophies" and path.stem in SKETCHES:
                folder = "bestiary084-private"
            elif folder not in {"bestiary084-private", "outcome084-private"}:
                continue
            data = pack.read(str(path))
            if len(data) != row["bytes"] or hashlib.sha256(data).hexdigest() != row["sha256"]:
                raise SystemExit(f"File checksum mismatch: {path}")
            if data[:4] != b"RIFF" or data[8:12] != b"WEBP":
                raise SystemExit(f"Unexpected media type: {path}")
            dest = base / folder / path.name
            if dest in payload or dest.is_symlink() or dest.parent.is_symlink():
                raise SystemExit(f"Unsafe target: {dest}")
            payload[dest] = data
    if len(payload) != 35:
        raise SystemExit("Wrong runtime file count")
    for dest, data in payload.items():
        dest.parent.mkdir(exist_ok=True)
        dest.write_bytes(data)
    print("35 private assets staged; set VITE_SHRON_BESTIARY084_ART=1 only on loopback")
if __name__ == "__main__":
    main()
