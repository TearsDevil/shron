"""Version compatibility for old active/finished coop stories, no DB writes."""
from copy import deepcopy
import json
from app.core.config import settings
from app.domains.world import coop156, coop156_content


def test_all_30_production_fingerprints_have_exact_text_only_pinned_projection():
    current = coop156_content.catalogue()
    manifest = json.loads((settings.game_data_dir / "coop156" / "compat_0847_results.json").read_text())
    assert manifest["baseline"] == "830e07794d1c4f13b51b7280640a31085d3beb03"
    assert len(current) == 30 and current.keys() == manifest["stories"].keys()
    changed = leaves = 0
    for story_id, story in current.items():
        entry = manifest["stories"][story_id]
        untouched = deepcopy(story)
        assert coop156.fingerprint(story) == entry["current"]
        row = {"story": story_id, "state": {"version": entry["legacy"]}}
        pinned = coop156.current_content(row, current)
        assert pinned is not None and coop156.fingerprint(pinned) == entry["legacy"]
        # Restoring old result lines is the ONLY permitted difference, never
        # let an unknown content/choice/flag rule change silently migrate.
        expected = deepcopy(story)
        for ending, pair in entry["results"].items():
            leaves += sum(x != y for x, y in zip(pair, story["endings"][ending]["results"]))
            expected["endings"][ending]["results"] = pair
        assert pinned == expected and current[story_id] == untouched
        changed += pinned != story
        assert coop156.current_content({"story": story_id, "state": {"version": "unknown"}}, current) is None
        assert coop156.current_content({"story": story_id, "state": {"version": entry["current"]}}, current) == story
        modified = deepcopy(story)
        modified["minutes"] += 1
        assert coop156.current_content(row, {story_id: modified}) is None
    assert changed == 27 and leaves == 194


def test_pinned_revision_does_not_mutate_new_session_catalogue():
    current = coop156_content.catalogue()
    manifest = json.loads((settings.game_data_dir / "coop156" / "compat_0847_results.json").read_text())
    key = next(k for k, row in manifest["stories"].items() if row["results"])
    entry = manifest["stories"][key]
    old = coop156.current_content({"story": key, "state": {"version": entry["legacy"]}}, current)
    assert old is not current[key]
    assert coop156.fingerprint(old) == entry["legacy"]
    assert coop156.fingerprint(current[key]) == entry["current"]
