"""Check a closed neutral heroine source pack without copying artwork to public assets."""
import argparse
import json
from pathlib import Path

from PIL import Image

SIZE = (384, 592)
PRESETS = {"preset_f_scout_0", "preset_f_craftsman_0", "preset_f_herbalist_0", "preset_f_fisher_0"}
PARTS = {"reference": (), "head": ("neck",), "torso": ("neck", "pelvis"),
         "pelvis": ("pelvis",)}
for side in ("near", "far"):
    PARTS[f"sleeve_{side}"] = tuple(f"{joint}_{side}" for joint in ("shoulder", "elbow", "wrist"))
    PARTS[f"trouser_{side}"] = tuple(f"{joint}_{side}" for joint in ("hip", "knee", "ankle"))
    PARTS[f"foot_{side}"] = tuple(f"{joint}_{side}" for joint in ("ankle", "heel", "toe"))
    PARTS[f"hand_{side}"] = (f"wrist_{side}", "main_grip" if side == "near" else "shield_grip")
PARTS.update(forehand_short=("main_grip",), forehand_shaft=("main_grip",))


def inspect(folder):
    issues, bboxes = [], {}
    rig = json.loads((folder / "rig.json").read_text(encoding="utf-8"))
    if (rig.get("version"), rig.get("model"), rig.get("facing"), rig.get("canvas")) != (1, "female", "right", list(SIZE)):
        issues.append("manifest: require version 1, female, right, 384×592")
    if rig.get("preset") not in PRESETS:
        issues.append("manifest: unknown saved heroine preset")
    if rig.get("ground") != [192, 576]:
        issues.append("manifest: ground must be [192,576]")
    anchors = rig.get("anchors", {})
    for part, required in PARTS.items():
        path = folder / (part + ".png")
        try:
            with Image.open(path) as im:
                if im.format != "PNG" or im.mode != "RGBA" or im.size != SIZE:
                    issues.append(f"{part}: need actual RGBA PNG 384×592")
                    continue
                alpha = im.getchannel("A")
        except (OSError, ValueError):
            issues.append(f"{part}: missing or undecodable")
            continue
        if alpha.getextrema()[0] != 0 or alpha.getextrema()[1] < 96:
            issues.append(f"{part}: empty or opaque background")
            continue
        mask = alpha.point(lambda v: 255 if v >= 48 else 0)
        bboxes[part] = mask.getbbox()
        for joint in required:
            point = anchors.get(joint)
            if not isinstance(point, list) or len(point) != 2 or not all(type(v) is int and 0 <= v < bound for v, bound in zip(point, SIZE)):
                issues.append(f"{part}: missing or out-of-range {joint}")
                continue
            x, y = point
            radius = 12 if joint.startswith(("wrist_", "ankle_", "heel_", "toe_")) or joint.endswith("_grip") else 18
            local = mask.crop((max(0, x-radius), max(0, y-radius), min(SIZE[0], x+radius+1), min(SIZE[1], y+radius+1)))
            if local.getbbox() is None:
                issues.append(f"{part}: no visible pixels near {joint}")
    return {"mechanical_checks_pass": not issues, "issues": issues, "bboxes": bboxes,
            "requires_manual_review": ["identity", "anatomy", "single silhouette and soles", "grips", "deformation"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    result = inspect(parser.parse_args().source)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    raise SystemExit(0 if result["mechanical_checks_pass"] else 1)
