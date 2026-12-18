"""Build a static, offline PRIVATE E6 review from verified optimized frames.
Inputs: source directory and JSON with model -> pose -> {file,width,height,ground}.
Output must be outside the checkout. Only copies verified frames to the specified private directory; never fetches them.
"""
import argparse
import json
import shutil
from pathlib import Path

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("assets", type=Path)
p.add_argument("manifest", type=Path)
p.add_argument("output", type=Path)
args = p.parse_args()
src, out = args.assets.resolve(), args.output.resolve()
repo = Path(__file__).resolve().parents[1]
if out == repo or out.is_relative_to(repo):
    p.error("Private preview must not be saved in the source checkout")
frames = json.loads(args.manifest.read_text())
models = ("male", "female")
poses = ("idle", "windup", "strike", "guard", "dodge", "consume", "hurt", "defeated")
for model in models:
    for pose in poses:
        frame = frames[model][pose]
        file = (src / frame["file"]).resolve()
        if not file.is_relative_to(src) or not file.is_file() or file.suffix != ".webp":
            p.error(f"Missing/malformed verified WebP: {model}/{pose}")
        if not all(isinstance(n, int) and n > 0 for n in (frame["width"], frame["height"])):
            p.error(f"Invalid dimensions: {model}/{pose}")
        x, y = frame["ground"]
        if not 0 <= x <= frame["width"] or not 0 <= y <= frame["height"]:
            p.error(f"Invalid anchor: {model}/{pose}")
out.mkdir(parents=True, exist_ok=True)
for model in models:
    for pose in poses:
        frame = frames[model][pose]
        target = f"{model}-{pose}.webp"
        shutil.copyfile(src / frame["file"], out / target)
        frame["file"] = target
data = json.dumps({model: {key: frames[model][key] for key in poses} for model in models}).replace("<", "\\u003c")
html = '''<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>E6 / закрытая проверка</title>
<style>body{margin:0;background:#18231f;color:#f8eccc;font:16px system-ui}main{max-width:28rem;margin:auto;padding:1rem}h1{font-size:1.15rem} p{margin:.5rem 0}.stage{position:relative;height:min(47vh,350px);overflow:hidden;border-bottom:1px solid #ceb174;background:radial-gradient(#3a463b,#18231f)}.stage img{position:absolute;left:50%;top:93%;transform-origin:0 0}.ground{position:absolute;width:100%;top:93%;border-top:1px dashed #b9a06f}.controls{display:flex;flex-wrap:wrap;gap:.3rem;padding:.3rem 0}button{min-height:44px;background:#283a31;color:inherit;border:1px solid #81704d;border-radius:6px}button[aria-pressed=true]{background:#6c5130}output{font-weight:bold}</style>
<main><h1>E6 · закрытый предпросмотр</h1><p>Тест графики, не игровая сборка. Топор и щит на рисунке не сопоставлены с предметами игры.</p>
<div class="stage"><span class="ground"></span><img alt="Боевой кадр"></div>
<div class="controls" id="models"></div><div class="controls" id="poses"></div><output aria-live="polite"></output></main>
<script>
const data=__DATA__, models={male:"Мужской",female:"Женский"}, poses={idle:"Стойка",windup:"Замах",strike:"Удар",guard:"Защита",dodge:"Уклонение",consume:"Расходник",hurt:"Урон",defeated:"Поражение"};
const img=document.querySelector("img"), stage=document.querySelector(".stage"), output=document.querySelector("output");
let model="male",pose="idle";
function draw(){
 const f=data[model][pose], scale=Math.min(stage.clientWidth*.82/f.width,stage.clientHeight*.9/f.height);
 img.src=f.file;img.dataset.frame=model+"/"+pose;
 img.width=f.width;img.height=f.height;img.style.transform="translate("+(-f.ground[0]*scale)+"px,"+(-f.ground[1]*scale)+"px) scale("+scale+")";
 output.textContent=models[model]+" · "+poses[pose];
 document.querySelectorAll("button").forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.model===model||b.dataset.pose===pose)));
}
for(const [axis,labels] of [["models",models],["poses",poses]])for(const [key,title] of Object.entries(labels)){
 const b=document.createElement("button");b.type="button";b.textContent=title;
 if(axis==="models"){b.dataset.model=key;b.onclick=()=>{model=key;draw()}}else{b.dataset.pose=key;b.onclick=()=>{pose=key;draw()}}
 document.getElementById(axis).append(b)
}
new ResizeObserver(draw).observe(stage);draw();
</script></html>'''
(out / "index.html").write_text(html.replace("__DATA__", data), encoding="utf-8")
