"""No look-ahead: all art is a read-only projection of actual story facts."""
from copy import deepcopy
from app.domains.world import adventure164 as adv
from app.domains.world import adventure_art165 as art


def scene_key(story,stage,flags=()):
    row=art.scene(story,stage,flags)
    return row and row["src"].rsplit("/",1)[1].removesuffix(".webp")


def receipt(story_id,stage,choice_id,positive=False):
    story=adv.catalogue()[story_id]
    node=next(s for s in story["scenes"] if s["id"]==stage)
    choice=next(c for c in node["choices"] if c["id"]==choice_id)
    row={"eventId":story_id+":"+stage,"choice":choice["label"],
         "text":choice["result_text"],"changes":[{"kind":"bag","delta":1}] if positive else []}
    original=deepcopy(row)
    projected=art.project_receipt(row)
    assert row==original and "art165" not in row
    return projected.get("art165",{}).get("src","").rsplit("/",1)[-1].removesuffix(".webp")


def test_house_initial_cellar_and_cache_not_revealed():
    assert scene_key(art.ONE,"S01")==art.HUT
    assert receipt(art.ONE,"S01","C01_A")==art.BUCKLE
    for stage in ("S02","S03","S04"):
        assert scene_key(art.ONE,stage)==art.SUPPER
    assert receipt(art.ONE,"S03","C03_A")==art.SUPPER
    assert {s for s in art.ONE_SCENES if scene_key(art.ONE,s)==art.CELLAR}=={"S05","S06","S10"}
    assert scene_key(art.ONE,"S09")==art.ESCAPE
    assert all(scene_key(art.ONE,s)!=art.SECRET for s in art.ONE_SCENES)
    assert receipt(art.ONE,"S09","C09_B",True)==art.SECRET
    assert receipt(art.ONE,"S09","C09_B",False)==art.ESCAPE
    assert receipt(art.ONE,"S10","C10_B",True)==art.CELLAR


def test_well_no_ghost_until_actual_scene_and_no_medallion_until_find():
    assert scene_key(art.TWO,"S01")==art.WELL
    assert receipt(art.TWO,"S01","C01_A")==art.VOICE
    assert scene_key(art.TWO,"S02")==art.VOICE
    for stage in ("S03","S04","S05"):
        assert scene_key(art.TWO,stage)==art.ROPE
    assert scene_key(art.TWO,"S06")==scene_key(art.TWO,"S09")==art.SHADOW
    assert scene_key(art.TWO,"S07",["FLAG_164_02_CURSE_MARKED"])==art.VOICE
    assert scene_key(art.TWO,"S07",["FLAG_164_02_SHADOW_HOSTILE"])==art.DEPTH
    assert receipt(art.TWO,"S06","C06_D")==art.DEPTH
    assert scene_key(art.TWO,"S10")==art.WELL
    assert receipt(art.TWO,"S10","C10_A",True)==art.MEDALLION
    assert receipt(art.TWO,"S10","C10_A",False)==art.WELL
    assert receipt(art.TWO,"S10","C10_B",True)==art.WELL


def test_all_12_used_only_by_known_current_scene_or_receipt():
    used=set()
    for story in adv.catalogue().values():
        if story["id"] not in {art.ONE, art.TWO}:
            continue  # SHR-ART-070 has a separate coverage and no-spoiler contract.
        for stage in story["scenes"]:
            key=scene_key(story["id"],stage["id"])
            if key:
                used.add(key)
            for choice in stage["choices"]:
                for positive in (False,True):
                    key=receipt(story["id"],stage["id"],choice["id"],positive)
                    if key:
                        used.add(key)
                        if story["id"]==art.ONE:
                            assert not key.startswith("069_02")
                        elif story["id"]==art.TWO:
                            assert not key.startswith("069_01")
                        else:
                            raise AssertionError("Unrelated scene changed")
    assert used==set(art.ART)
    assert art.project_receipt({"eventId":"normal","choice":"anything"})=={"eventId":"normal","choice":"anything"}
    assert art.project_receipt({"eventId":art.ONE+":S01","choice":"unknown"})=={"eventId":art.ONE+":S01","choice":"unknown"}

    assert art.project_receipt({"eventId":42,"choice":"anything"})=={"eventId":42,"choice":"anything"}
