"""QA-only native source compositing for SHR-DEV-067. No textures shipped with the game."""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFont

SIZE=(832,1248)
ANCHORS={"foot":(406,1186),"grip":(650,785),"shield":(504,692)}
NAMES={
    "body":"E8_MALE_IDLE_BODY.png","hand":"E8_IDLE_FOREGROUND_HAND.png","shield":"E8_IDLE_SHIELD.png",
    **{key:f"E8_IDLE_WEAPON_{key.upper()}.png" for key in ("club","spear","cleaver","axe","hammer")},
}
CASES=[
    ("01_body","Без оружия и щита",("body",)),
    ("02_club","Дубина · с кистью",("body","club","hand")),
    ("03_spear","Копьё · с кистью",("body","spear","hand")),
    ("04_cleaver","Тесак · с кистью",("body","cleaver","hand")),
    ("05_axe","Топор · эксперимент",("body","axe","hand")),
    ("06_hammer","Молот · эксперимент",("body","hammer","hand")),
    ("07_shield","Только щит",("body","shield")),
    ("08_gear_shield","Копьё + щит + кисть",("body","spear","shield","hand")),
]


def coverage(a,b):
    return ImageChops.multiply(a,b).histogram()[255]


def nearest(mask,point):
    x,y=point
    span=mask.getbbox()
    if not span:
        return None
    d,i,j=min(((col-x)**2+(row-y)**2,col,row) for row in range(span[1],span[3])
              for col in range(span[0],span[2]) if mask.getpixel((col,row)))
    return {"xy":[i,j],"distance":round(d**0.5,2)}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path);p.add_argument("output",type=Path)
    p.add_argument("--font",default="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    args=p.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    records={};pieces={};masks={}
    for key,name in NAMES.items():
        path=args.source/name
        with Image.open(path) as probe:
            assert probe.format=="PNG",path
            probe.verify()
        with Image.open(path) as src:
            assert src.mode=="RGBA" and src.size==SIZE,path
            src.load();pieces[key]=src.copy()
            alpha=src.getchannel("A")
            assert alpha.getextrema()==(0,255),path
            mask=alpha.point(lambda x:255 if x>=128 else 0)
            masks[key]=mask
            records[key]={"file":name,"format":"PNG","dimensions":list(src.size),"mode":src.mode,
                          "bytes":path.stat().st_size,"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),
                          "opaque_bbox_exclusive":mask.getbbox(),"alpha_at_anchors":{
                              n:alpha.getpixel(pt) for n,pt in ANCHORS.items()
                          },"nearest_opacity_128":{n:nearest(mask,pt) for n,pt in ANCHORS.items()}}
    for key in ("club","spear","cleaver","axe","hammer"):
        # Whole-mask overlap is not sufficient. Require a local grip overlap.
        x,y=ANCHORS["grip"]
        box=(x-12,y-12,x+13,y+13)
        records[key]["hand_overlap_near_grip_area625"]=coverage(masks[key].crop(box),masks["hand"].crop(box))
        records[key]["hand_overlap_anywhere"]=coverage(masks[key],masks["hand"])
    board=Image.new("RGB",(1220,915),"#1c2429")
    draw=ImageDraw.Draw(board)
    large=ImageFont.truetype(args.font,24);small=ImageFont.truetype(args.font,15)
    draw.text((10,7),"E8 · восемь контрольных сборок, общий холст без сдвига",font=large,fill="#f3e8d0")
    draw.text((10,41),"Кресты: опора, хват, центр щита. Пиксели из оригинальных PNG; не игровой комплект.",font=small,fill="#ddddcf")
    for idx,(prefix,label,order) in enumerate(CASES):
        comp=Image.new("RGBA",SIZE)
        for key in order:
            comp.alpha_composite(pieces[key])
        comp.save(args.output/f"{prefix}.png",optimize=True)
        w,h=260,390
        tile=comp.resize((w,h),Image.Resampling.LANCZOS)
        x,y=12+(idx%4)*303,66+(idx//4)*420
        board.paste("#30363c",(x,y,x+w,y+h));board.paste(tile,(x,y),tile)
        for name,(u,v) in ANCHORS.items():
            a,b=x+u*w/SIZE[0],y+v*h/SIZE[1]
            color={"foot":"#87efd6","grip":"#ffaa5d","shield":"#f48de4"}[name]
            draw.line((a-5,b,a+5,b),fill=color,width=2)
            draw.line((a,b-5,a,b+5),fill=color,width=2)
        draw.text((x,y+h+4),label,font=small,fill="#f3e8d0")
    board.save(args.output/"E8_native_composites.jpg",quality=92,optimize=True)
    (args.output/"E8_pixel_measurements.json").write_text(json.dumps({
        "coordinate_space":"native 832x1248, no translation",
        "opacity_threshold":128,"anchors":ANCHORS,"layers":records,
        "cases":[{"name":label,"layers":layers} for _,label,layers in CASES],
    },ensure_ascii=False,indent=2)+"\n")


if __name__=="__main__":
    main()
