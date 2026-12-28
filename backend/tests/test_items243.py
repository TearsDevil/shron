"""Exact artwork identity and no disclosure before witnessed story state."""
from pathlib import Path
import hashlib
import json

from app.domains.world import item_art243

ROOT=Path(__file__).resolve().parents[2]
DEV="ADV_232_DEVILS236"
VIL="ADV_232_VILLAGE235"


def stems(story, saved):
    return {Path(m['src']).stem.removeprefix('motif_') for m in item_art243.known(story,saved)}


def test_no_unknown_stories_or_future_props():
    assert not stems(DEV,{})
    assert not stems("ADV_232_OTHER",{"firstSeenAt":1,"stage":"S39"})
    assert not stems(DEV,{"firstSeenAt":1,"stage":"S01"})
    assert not stems(VIL,{"firstSeenAt":1,"stage":"road"})
    assert stems(DEV,{"firstSeenAt":1,"stage":"S39"})=={"silver_hidden_pot","devil_mute_bell"}
    assert stems(VIL,{"firstSeenAt":1,"stage":"bread"})=={"ustinya_bread"}


def test_committed_paths_and_mementos_only():
    s={"firstSeenAt":1,"stage":"S35"}
    assert stems(DEV,s)=={"devil_copper_seal"}
    s["decisions"]=[{"stageId":"S35","choiceId":"C35_B"}]
    assert stems(DEV,s)=={"devil_copper_seal","devil_broken_seal_r2"}
    s={"firstSeenAt":1,"stage":"bread","lastDecisions":[{"stageId":"bread","choiceId":"bread2"}]}
    assert stems(VIL,s)=={"ustinya_bread","bread_key"}
    s={"firstSeenAt":1,"stage":"road","endings":["Eone"]}
    assert not stems(VIL,s)
    s["facts232"]=["letter235"]
    assert stems(VIL,s)=={"ustinya_letter"}
    s={"firstSeenAt":1,"stage":"road","facts232":["spoon235"]}
    assert not stems(VIL,s)
    s["endings"]=["Erun"]
    assert stems(VIL,s)=={"semyon_spoon"}
    s["attempts227"]=[{"decisions":[{"stageId":"keeper","choiceId":"keeper3"}]}]
    assert stems(VIL,s)=={"semyon_spoon","ustinya_ribbon"}


def test_all_motifs_reference_native_manuscript_and_assets_are_exact():
    m=json.loads((ROOT/"game_data/road_stories_235236_source.json").read_text())
    choices={c["id"] for v in m.values() for c in v.get("choices",())}
    manifest=json.loads((ROOT/"qa/items243/assets.json").read_text())["files"]
    actual={p.name for p in (ROOT/"frontend/public/assets/items243-private").glob("*.webp")}
    assert len(actual)==30==len(manifest)
    listed=set()
    for stem,label,stages,gates,fact,ends in item_art243.DEVILS+item_art243.VILLAGE:
        name="motif_"+stem+".webp"
        assert name in actual and name not in listed
        listed.add(name)
        assert set(stages+ends)<=m.keys() and set(gates)<=choices
        assert label and (stages or gates or fact)
    materials=json.loads((ROOT/"game_data/materials_genes.json").read_text())
    # Recursively verify real IDs without manufacturing a new material.
    def allkeys(obj):
        if isinstance(obj,dict):
            return set(obj)|{v for child in obj.values() for v in allkeys(child)}
        if isinstance(obj,list):
            return {v for child in obj for v in allkeys(child)}
        return set()
    gifts=actual-listed
    assert len(listed)==24 and len(gifts)==6
    assert {Path(g).stem for g in gifts}<=allkeys(materials)
    for row in manifest:
        f=ROOT/"frontend/public/assets"/row["file"]
        assert f.stat().st_size==row["bytes"]
        assert hashlib.sha256(f.read_bytes()).hexdigest()==row["sha256"]


def test_historical_memento_is_retained_only_if_receipt_was_committed():
    s={"firstSeenAt":1,"stage":"road","endings":["Erun"],"facts232":[],"attempts227":[
        {"ending":"Erun","flags":["spoon"],"decisions":[{"result":"В летописи осталось: Ложка Семёна."}]}]}
    assert stems(VIL,s)=={"semyon_spoon"}
    s["attempts227"][0]["decisions"][0]["result"]=""
    assert not stems(VIL,s) # the author's flag alone is not a committed effect
    s["facts232"]=["spoon235"]
    s["pendingEnding232"]="Erun"
    assert not stems(VIL,s)
