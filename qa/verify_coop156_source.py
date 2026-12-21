#!/usr/bin/env python3
"""Read-only structural audit of raw SHR-CONTENT-156 Drive exports.

This reports source defects, never mutates or publishes content. Passing this
survey still requires allow-listed adaptation and the runtime graph validator.
"""
import argparse
import json
from itertools import product
from pathlib import Path


def no_duplicates(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON property: {key}")
        obj[key] = value
    return obj


def audit(paths):
    ids, rejected = set(), {}
    stats = dict(stories=0, stages=0, source_endings=0, missing_pairs=0,
                 default_stages=0, malformed_ending_ids=0, source_candidates=0)
    for path in paths:
        data = json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=no_duplicates)
        if data.get("count") != len(data["adventures"]):
            raise ValueError(f"{Path(path).name}: manifest count mismatch")
        for story in data["adventures"]:
            tag = story["id"]
            if tag in ids:
                raise ValueError(f"duplicate story id: {tag}")
            ids.add(tag)
            notes, stage_ids, endings = [], set(), set()
            stats["stories"] += 1
            stats["stages"] += len(story["stages"])
            stats["source_endings"] += len(story["endings"])
            for stage in story["stages"]:
                if stage["stage_id"] in stage_ids:
                    notes.append(f"duplicate stage ID: {stage['stage_id']}")
                stage_ids.add(stage["stage_id"])
            for ending in story["endings"]:
                if not isinstance(ending.get("id"), str):
                    stats["malformed_ending_ids"] += 1
                    notes.append("ending is missing canonical id (aliases such as id_hash are invalid)")
                elif ending["id"] in endings:
                    notes.append(f"duplicate ending ID: {ending['id']}")
                else:
                    endings.add(ending["id"])
            for stage in story["stages"]:
                role_a = {option["id"] for option in stage["role_a_choices"]}
                role_b = {option["id"] for option in stage["role_b_choices"]}
                expected = {f"{a}+{b}" for a, b in product(role_a, role_b)}
                if len(role_a) != len(stage["role_a_choices"]) or len(role_b) != len(stage["role_b_choices"]):
                    notes.append(f"{stage['stage_id']}: duplicate choice")
                is_terminal = stage.get("choices_lead_to_endings")
                transitions = story["outcome_matrix"] if is_terminal else stage.get("next_stage_map", {})
                valid_targets = endings if is_terminal else stage_ids
                actual = set(transitions)
                if "default" in actual:
                    stats["default_stages"] += 1
                    notes.append(f"{stage['stage_id']}: default erases the choice pairing")
                if missing := sorted(expected - actual):
                    stats["missing_pairs"] += len(missing)
                    notes.append(f"{stage['stage_id']}: missing explicit pairs {', '.join(missing)}")
                if unknown := sorted(actual - expected - {"default"}):
                    notes.append(f"{stage['stage_id']}: unknown pairs {', '.join(unknown)}")
                for key, target in transitions.items():
                    if target not in valid_targets:
                        notes.append(f"{stage['stage_id']}: {key} targets undefined destination {target!r}")
            if notes:
                rejected[tag] = notes
            else:
                stats["source_candidates"] += 1
    return stats, rejected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+")
    args = parser.parse_args()
    stats, rejected = audit(args.files)
    print(json.dumps({"statistics": stats, "rejected": rejected}, ensure_ascii=False, indent=2))
    return 1 if rejected else 0


if __name__ == "__main__":
    raise SystemExit(main())
