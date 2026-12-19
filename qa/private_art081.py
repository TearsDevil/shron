#!/usr/bin/env python3
"""Verify/stage only the reviewed SHR-081 client WebPs. No network or extraction."""
import argparse
import hashlib
from pathlib import Path
import stat
import sys
import zipfile


PACKS = {
    "map": {
        "filename": "SHR-078-world-map-WEBP-private.zip",
        "sha256": "e5b25b6e2789f530b01346c6265386871e75f58ea868c1616d049990dd4425c9",
        "prefix": "webp/",
        "target": "world078-private",
        "flag": "VITE_WORLD078_PRIVATE_ART",
        "members": (
            "world_map_base", "world_map_belltower", "world_map_fog_dense",
            "world_map_fog_low", "world_map_marker_available", "world_map_marker_danger",
            "world_map_marker_quest", "world_map_shelter", "world_map_smoke",
            "world_map_swamp_gate",
        ),
    },
    "inventory": {
        "filename": "SHR-080-inventory-WEBP-private.zip",
        "sha256": "b6b1a83fd6fde372eef923acbdbf79dc7b9360423f40d558a391ee2953aa3883",
        "prefix": "out/",
        "target": "inventory080-private",
        "flag": "VITE_INVENTORY080_PRIVATE_ART",
        "members": (
            "craft_material_missing", "craft_result_frame", "equipment_body_silhouette",
            "inventory_slot_empty", "inventory_slot_equipped", "inventory_slot_selected",
            "inventory_transfer_arrow", "item_broken_overlay", "item_durability_fill",
            "item_durability_track", "item_quantity_badge", "loot_panel_frame",
            "trophy_highlight_frame",
        ),
    },
    "ridge": {
        "filename": "SHR-078-ridge-icons-private.zip",
        "sha256": "0c1aa87ee1371a7c0765bba7a597dc910d1512f8c072f71882e30698c31f0e35",
        "prefix": "icons/",
        "target": "ridge078-private",
        "flag": "VITE_RIDGE078_PRIVATE_ICONS",
        "members": (
            "ridge_slate", "ridge_trail_marker", "ridge_wind_cloak",
            "ridge_signal_mallet", "ridge_watch_felt", "ridge_bell_bronze",
        ),
    },
    "travel": {
        "filename": "SHR-081-travel-events-WEBP-private.zip",
        "sha256": "4946bb7f64e9a95401b43c298b89a789201b735cae4d2e28119afc3276cfe86c",
        "prefix": "out/",
        "target": "travel081-private",
        "flag": "VITE_TRAVEL081_PRIVATE_ART",
        "members": (
            "travel_forest_edge", "travel_foreground_branches", "travel_foreground_reeds",
            "travel_foreground_ridge", "travel_gatekeeper_approach", "travel_ridge_belltower",
            "travel_ridge_foot", "travel_ridge_wind", "travel_swamp_depths", "travel_swamp_path",
            "event_abandoned_camp", "event_broken_cart", "event_broken_crossing",
            "event_lost_traveller", "event_ridge_watchpost",
        ),
    },
}
MAX_ZIP = 16 * 1024 * 1024
MAX_WEBP = 1024 * 1024


def validate_webp(data):
    return (
        len(data) >= 20
        and data[:4] == b"RIFF"
        and int.from_bytes(data[4:8], "little") == len(data) - 8
        and data[8:12] == b"WEBP"
        and data[12:16] in (b"VP8 ", b"VP8L", b"VP8X")
    )


def inspect_pack(archive, pack):
    if not archive.is_file() or archive.is_symlink() or archive.stat().st_size > MAX_ZIP:
        raise ValueError(f"{archive.name}: expected a regular ZIP under {MAX_ZIP} bytes")
    raw = archive.read_bytes()
    if hashlib.sha256(raw).hexdigest() != pack["sha256"]:
        raise ValueError(f"{archive.name}: checksum mismatch; do not restage")
    from io import BytesIO

    expected = {pack["prefix"] + stem + ".webp": stem + ".webp" for stem in pack["members"]}
    images = {}
    seen = set()
    with zipfile.ZipFile(BytesIO(raw)) as z:
        for entry in z.infolist():
            if entry.filename in seen:
                raise ValueError(f"{archive.name}: duplicate archive entry")
            seen.add(entry.filename)
            if entry.filename not in expected:
                continue  # Metadata and unselected art are never extracted.
            mode = entry.external_attr >> 16
            if (mode and stat.S_IFMT(mode) not in (0, stat.S_IFREG)) or entry.is_dir():
                raise ValueError(f"{archive.name}: non-regular allowlisted entry")
            if not 20 <= entry.file_size <= MAX_WEBP:
                raise ValueError(f"{archive.name}: unexpected WebP size")
            data = z.read(entry)
            if not validate_webp(data):
                raise ValueError(f"{archive.name}: invalid WebP container")
            images[expected[entry.filename]] = data
    if set(images) != set(expected.values()):
        raise ValueError(f"{archive.name}: missing allowlisted WebP")
    return images


def stage_assets(frontend_dir, bundles):
    # Explicit disposable checkout only. Never overwrite an existing asset directory.
    if frontend_dir.is_symlink() or not (frontend_dir / "package-lock.json").is_file():
        raise ValueError("use the explicit frontend path of a disposable checkout")
    frontend_dir = frontend_dir.absolute()
    parent = frontend_dir / "public"
    assets = parent / "assets"
    if parent.is_symlink() or assets.is_symlink() or not assets.is_dir():
        raise ValueError("frontend/public/assets must be a real existing directory")
    destinations = [assets / pack["target"] for pack, _ in bundles]
    if any(d.exists() or d.is_symlink() for d in destinations):
        raise ValueError("stage only into a clean checkout: a private destination already exists")
    created = []
    try:
        for dest, (_, images) in zip(destinations, bundles):
            dest.mkdir(mode=0o700)
            created.append(dest)
            for name, data in images.items():
                with (dest / name).open("xb") as file:
                    file.write(data)
    except OSError:
        # Roll back only our newly created directories.
        import shutil
        for dest in reversed(created):
            shutil.rmtree(dest)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packs", required=True, type=Path, help="directory with approved ZIPs")
    parser.add_argument("--only", nargs="+", choices=PACKS, help="verify/stage an explicit subset")
    parser.add_argument("--stage", metavar="FRONTEND", type=Path, help="explicit local disposable checkout only")
    args = parser.parse_args()
    names = tuple(dict.fromkeys(args.only or PACKS))
    try:
        bundles = [(PACKS[name], inspect_pack(args.packs / PACKS[name]["filename"], PACKS[name])) for name in names]
        if args.stage:
            stage_assets(args.stage, bundles)
    except (OSError, ValueError, zipfile.BadZipFile) as error:
        print(f"SHR-081: {error}", file=sys.stderr)
        return 2
    for pack, images in bundles:
        print(f"{pack['target']}: verified {len(images)} WebP")
    if args.stage:
        for flag in dict.fromkeys(pack["flag"] for pack, _ in bundles):
            print(f"{flag}=1")
    return 0


if __name__ == "__main__":
    sys.exit(main())
