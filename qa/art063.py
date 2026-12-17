"""Convert the accepted E3 originals; no network and no edits to the source PNGs."""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SHEET = ROOT / "frontend/src/combat061/art/e3"
SPECS = {
    # Ground contact picked per illustrated pose on the 512px working copy;
    # defeated poses rest lower on a different part of the silhouette.
    "bog_wraith": ("BOLOTNIK", .78, [(317,476),(363,480),(407,475),(350,416)]),
    "mavka": ("MAVKA", .72, [(266,491),(264,491),(173,476),(294,471)]),
    "pilot_leech": ("PIYAVOCHNIK", .80, [(213,453),(215,452),(166,425),(200,399)]),
    "pilot_marsh_hunter": ("MARSH_HUNTER", .77, [(363,472),(362,471),(121,457),(347,438)]),
}


def build(source):
    SHEET.mkdir(exist_ok=True)
    manifest = {}
    for key, (series, scale, ground) in SPECS.items():
        poses = {}
        for number, pose, point in zip(range(1,5), ("idle", "warning", "attack", "defeated"), ground):
            original = source / f"E3_{series}_{number:02}_{'WINDUP' if pose == 'warning' else pose.upper()}.png"
            export = SHEET / f"{key}-{pose}.webp"
            with Image.open(original) as image:
                assert image.mode == "RGBA" and image.size == (1024, 1024)
                assert image.getchannel("A").getextrema() == (0, 255)
                image.resize((512,512),Image.Resampling.LANCZOS).save(export, "WEBP", quality=86, method=4)
            with Image.open(export) as image:
                alpha = image.getchannel("A")
                bounds = alpha.point(lambda x: 255 if x > 32 else 0).getbbox()
                assert alpha.getextrema() == (0,255) and bounds
                assert all(bounds[i] <= point[i] < bounds[i+2] for i in (0,1)), (export,bounds,point)
            poses[pose] = dict(bounds=bounds, ground=point, original=original.name,
                               sha256=hashlib.sha256(original.read_bytes()).hexdigest(), bytes=export.stat().st_size)
        manifest[key] = dict(scale=scale, poses=poses)
    (SHEET / "manifest.json").write_text(json.dumps(manifest, indent=2)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("originals", type=Path)
    build(parser.parse_args().originals)
