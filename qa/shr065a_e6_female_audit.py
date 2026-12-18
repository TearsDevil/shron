"""QA-only E6 derivatives. The checked allowlist is deliberately empty for runtime."""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image

SHA = {
    "E6_FEMALE_05_DODGE.png": "52bcc78017e14bbdb0cd9ad2d74a41a53dfb14b2b01a6a9fb0cd82bb520e2910",
    "E6_FEMALE_08_DEFEATED.png": "867a0b567309298f2aaa01e16b1cd1b562fce1b65885dd93361a99b99f0eae6c",
    "E6_FEMALE_04_GUARD.png": "47510a214b5d26bb1f04e518c0537c9bbd3a28f6788dfe81310f69c4f5d967b8",
    "E6_FEMALE_07_CONSUMABLE.png": "daac8f60f510e1cea3a85612e74297c3098bb0b5ab3d6709547352981422f25c",
    "E6_FEMALE_06_HIT.png": "632fdc12c3886b74175ee521ccb5d7d3a6e5e402c7b3d7be1081c177486674a6",
    "E6_FEMALE_03_ATTACK.png": "b0d5bfff811211fa21c3ab25b993321a31cac05c50ba1ac1a4b2b3cca3b82f9b",
    "E6_FEMALE_02_WINDUP.png": "396fdf5b62a5a10c90882cc8387ea3cd636122fd3fb6661b4a95c5044f6442ed",
    "E6_FEMALE_01_IDLE.png": "51457f6886c4a64d308eb8572b566482901bdd96f3bbdefdb12521cf049bb8b1",
}
POSES = (
    ("idle", "IDLE", (640,943), "reference_only", "Right-hand axe, left shield; tan short coat, fine braid."),
    ("windup", "WINDUP", (724,979), "reject_hands_outfit", "Rear left arm raises axe; forward right arm holds shield."),
    ("attack", "ATTACK", (189,977), "reject_outfit", "Right hand strikes, shield rear-left; rear planted boot is lower in image."),
    ("guard", "GUARD", (721,971), "reject_hands_outfit", "Shield held forward right, axe hangs behind in left."),
    ("dodge", "DODGE", (798,973), "reject_hands_outfit", "Left axe out behind, right shield, lunge changes silhouette."),
    ("hit", "HIT", (370,976), "reject_hands_outfit", "Right shield and left axe; rear foot is planted, front foot lifted."),
    ("consumable", "CONSUMABLE", (594,984), "reject_outfit", "Right hand drinks; shield left; axe head hangs near rear hip; grip not established."),
    ("defeated", "DEFEATED", (280,942), "reject_outfit", "Kneeling; shield to rear left, axe to right, folded rear boot is lowest."),
)
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("source",type=Path)
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    if args.out.exists() or args.out.resolve().is_relative_to(Path(__file__).resolve().parents[1]):
        raise SystemExit("Fresh private output must be outside this repository")
    args.out.mkdir(mode=0o700)
    frames={}
    for index,(key,label,ground,result,reason) in enumerate(POSES,1):
        filename=f"E6_FEMALE_{index:02d}_{label}.png"
        src=args.source/filename
        sha=digest(src)
        assert sha==SHA[filename],filename
        with Image.open(src) as im:
            assert im.mode=="RGBA" and im.format=="PNG" and im.size==(1024,1024)
            alpha=im.getchannel("A")
            hist=alpha.histogram()
            mask=alpha.point(lambda a:0 if a<=8 else 255)
            bounds=mask.getbbox()
            assert min(bounds[0],bounds[1],1024-bounds[2],1024-bounds[3])>=20
            assert hist[0]>600_000 and hist[255]>200_000
            coords=[(i%1024,i//1024) for i,v in enumerate(mask.tobytes()) if v]
            centroid=[round(sum(col)/len(coords),2) for col in zip(*coords)]
            assert abs(ground[1]-bounds[3])<=3
            # Clean low-alpha edge speckle; retain canvas and color. No retouch,
            # auto-crop, resizing individual limbs, mirroring, or gear repair.
            im.putalpha(alpha.point(lambda a:0 if a<=8 else a))
            im=im.resize((512,512),Image.Resampling.LANCZOS)
            trimmed=im.getchannel("A").point(lambda a:0 if a<=8 else a)
            im.putalpha(trimmed)
        out=args.out/(f"female-{key}.webp")
        im.save(out,"WEBP",quality=86,method=6,alpha_quality=100)
        with Image.open(out) as check:
            assert check.mode=="RGBA" and check.size==(512,512)
            assert check.getchannel("A").tobytes()==trimmed.tobytes()
        assert out.stat().st_size<src.stat().st_size//10
        frames[key]={"source":filename,"sha256":sha,"sourceBytes":src.stat().st_size,
             "sourceSize":[1024,1024],"sourceMode":"RGBA","alphaZero":hist[0],
             "alphaOpaque":hist[-1],"rawBounds":alpha.getbbox(),"boundsAtAlpha8":bounds,
             "centroidAtAlpha8":centroid,"contactSource":ground,"size":[512,512],
             "bounds":trimmed.getbbox(),"ground":[round(v/2) for v in ground],
             "preview":out.name,"previewBytes":out.stat().st_size,"previewSha256":digest(out),
             "direction":"right","decision":result,"reason":reason,"runtimeApproved":False}
    (args.out/"e6-female-manifest.json").write_text(json.dumps(
        {"status":"QA_ONLY_RUNTIME_DISABLED","frames":frames},ensure_ascii=False,indent=2)+"\n")
    print(f"{len(frames)}/8 PNG SHA and alpha passed, {sum(x['previewBytes'] for x in frames.values())} WebP bytes; no approved runtime frames")

if __name__=="__main__":
    main()
