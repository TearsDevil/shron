"""Validate authored outcomes, without changing any source game mechanics."""
import argparse
import collections
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILE = "game_data/survival_042.json"
BASELINE = "fb5150be9b1c61066b7b65405207aea8484dfd70"


def validate(current, original=None):
    seen = set()
    counts = collections.Counter()
    for event in current["events"]:
        for choice in event["choices"]:
            for ix, outcome in enumerate(choice["possible_outcomes"]):
                key = event["id"], choice["id"], ix
                narrative = outcome.get("narrative")
                assert isinstance(narrative, str) and narrative == narrative.strip(), key
                sentences = re.findall(r"[^.!?]+[.!?](?=\s|$)", narrative)
                assert 2 <= len(sentences) <= 4 and len(narrative) >= 45, key
                assert not re.search(r"TODO|FIXME|заглушка|результат действия|вариант исхода|произошло событие|^Ты выбрал", narrative, re.I), key
                normalized = re.sub(r"[^а-яё]", "", narrative.lower())
                assert normalized not in seen, key
                seen.add(normalized)
                counts[event["location"]] += 1
                if original is not None:
                    outcome.pop("narrative")
    assert len(current["events"]) == 40
    assert sum(len(event["choices"]) for event in current["events"]) == 85
    assert counts == {"overgrown_edge": 68, "rotting_marsh": 37, "burnt_graveyard": 27, "ancient_sanctum": 21}, counts
    assert len(seen) == 153
    if original is not None:
        assert current == original, "Non-narrative fields changed"
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--compare-base", action="store_true", help="Compare every non-narrative field with the 0.8.28 Git baseline (requires its Git object).")
    args = parser.parse_args()
    base = json.loads(subprocess.check_output(["git", "show", f"{BASELINE}:{FILE}"], cwd=ROOT)) if args.compare_base else None
    data = json.loads((ROOT / FILE).read_text(encoding="utf-8"))
    counts = validate(data, base)
    print(f"PASS: 40 events, 85 choices, 153 unique outcome narratives. {dict(counts)}; baseline compared={base is not None}")
