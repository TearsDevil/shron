from collections import Counter
from itertools import product
from app.domains.world.coop156_content import catalogue, validate_campaign_story


def test_adapted_release_catalogue():
    stories = catalogue()
    assert len(stories) in {6, 30}
    expected_categories = {"RM": 12, "DR": 12, "UN": 6} if len(stories) == 30 else {"RM": 2, "DR": 2, "UN": 2}
    assert dict(Counter(id_.split("_")[1] for id_ in stories)) == expected_categories
    for story in stories.values():
        assert validate_campaign_story(story) is story
        assert len(story["stages"]) == 3
        assert len(story["endings"]) >= 4
        for stage in story["stages"]:
            a, b = ([choice["id"] for choice in role] for role in stage["choices"])
            assert set(stage["transitions"]) == {"|".join(pair) for pair in product(a, b)}
    assert "END_BROKEN_LEDGE" in stories["COOP_DR_01"]["endings"]
