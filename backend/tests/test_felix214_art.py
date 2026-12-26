from types import SimpleNamespace
from app.domains.world import fate201 as f, felix212, asides129
from .test_felix212_road import setup

def test_all_29_live_road_art_and_ghost_absence():
    live=ghost=0
    for scene in felix212.catalogue().values():
        _,raw,edge=setup(scene,ghost=bool(scene.get("ghost")))
        out=asides129.present(scene,raw,edge)
        if scene.get("ghost"):
            ghost+=1
            assert out["portrait"]=="felix214/ghost.webp"
            raw["felix212"]["dead"]=False
            assert "portrait" not in felix212.present(raw,edge,scene)
        else:
            live+=1
            assert out["portrait"]=="felix214/portrait.webp"
            raw["felix212"]["dead"]=True
            assert "portrait" not in felix212.present(raw,edge,scene)
    assert (live,ghost)==(29,1)

def test_live_felix_stage_art_comes_only_from_actual_state(monkeypatch):
    monkeypatch.setattr(f,"visible_choices211",lambda *_:[])
    count=0
    for story in f.FELIX_STORIES:
        for scene in f.catalogue(story)["scenes"]:
            if scene.get("speaker")!="Феликс":
                continue
            count+=1
            char=SimpleNamespace(narrative={})
            run={"story":story,"stage":scene["id"],"flags":[]}
            assert f.present(char,run,[])["portrait"].startswith("felix214/emotions/")
            char.narrative={"felix212":{"dead":True}}
            assert f.present(char,run,[])["portrait"] is None
            char.narrative={}
            run["flags"]=["felix_dead"]
            assert f.present(char,run,[])["portrait"] is None
    assert count==7


def test_story_art_only_current_stage_and_committed_npc_state(monkeypatch):
    from app.domains.world import felix214_art as art
    monkeypatch.setattr(f,"visible_choices211",lambda *_:[])
    char=SimpleNamespace(narrative={})
    expected={"F02":"FUNERAL_CART","F03":"FUNERAL_CART","F25":"FUNERAL_CART","F05":"FUNERAL_LEDGER","F06":"FUNERAL_LEDGER","F11":"FUNERAL_LEDGER","F12":"FUNERAL_LEDGER","F16":"FUNERAL_CRYPT","F17":"FUNERAL_CRYPT","F26":"FUNERAL_BURIED","M01":"MAP_TRAP","M03":"MAP_THREE_BANDS","M07":"MAP_ABANDONED_VILLAGE"}
    found=set()
    for story in f.FELIX_STORIES:
        for scene in f.catalogue(story)["scenes"]:
            sid=scene["id"];run={"story":story,"stage":sid,"flags":[]}
            p=f.present(char,run,[])
            if sid in expected:
                assert p["art"]==f"felix214/scenes/ART212_{expected[sid]}.webp"
                assert p.get("artFallback")==scene.get("art")
                found.add(expected[sid])
            else:assert p["art"]==scene.get("art") and "artFallback" not in p
            assert "bruised" not in str(p.get("portrait") or "")+str(p.get("felixCompanion") or "")
            char.narrative={"felix212":{"dead":True}}
            dead=f.present(char,run,[])
            assert "felixCompanion" not in dead
            assert "felix214/emotions" not in str(dead.get("portrait") or "")
            if expected.get(sid) in art.ALIVE_ART:assert dead["art"]==scene.get("art")
            char.narrative={}
    assert len(found)==7

def test_emotion_changes_only_with_real_stage_and_relationship():
    from app.domains.world import felix214_art as art
    scene=next(s for s in f.catalogue(f.FELIX_MAP)["scenes"] if s["id"]=="M02")
    assert art.tale(scene,{},{} )["portrait"]==art.emotion("guilty")
    assert art.tale(scene,{"felix212":{"trust":5,"rescues":1}},{} )["portrait"]==art.emotion("laugh")
    assert art.tale(scene,{"felix212":{"trust":5,"rescues":1,"betrayals":1}},{} )["portrait"]==art.emotion("guilty")
