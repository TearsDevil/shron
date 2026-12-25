"""Only observed or explicitly narrated objects may become scene illustrations."""
from app.domains.world import adventure164 as adv, adventure_art165 as art


def test_exact_available_195_scenes_no_missing_assets_or_future_knowledge():
    expected = {
        art.FLOUR195: {"S01": "195_09_01_MILL", "S05": "195_09_02_SCALES"},
        art.REEDS195: {"S01": "195_10_01_REEDS", "S07": "195_10_02_HANDS"},
        art.AXE195: {"S03": "195_11_01_WOODCUTTER", "S08": "195_11_02_OVERCOAT"},
        art.ECHO195: {"S01": "195_12_01_WINCH", "S05": "195_12_02_BELTS"},
        art.THAW195: {"S01": "195_13_01_SUMMER_SNOW", "S04": "195_13_02_CUSTOMER"},
    }
    seen = set()
    for sid, scenes in expected.items():
        for s in adv.catalogue()[sid]["scenes"]:
            key = scenes.get(s["id"])
            scene = art.scene(sid, s["id"])
            assert scene == art.descriptor(key)
            if key:
                assert scene["src"].startswith(art.ROOT195)
                seen.add(key)
            for c in s["choices"]:
                r = dict(eventId=sid + ":" + s["id"], choice=c["label"], changes=[])
                assert art.project_receipt(r) is r
                wrong = {**r, "endingId": "END_164_WRONG"}
                assert art.project_receipt(wrong) is wrong
                if c["ending_id"]:
                    committed = {**r, "endingId": c["ending_id"]}
                    finale = art.FINAL195.get((sid, c["ending_id"]))
                    actual = art.project_receipt(committed)
                    if finale:
                        assert actual["art165"] == art.descriptor(finale)
                        assert "art165" not in committed
                    else:
                        assert actual is committed
    assert seen | set(art.FINAL195.values()) == set(art.ART195)
    assert not seen.intersection(art.FINAL195.values())


def test_overcoat_requires_discovered_dog_or_explicit_s08():
    wrong = [{"stageId": "S01", "choiceId": "C01_A"}]
    seen = [{"stageId": "S01", "choiceId": "C01_B"}]
    for stage in ("S01", "S02", "S04", "S06", "S07"):
        assert art.scene(art.AXE195, stage, decisions=seen) is None
    assert art.scene(art.AXE195, "S05", decisions=wrong) is None
    assert art.scene(art.AXE195, "S05", decisions=seen) == art.descriptor(art.OVERCOAT195)
    assert art.scene(art.AXE195, "S08", decisions=wrong) == art.descriptor(art.OVERCOAT195)
    assert art.scene(art.REEDS195, "S05") is None
    assert art.scene(art.REEDS195, "S06") is None
