"""Directed art contracts on native 250B states and accepted receipts."""
from itertools import product
from pathlib import Path
from hashlib import sha256
import json
from app.domains.world import relic_art257 as art, relic252 as r, adventure_art165

def test_manifest_and_exact_scene_gates():
    root=Path(__file__).resolve().parents[2]
    m=json.loads((root/"qa/story257/manifest.json").read_text())
    actual={x["file"] for x in m["files"]}
    assert m["count"]==len(actual)==12 and not m["approvedForPublic"]
    used=set()
    for code in r.DATA:
        for kind,phase,branch in product(("offer","story","unknown"),(None,"quiet","awake","scene","choice","free","keep"),(None,"a","b","c","unknown")):
            got=art.scene(code,kind,phase,branch)
            expected=(art.OFFER.get(code) if kind=="offer" else art.STORY.get(code) if kind=="story" and phase=="scene" else
                      art.BRANCH.get((code,branch)) or ("253_dead_queue" if code=="250_axe" else None) if kind=="story" and phase=="choice" else None)
            assert bool(got)==bool(expected),(code,kind,phase,branch,got)
            if got:
                used.add(got["src"].removeprefix("/assets/"))
                assert got==art.descriptor(expected)
    # Finishes, never choices awaiting a decision, are only in result().
    assert art.scene("250_ward","story","scene",None)["src"].endswith("255_empty_hearth.webp")
    assert art.scene("250_ward","story","choice","a")["src"].endswith("253_domovoi_family.webp")
    assert art.scene("250_ward","story","choice","b") is None
    for (code,branch,end),file in art.FINALS.items():used.add(art.descriptor(file)["src"].removeprefix("/assets/"))
    assert used==actual
    for x in m["files"]:
        b=(root/"frontend/public/assets"/x["file"]).read_bytes()
        assert len(b)==x["bytes"] and sha256(b).hexdigest()==x["sha256"]
    assert {str(p.relative_to(root/"frontend/public/assets")) for p in (root/"frontend/public/assets/relic-story257-private").iterdir()}==actual

def test_receipt_all_24_real_author_prose_pairs_no_cross_branch():
    allowed=0
    for code,branch,ending in product(r.DATA,("a","b","c"),("free","keep")):
        d=r.DATA[code];idx=0 if ending=="free" else 1
        tail=(" Реликвия очищена: часть силы ушла навсегда." if ending=="free" else " Реликвия сохраняет силу и цену при ношении.")
        base=dict(eventId=code,choice=d["end"][idx],text=d["paths"][branch][idx+2]+tail,changes=[])
        got=adventure_art165.project_receipt(base)
        expected=art.FINALS.get((code,branch,ending))
        if expected:allowed+=1;assert got["art165"]==art.descriptor(expected)
        else:assert "art165" not in got
        assert "art165" not in base
        for bad in (
            {**base,"choice":d["end"][1-idx]},
            {**base,"text":d["paths"][branch][1]},
            {**base,"text":d["paths"][branch][idx+2]},
            {**base,"eventId":"ADV_232_OTHER"},
            {**base,"text":"Не совпадает. "+base["text"]}):
            assert not art.result(bad)
    assert allowed==4
