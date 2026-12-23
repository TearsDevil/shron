from copy import deepcopy
from app.domains.world import adventure164 as adv, adventure_art165 as art

def test_twelve_exact_opening_bindings():
    expected={
        art.THREE:(art.PROCESSION,art.CONTRACT),
        art.FOUR:(art.MERCHANT,art.GOODS),
        art.FIVE:(art.CAMP,art.BOOTS),
        art.SIX:(art.APIARY,art.DIARY),
        art.SEVEN:(art.DOUBLE,art.MEMORY),
        art.EIGHT:(art.CROSSROADS,art.EVIDENCE),
    }
    seen=set()
    for sid,keys in expected.items():
        story=adv.catalogue()[sid]
        assert story["start_scene"]=="S01"
        for stage,key in zip(("S01","S02"),keys):
            result=art.scene(sid,stage)
            assert result=={"src":art.ROOT070+key+".webp","effects":list(art.ART070[key])}
            seen.add(key)
    assert seen==set(art.ART070)-set(art.FINAL070.values())-{art.FORGOTTEN}
    assert art.scene("ADV_NOT_REAL","S01") is None

def test_later_reuses_never_reveal_s02_or_future_rewards():
    expected_reuse={
        art.THREE:{"S03":art.PROCESSION},
        art.FOUR:{"S03":art.MERCHANT},
        art.FIVE:{"S03":art.CAMP,"S05":art.CAMP},
        art.SIX:{"S03":art.APIARY,"S04":art.DIARY},
        art.SEVEN:{},
        art.EIGHT:{"S05":art.CROSSROADS},
    }
    scenes_checked=0; decisions_checked=0
    for sid,reuses in expected_reuse.items():
        story=adv.catalogue()[sid]
        assert {stage:key for stage,key in art.SCENES070[sid].items() if stage not in {"S01","S02"}}==reuses
        for scene in story["scenes"]:
            stage=scene["id"];scenes_checked+=1
            illustration=art.scene(sid,stage)
            if stage not in {"S01","S02"}:
                assert (illustration and illustration["src"])==(art.ROOT070+reuses[stage]+".webp" if stage in reuses else None)
            for choice in scene["choices"]:
                decisions_checked+=1
                receipt={"eventId":sid+":"+stage,"choice":choice["label"],"text":choice["result_text"],"changes":[]}
                old=deepcopy(receipt)
                projection=art.project_receipt(receipt)
                assert receipt==old and "art165" not in receipt
                if choice["id"] in art.RECEIPTS070[sid].get(stage,set()):
                    assert not choice["ending_id"]
                    assert projection["art165"]==art.scene(sid,stage)
                elif choice["ending_id"]=="END_164_05_LOST" and sid==art.FIVE:
                    assert projection["art165"]==art.descriptor(art.FORGOTTEN)
                elif final:=art.FINAL070.get((sid,stage,choice["id"],choice["ending_id"])):
                    assert projection["art165"]==art.descriptor(final)
                else:
                    assert projection==receipt
    assert scenes_checked==64 and decisions_checked==256

def test_known_past_effects_and_unrelated_receipts_are_unchanged():
    assert art.scene(art.ONE,"S01")=={"src":art.ROOT+art.HUT+".webp","effects":["fog"]}
    assert art.scene(art.TWO,"S02")=={"src":art.ROOT+art.VOICE+".webp","effects":["fog"]}
    assert art.scene(art.SIX,"S01")["effects"]==["snow"]
    assert art.scene(art.SIX,"S02")["effects"]==["candle","dust"]
    assert art.project_receipt({"eventId":art.EIGHT+":S02","choice":"not committed"})=={"eventId":art.EIGHT+":S02","choice":"not committed"}


def test_six_finale_images_only_committed_exact_choice():
    finalkeys=set(art.FINAL070.values())|{art.FORGOTTEN}
    assert len(finalkeys)==6
    finals_seen=set()
    for sid in art.SCENES070:
        for scene in adv.catalogue()[sid]["scenes"]:
            assert art.scene_key(sid,scene["id"]) not in finalkeys
            for c in scene["choices"]:
                row=dict(id="road:12",eventId=sid+":"+scene["id"],choice=c["label"],text=c["result_text"],changes=[])
                result=art.project_receipt(row)
                if result.get("art165",{}).get("src","").endswith(tuple(k+".webp" for k in finalkeys)):
                    finals_seen.add(result["art165"]["src"])
                    assert result["text"]==row["text"] and result["changes"]==row["changes"]
                    assert art.project_receipt(deepcopy(row))==result
                    assert art.project_receipt({"eventId":row["eventId"],"choice":"unknown"})=={"eventId":row["eventId"],"choice":"unknown"}
    assert finals_seen=={art.ROOT070+k+".webp" for k in finalkeys}
