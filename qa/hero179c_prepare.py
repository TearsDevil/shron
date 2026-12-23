#!/usr/bin/env python3
"""Reproduce the two private SHR-DEV-179C neutral fallback WebPs and manifest.

No source pixels are included in this recipe. Inputs must be the two approved
048A master PNGs; SHA256 checks fail closed. A new empty output directory is
required; existing assets are never overwritten. Pixel transformation is
spatial crop and Lanczos resize only (no alpha filtering or retouching).

Original build: Python/Pillow 13.0.0, NumPy 2.3.5, libwebp 1.6.0.
Usage:
 python hero179c_prepare.py --male SOURCE_MALE.png --female SOURCE_FEMALE.png --out NEW_DIR
"""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from PIL import Image, features, __version__ as pillow_version

SOURCE_CANVAS=(832,1248)
HEIGHT=480
APPROVED=(
    dict(key="preset_m_wanderer_0",gender="MALE",arg="male",
         source_sha="85c70af7f8747d96c37067551c0ad2868faf2261de91f6398fb0a14a129b162b",
         meaningful=(191,70,625,1198),crop=(179,58,637,1210),
         dimensions=(191,480),ground=[103,475],bytes=26704,
         sha="4680fc9a1063e2276020f89bddc2ea7f8aca06098c203bf57c45c9ce32155ce4"),
    dict(key="preset_f_scout_0",gender="FEMALE",arg="female",
         source_sha="ed2431c227fa8572de1baf4fce1820f1d9b92dd81a90180190c0742fdb51f630",
         meaningful=(231,66,604,1218),crop=(219,54,616,1230),
         dimensions=(162,480),ground=[82,475],bytes=25138,
         sha="d1128e8b24b6c350bc7120b79ac2b3d6d8c50a5958d1496572d7521024c0b174"),
)
MANIFEST_SHA="9bee90ef7f07a4601cae11db86be966de423f0a6c25d6cd74e764a7820d496b6"
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--male",type=Path,required=True)
    parser.add_argument("--female",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    print("encoders:",pillow_version,np.__version__,features.version("webp"))
    for entry in APPROVED:
        source=getattr(args,entry["arg"])
        if sha(source)!=entry["source_sha"]:
            raise SystemExit(f"Wrong approved source for {entry['key']}")
    if args.out.exists() and (not args.out.is_dir() or any(args.out.iterdir())):
        raise SystemExit("Refusing to overwrite an existing nonempty directory")
    args.out.mkdir(parents=True,exist_ok=True)
    manifest={"version":1,"bodies":{}}
    mismatches=[]
    for entry in APPROVED:
        source=getattr(args,entry["arg"])
        with Image.open(source) as raw:
            if raw.format!="PNG" or raw.mode!="RGBA" or raw.size!=SOURCE_CANVAS:
                raise ValueError(f"Unexpected source mode/size for {entry['key']}")
            orig=raw.convert("RGBA")
        # This temporary mask measures meaningful extent only. It is not
        # applied to the source; original pixels within crop stay unfiltered.
        meaningful=orig.getchannel("A").point(lambda x:255 if x>16 else 0).getbbox()
        if meaningful!=entry["meaningful"]:
            raise ValueError(f"BBox mismatch for {entry['key']}: {meaningful}")
        x0,y0,x1,y1=meaningful;pad=12
        box=(max(0,x0-pad),max(0,y0-pad),min(orig.width,x1+pad),min(orig.height,y1+pad))
        if box!=entry["crop"]:
            raise ValueError(f"Crop mismatch for {entry['key']}")
        im=orig.crop(box)
        im=im.resize((round(im.width*HEIGHT/im.height),HEIGHT),Image.Resampling.LANCZOS)
        name=f"body_{entry['key']}.webp";path=args.out/name
        im.save(path,"WEBP",quality=86,method=6,alpha_quality=100)
        with Image.open(path) as raw:
            dec=raw.convert("RGBA")
        a=np.array(dec.getchannel("A"))
        yy,xx=np.where(a>16);y=int(yy.max())+1
        feet_x=xx[yy>=y-40]
        ground=[round((int(feet_x.min())+int(feet_x.max())+1)/2),y]
        meta={"src":name,"width":dec.width,"height":dec.height,"ground":ground,
              "gender":entry["gender"],"sha256":sha(path),"bytes":path.stat().st_size}
        manifest["bodies"][entry["key"]]=meta
        if (dec.size!=entry["dimensions"] or ground!=entry["ground"]
                or dec.getchannel("A").getextrema()!=(0,255)
                or meta["sha256"]!=entry["sha"] or meta["bytes"]!=entry["bytes"]):
            mismatches.append(name)
        print(entry["key"],"source",entry["source_sha"],"crop",box,"meta",meta)
    path=args.out/"manifest.json"
    path.write_text(json.dumps(manifest,separators=(",",":"),ensure_ascii=False),encoding="utf-8")
    print("manifest SHA256:",sha(path))
    if sha(path)!=MANIFEST_SHA:mismatches.append("manifest.json")
    if mismatches:
        raise SystemExit("Byte/geometric mismatch; output is experimental only: "+", ".join(mismatches))
    print("Exact approved output reproduced: 2 WebP + manifest")
if __name__=="__main__":
    main()
