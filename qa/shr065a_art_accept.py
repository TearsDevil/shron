"""Stage B Gemini art verification; saves only private, unpublished staging derivatives."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path

from PIL import Image

# Source names, byte counts and physical poses, not gameplay item codes.
FRAMES = {
    "hunter-windup-v2": ("E3_MARSH_HUNTER_02_WINDUP_V2.png",1974134,None,
        "Rejected: dagger remains in rear screen-right hand; front hand is empty, unlike shipped idle/strike."),
    "male-idle": ("E6_MALE_01_IDLE.png",1775594,(635,942),"Partial set: idle, axe and round iron-rim shield."),
    "male-windup": ("E6_MALE_02_WINDUP.png",1691947,None,
        "Rejected: axe and shield swap anatomical hands relative to idle and strike."),
    "male-attack": ("E6_MALE_03_ATTACK.png",2284427,(631,935),"Partial set: right axe swing, left shield."),
    "male-guard": ("E6_MALE_04_GUARD.png",1693883,(635,942),"Partial set: raises left shield, keeps right axe."),
    "male-dodge": ("E6_MALE_05_DODGE.png",1671947,(665,929),"Partial set: forward planted toe/sole, axe remains on right."),
    "male-hit": ("E6_MALE_06_HIT.png",1675331,(659,941),"Partial set: flinch with right axe and left shield."),
    "male-consumable": ("E6_MALE_07_CONSUMABLE.png",1687655,(635,942),
        "Partial set: right hand drinks; axe visibly stowed, shield stays left."),
    "male-defeated": ("E6_MALE_08_DEFEATED.png",1702139,(633,943),"Partial set: kneeling right-side boot contact and axe down."),
    "female-idle": ("E6_FEMALE_01_IDLE.png",1714163,(640,943),
        "Partial single idle: a female model WITH iron axe and round shield, not neutral equipment."),
}
def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def main():
    p=ArgumentParser()
    p.add_argument("originals",type=Path,help="private directory of PNGs, named by source or by review key")
    p.add_argument("staging",type=Path,help="private staging output, never point this at runtime artwork")
    args=p.parse_args()
    if args.staging.exists() or not args.originals.is_dir():
        raise SystemExit("Use a fresh private staging directory")
    if args.staging.resolve().is_relative_to(Path(__file__).resolve().parents[1]):
        raise SystemExit("These derivatives are not accepted for runtime")
    args.staging.mkdir(mode=0o700,parents=True)
    result={}
    for key,(name,size,ground,note) in FRAMES.items():
        f=args.originals/name
        if not f.is_file():
            f=args.originals/(key+".png")
        assert f.stat().st_size==size,(f,size)
        with Image.open(f) as source:
            assert source.format=="PNG" and source.mode=="RGBA" and source.size==(1024,1024),f
            alpha=source.getchannel("A")
            h=alpha.histogram()
            mask=alpha.point(lambda a:255 if a>8 else 0)
            usable=mask.getbbox()
            assert 0.65 <= h[0]/(1024**2) <= .90 and h[255]>100_000
            assert usable and min(usable[0],usable[1],1024-usable[2],1024-usable[3])>=20
            row=dict(name=name,bytes=size,sha256=digest(f),width=1024,height=1024,mode="RGBA",
                alphaZero=h[0],alphaPartial=sum(h[1:255]),alphaOpaque=h[255],
                rawAlphaBounds=list(alpha.getbbox()),usableAlphaBounds=list(usable),review=note,
                runtimeApproved=False,preview=None)
            if ground:
                im=source.copy()
                im.putalpha(alpha.point(lambda a:0 if a<=8 else a))
                im=im.resize((512,512),Image.Resampling.LANCZOS)
                small=im.getchannel("A").point(lambda a:0 if a<=8 else a)
                im.putalpha(small)
                out=args.staging/(key+".webp")
                im.save(out,"WEBP",quality=86,method=6,alpha_quality=100)
                with Image.open(out) as verify:
                    assert verify.mode=="RGBA" and verify.size==(512,512)
                    assert verify.getchannel("A").tobytes()==small.tobytes()
                    assert out.stat().st_size<size//10
                    edge=verify.getchannel("A").getbbox()
                row["preview"]={"name":out.name,"bytes":out.stat().st_size,"sha256":digest(out),
                    "width":512,"height":512,"bounds":list(edge),
                    "provisionalGround":[round(v/2) for v in ground]}
            result[key]=row
    (args.staging/"stage-b-manifest.json").write_text(json.dumps({"status":"NOT_APPROVED_FOR_RUNTIME",
        "sources":result},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
