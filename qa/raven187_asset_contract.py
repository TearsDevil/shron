"""Verify the exact nine rare boot fits without a new skeleton or new game stats."""
from pathlib import Path
import hashlib,json
from PIL import Image
root=Path(__file__).resolve().parents[1]/"frontend/public/assets"
models=("male","hunter","guardsman","fisherman","female","fisher","herbalist","craftsman","leatherworker")
parts=0;decoded=0;encoded=0;max_decoded=0
for model in models:
    rig=json.loads((root/"hero179d"/f"{model}.json").read_text())
    path=root/"hero179r1-shoes"/f"{model}-160_raven_boots.json"
    fit=json.loads(path.read_text())
    assert fit["model"]==model and fit["preset"]==rig["preset"]
    assert fit["item"]=="160_raven_boots" and fit["baseAtlasSha256"]==rig["atlas"]["sha256"]
    assert len(fit["parts"])==8 and len(fit["suppress"]) in (4,6,8)
    base={row["id"]:row for row in rig["parts"]}
    assert set(fit["suppress"])=={id for id in base if id.startswith(("foot_","ankle_wrap_")) or id in ("leg_near_shin","leg_far_shin","ankle_near_under","ankle_far_under")}
    file=path.with_suffix(".webp");assert hashlib.sha256(file.read_bytes()).hexdigest()==fit["atlas"]["sha256"]
    atlas=Image.open(file).convert("RGBA");assert atlas.size==(fit["atlas"]["width"],fit["atlas"]["height"])
    bpp=atlas.width*atlas.height*4;encoded+=file.stat().st_size;decoded+=bpp;max_decoded=max(max_decoded,bpp)
    for side in ("near","far"):
        expected={f"shoe_{side}_{s}" for s in ("trousers_keep","ankle_bridge","shaft","foot")}
        assert expected=={p["id"] for p in fit["parts"] if p["id"].startswith("shoe_"+side+"_")}
        lookup={p["id"]:p for p in fit["parts"]}
        bone=base["foot_"+side];sole=rig.get("soles",{"foot_near":[225,1196],"foot_far":[570,1164]})["foot_"+side]
        foot=lookup["shoe_"+side+"_foot"]
        shaft=lookup["shoe_"+side+"_shaft"]
        for p in (foot,shaft,lookup["shoe_"+side+"_trousers_keep"],lookup["shoe_"+side+"_ankle_bridge"]):
            assert p["pivot"]==base[p["parent"]]["pivot"] and p["scale"]==1
        fx,fy,fw,fh=foot["rect"];a=atlas.crop((fx,fy,fx+fw,fy+fh)).getchannel("A")
        bbox=a.point(lambda n:255 if n>100 else 0).getbbox()
        assert bbox is not None
        bottom=foot["origin"][1]+bbox[3]-1
        assert 0<=sole[1]-bottom<=1,(model,side,bottom,sole)
        # Exact projected depth and ankle overlap: the sole itself has visible
        # pixels and the cuff/foot each cross the original pivot.
        px,py=sole[0]-foot["origin"][0],sole[1]-foot["origin"][1]
        assert a.crop((max(0,px-14),max(0,py-4),min(a.width,px+15),min(a.height,py+1))).getextrema()[1]>100
        assert shaft["origin"][1]+shaft["rect"][3]>bone["pivot"][1]+8
        assert foot["origin"][1]<bone["pivot"][1]-8
        parts+=4
icon_folder=root/"187-items";manifest=json.loads((icon_folder/"manifest.json").read_text())
assert manifest["pack"]=="SHR-ART-186-02" and manifest["version"]==1 and len(manifest["items"])==1
row=manifest["items"][0];icon=icon_folder/row["file"]
assert row["id"]=="160_raven_boots" and icon.stat().st_size==row["bytes"] and hashlib.sha256(icon.read_bytes()).hexdigest()==row["sha256"]
assert Image.open(icon).size==(256,256) and Image.open(icon).mode=="RGBA"
assert icon.read_bytes()!=(root/"043/marsh_boots.webp").read_bytes()
assert "160_raven_boots" in (root.parent.parent/"src/ui/Artwork.tsx").read_text()
print(json.dumps({"fittedSets":len(models),"parts":parts,"articulatedSoles":18,"assetBytesIncludingIcon":encoded+icon.stat().st_size,"allDecodedShoeBytes":decoded,"maxSingleShoeDecoded":max_decoded,"dedicatedIcon":True}))
