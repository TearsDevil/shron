"""Reproducibly prepare the four user-supplied SHR-ART-045 assets offline.
No retrieval, original writes or publication; use only in the isolated build.
"""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

NAMES = ("spark-lit", "spark-empty", "navi-aura", "rite-glow")
TARGET = Path("frontend/public/assets/sparks092-private")


def open_png(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Expected a regular PNG: {path.name}")
    with Image.open(path) as src:
        src.load()
        if (src.format, src.mode, src.size) != ("PNG", "RGBA", (1024, 1024)):
            raise ValueError(f"Unexpected source asset: {path.name}")
        if src.getchannel("A").getextrema()[0] != 0:
            raise ValueError(f"Expected genuine transparency: {path.name}")
        return src.copy()


def clean_alpha(im, threshold):
    a = im.getchannel("A")
    locations = a.point(lambda p: 255 if p >= threshold else 0).getbbox()
    if not locations:
        raise ValueError("Alpha mask empty")
    im.putalpha(a.point(lambda p: 0 if p < threshold else p))
    return locations


def square(box, margin):
    left, top, right, bottom = box
    side = max(right-left, bottom-top) + 2*margin
    x = (left+right-side)//2
    y = (top+bottom-side)//2
    return (x, y, x+side, y+side)


def proof(path, rendered):
    out = Image.new("RGB",(680,210),"#28211c")
    dr=ImageDraw.Draw(out)
    for row,(size,bg) in enumerate(((20,"#121c24"),(28,"#201610"))):
        dr.rounded_rectangle((12,8+94*row,668,91+94*row),8,fill=bg)
        dr.text((25,36+94*row),f"{size} px",fill="#eee0bf")
        for group,count in enumerate((5,1,0)):
            xb=106+181*group
            for i in range(5):
                im=rendered["spark-lit" if i<count else "spark-empty"].resize((size,size),Image.Resampling.LANCZOS)
                out.paste(im,(xb+33*i,16+94*row),im)
            dr.text((xb+54,56+94*row),f"{count}/5",fill="#eee0bf")
    out.save(path)


def stage(input_dir, dest):
    if dest.is_symlink() or any(p.is_symlink() or p.name not in {n+".webp" for n in NAMES}
                                 for p in dest.glob("*")):
        raise ValueError("Destination must contain only four allowed WebP")
    dest.mkdir(parents=True,exist_ok=True)
    imgs={n:open_png(input_dir/(n+".png")) for n in NAMES}
    boxes={n:clean_alpha(im, 12 if n.startswith("spark") else 8) for n,im in imgs.items()}
    icon=boxes["spark-lit"]
    other=boxes["spark-empty"]
    icon=tuple(min(a,b) if i<2 else max(a,b) for i,(a,b) in enumerate(zip(icon,other)))
    icon=square(icon,16)
    empty=imgs["spark-empty"]
    edge=empty.getchannel("A")
    # Keep the hole clear while improving the hairline on a 20px HUD tile.
    # Stroke grows by at most 5 original pixels and is only 62% opacity.
    outer=edge.filter(ImageFilter.MaxFilter(11)).point(lambda p: int(p*.62))
    original=ImageEnhance.Contrast(empty.convert("RGB")).enhance(1.16)
    original=ImageEnhance.Brightness(original).enhance(1.65)
    original=Image.blend(original, Image.new("RGB",empty.size,(204,181,141)), .46)
    rgba=original.convert("RGBA")
    rgba.putalpha(edge)
    under=Image.new("RGBA",empty.size,(207,187,154))
    under.putalpha(outer)
    imgs["spark-empty"]=Image.alpha_composite(under,rgba)
    actual={}
    manifest={}
    per_file={"spark-lit":25,"spark-empty":20,"navi-aura":60,"rite-glow":55}
    for n,im in imgs.items():
        is_icon=n.startswith("spark")
        crop=icon if is_icon else square(boxes[n],10)
        sz=256 if is_icon else 512
        im=im.crop(crop).resize((sz,sz),Image.Resampling.LANCZOS)
        if not is_icon:
            # Remove pixel-scale alpha jitter, retain large translucent wisps.
            alpha=im.getchannel("A").filter(ImageFilter.GaussianBlur(radius=.75))
            im.putalpha(alpha.point(lambda x: 0 if x<5 else min(255,round(x/4)*4)))
        p=dest/(n+".webp")
        im.save(p,"WEBP",quality=82 if is_icon else 74,method=6,alpha_quality=90 if is_icon else 52)
        with Image.open(p) as compressed:
            actual[n]=compressed.convert("RGBA")
        assert actual[n].size==(sz,sz) and actual[n].getchannel("A").getextrema()[0]==0
        data=p.read_bytes()
        if len(data)>per_file[n]*1024:
            raise ValueError(f"{n} exceeds {per_file[n]} KiB")
        manifest[n]={"crop":crop,"size":[sz,sz],"alpha_bounds":actual[n].getchannel("A").getbbox(),
                     "source_sha256":hashlib.sha256((input_dir/(n+".png")).read_bytes()).hexdigest(),
                     "webp_sha256":hashlib.sha256(data).hexdigest(),"bytes":len(data)}
    return manifest,actual


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path)
    parser.add_argument("--out",type=Path,default=TARGET)
    parser.add_argument("--proof",type=Path)
    args=parser.parse_args()
    data,assets=stage(args.input,args.out)
    if args.proof: proof(args.proof,assets)
    print(json.dumps(data,indent=2))
