"""Private exact scene/receipt selection and preservation of older art."""
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
import hashlib
import json
from uuid import uuid4

import pytest
from app.core.config import settings
from app.domains.world import adventure164 as adv, adventure_art165, adventure_art239 as accepted, content235236, content232

BASE = Path(__file__).resolve().parents[2]


def setup(monkeypatch):
    for k in ("enable_world_stories227", "enable_road_content232", "enable_content235236"):
        monkeypatch.setattr(settings, k, True)
    return adv.catalogue({})


def test_manifest_and_exact_stage_projection(monkeypatch):
    rows = setup(monkeypatch)
    known = {}
    for item in json.loads((BASE/"qa/release234w/private_assets.json").read_text())["files"]:
        if item["file"].startswith("art239-private/"):
            p = BASE/"frontend/public/assets"/item["file"]
            data = p.read_bytes()
            assert len(data) == item["bytes"]
            assert hashlib.sha256(data).hexdigest() == item["sha256"]
            assert data[:4] == b"RIFF" and data[8:12] == b"WEBP"
            known["/assets/"+item["file"]] = p
    assert len(known) == 16
    # Exercise the existing server projection for all current-stage mappings,
    # including conditional testimony, without mutating any saved fields.
    for story_id, stage in [*accepted.SCENES, *accepted.CONDITIONAL]:
        story = rows[story_id]
        scene = next(s for s in story["scenes"] if s["id"] == stage)
        char = SimpleNamespace(id=uuid4(), narrative={}, skills={}, appearance={})
        flags = ["voice"] if (story_id,stage) in accepted.CONDITIONAL else []
        saved = {"stage":stage, "flags":flags, "decisions":[]}
        edge = {adv.SCENE:{"story":story_id,"stage":stage}}
        before = deepcopy((scene, saved, edge))
        public, meta = adv.present(char, edge, (story,saved,scene))
        assert meta["stage"] == stage
        target = accepted.scene(story_id,stage,flags)
        assert target in known
        assert meta["art165"] == {"src":target, "effects":[], "roadScene":True}
        assert meta["art"] == public["art"] and meta["art"]!=target
        assert (BASE/"frontend/public"/public["art"].lstrip("/")).is_file()
        assert before == (scene,saved,edge)
        assert accepted.scene("unrelated",stage,flags) is None
    assert accepted.scene(accepted.DEVILS,"S63") is None
    assert accepted.scene(accepted.DEVILS,"S42") is None
    assert accepted.scene(accepted.DEVILS,"F23") is None


@pytest.mark.parametrize("key",list(accepted.FINALS))
def test_final_still_requires_committed_ending(key):
    story, stage, action, ending = key
    c = next(x for x in content235236.manuscript()[stage]["choices"] if x["id"]==action)
    receipt={"id":"road:31","text":"Событие завершено.","eventId":story+":"+stage,"choice":c["label"],"changes":[]}
    assert adventure_art165.project_receipt(receipt)==receipt
    committed={**receipt,"endingId":ending}
    expected=accepted.result(story,stage,action,ending)
    assert adventure_art165.project_receipt(committed)["art165"]=={"src":expected,"effects":[],"roadScene":True}
    assert "art165" not in committed
    for forged in ({**committed,"eventId":story+":S01"},{**committed,"choice":"Другое действие"},{**committed,"endingId":"F26"}):
        assert "art165" not in adventure_art165.project_receipt(forged)


def test_village_news_does_not_show_full_future_relics(monkeypatch):
    rows=setup(monkeypatch)
    story=rows["ADV_232_VILLAGE235"]
    char=SimpleNamespace(narrative={})
    for stage,flags in (("news",["seam"]),("nazar",["drawing"])):
        scene=next(s for s in story["scenes"] if s["id"]==stage)
        text,art=content235236.scene_view(scene,{"flags":flags,"decisions":[]},char)
        assert art==scene["art232"] and not art.endswith(("/11.webp","/13.webp"))
