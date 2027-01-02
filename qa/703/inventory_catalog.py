"""Read-only catalogue from actual server definitions/DTOs; no players or DB."""
from __future__ import annotations
import ast,json,re,subprocess
from pathlib import Path
from collections import defaultdict

ROOT=Path(__file__).resolve().parents[2]
DATA=ROOT/"game_data"
CAT={"RESOURCE","WEAPON","ARMOR","TOOL","QUEST","RIDDLE","CONSUMABLE","HUNT_TROPHY"}
rows={}
def read(name):return json.loads((DATA/name).read_text(encoding="utf-8"))
materials=read("materials_genes.json")["materials"]
recipes=read("recipes_riddles.json")
labels=json.loads((ROOT/"frontend/src/ui/labels042.json").read_text())
labels.update(json.loads((ROOT/"frontend/src/ui/items041.json").read_text()))
def add(code,name=None,category=None,source="",base=None,variant=None,scope="server_definition",priority=0,trophy=False):
    if not isinstance(code,str) or not re.fullmatch(r"[a-zA-Z0-9_]+",code) or not code:return
    if category not in CAT:category=None
    r=rows.setdefault(code,{"id":code,"code":base or code,"variant":variant,"name":labels.get(code,code),"category":"RESOURCE","categoryEvidence":"default_unknown","scope":scope,"artCode":base or code,"sources":[],"recipeIds":[],"trophy":trophy,"priority":-1})
    if source and source not in r["sources"]:r["sources"].append(source)
    if name and isinstance(name,str) and (r["name"]==code or priority>=r["priority"]):r["name"]=name
    if category and priority>=r["priority"]:
        r["category"]=category;r["categoryEvidence"]=source;r["priority"]=priority
    if base:r.update(code=base,artCode=base,variant=variant or code)
    if trophy:r["trophy"]=True
    if scope!="legacy_client_only" and r["scope"]=="legacy_client_only":r["scope"]=scope
    if scope in {"closed_runtime","pilot_only","legacy_compatibility"}:r["scope"]=scope
    return r
def evidence(file,line):return f"{file.relative_to(ROOT)}:{line}"
# Server's schema definitions are authoritative positive inventory identities.
for k,v in materials.items():add(k,v["name"],"RESOURCE","game_data/materials_genes.json:materials",priority=1)
for k,v in recipes["recipes"].items():
    r=add(k,v["name"],v["category"],"game_data/recipes_riddles.json:recipes",priority=4);r["recipeIds"].append(k)
for k,v in recipes["riddles"].items():add(k,v["title"],"RIDDLE","game_data/recipes_riddles.json:riddles",priority=4)
for v in read("equipment160.json")["items"]:
    r=add(v["id"],v["name"],recipes["recipes"][v["base"]]["category"],"game_data/equipment160.json:items",base=v["base"],variant=v["id"],priority=5)
    if v.get("craft"):r["recipeIds"].append(v["id"])
for k,v in read("relics_250b.json").items():
    add(k,v["name"],recipes["recipes"][v["base"]]["category"],"game_data/relics_250b.json",base=v["base"],variant=k,priority=5)
# Recursively collect exact typed item rows. An abstract adventure RES_/ITM_
# token is not an inventory ID; use its canonical mapped output separately.
def walk(obj,path,f):
    if isinstance(obj,dict):
        code=obj.get("template_code")
        if isinstance(code,str):
            cat=obj.get("reward_category",obj.get("category"))
            if cat not in CAT:cat={"materials":"RESOURCE","provisions":"CONSUMABLE","blueprints":"RIDDLE"}.get(cat)
            add(code,obj.get("name"),cat,f"{f.relative_to(ROOT)}:{path}",priority=3)
        if isinstance(obj.get("code"),str) and obj.get("category") in CAT:
            add(obj["code"],obj.get("name"),obj["category"],f"{f.relative_to(ROOT)}:{path}",priority=4)
        for k,v in obj.items():walk(v,f"{path}.{k}",f)
    elif isinstance(obj,list):
        for i,v in enumerate(obj):walk(v,f"{path}[{i}]",f)
for file in sorted(DATA.rglob("*.json")):walk(json.loads(file.read_text()),"$",file)
for k,v in read("expeditions_045.json")["loot"].items():add(v,materials.get(v,{}).get("name"),"RESOURCE",f"game_data/expeditions_045.json:loot.{k}",priority=1)
for k,v in read("workshop_125.json")["recipes"].items():
    r=add(v["out"],materials.get(v["out"],{}).get("name") or recipes["recipes"].get(v["out"],{}).get("name"),"RESOURCE" if v.get("night230") else "CONSUMABLE",f"game_data/workshop_125.json:{k}",priority=3)
    if k not in r["recipeIds"]:r["recipeIds"].append(k)
# Resolve top-level simple server literals and typed grant constructors.
dynamic=[]
def literal(node,const):
    try:return ast.literal_eval(node)
    except (ValueError,TypeError):
        if isinstance(node,ast.Name):return const.get(node.id)
        if isinstance(node,ast.Attribute) and isinstance(node.value,ast.Name) and node.value.id=="ItemCategory":return node.attr
    return None
def callee(node):return node.id if isinstance(node,ast.Name) else node.attr if isinstance(node,ast.Attribute) else ""
for file in sorted((ROOT/"backend/app").rglob("*.py")):
    tree=ast.parse(file.read_text());const={}
    for a in tree.body:
        if isinstance(a,ast.Assign):
            v=literal(a.value,const)
            for t in a.targets:
                if isinstance(t,ast.Name) and v is not None:const[t.id]=v
    for a in ast.walk(tree):
        if not isinstance(a,ast.Call):continue
        call=callee(a.func)
        kw={k.arg:k.value for k in a.keywords if k.arg}
        if call=="Item" and "template_code" in kw:
            c=literal(kw["template_code"],const);cat=literal(kw.get("category"),const)
            g=kw.get("genetics");name=None
            if isinstance(g,ast.Dict):
                for k,v in zip(g.keys,g.values):
                    if literal(k,const)=="custom_name":name=literal(v,const)
            if isinstance(c,str):add(c,name,cat,evidence(file,a.lineno),priority=5)
            else:dynamic.append({"source":evidence(file,a.lineno),"expr":ast.unparse(kw["template_code"]),"resolver":"Item"})
        if call=="grant_item_to_character" and len(a.args)>=6:
            c=literal(a.args[3],const);cat=literal(a.args[4],const);name=literal(a.args[6],const) if len(a.args)>6 else None
            if isinstance(c,str):add(c,name,cat,evidence(file,a.lineno),priority=4)
            else:dynamic.append({"source":evidence(file,a.lineno),"expr":ast.unparse(a.args[3]),"resolver":"grant"})
        if call=="Trophy" and "hunt_trophies088" in file.name and len(a.args)>=2:
            c,name=literal(a.args[0],const),literal(a.args[1],const)
            add(c,name,"QUEST",evidence(file,a.lineno),priority=5,trophy=True)
        if call=="dict" and {"code","name","category"}<=kw.keys():
            c,name,cat=[literal(kw[i],const) for i in ("code","name","category")]
            if isinstance(c,str) and cat in CAT:add(c,name,cat,evidence(file,a.lineno),priority=4)
# Explicit dynamic native maps whose factories were identified above. Keep
# context and admission status; source existence != currently active flag.
from app.domains.world import injuries261,provisions277,mire063,ridge067,relic209,relic284,scribe_relic213,leshy179,fate200_catalog,buffy245_rewards,buffy246_rewards,campaign396
from app.domains.crafting import ridge_gear163,cudgel266,workshop125
for k,v in injuries261.EXTRA_SUPPLIES.items():
    r=add(k,v,"CONSUMABLE","backend/app/domains/world/injuries261.py:EXTRA_SUPPLIES",priority=5);r["recipeIds"].append(k)
for k,v in provisions277.DATA.items():
    r=add(k,v[0],"CONSUMABLE","backend/app/domains/world/provisions277.py:DATA",priority=5);r["recipeIds"].append(k)
for k,v in provisions277.LESSONS.items():
    r=add(v[1],None,None,"backend/app/domains/world/provisions277.py:LESSONS");r["recipeIds"].append("watch277_"+k)
for mapping,name in [(workshop125.PRACTICE_RECIPES,"PRACTICE_RECIPES"),(workshop125.FLOOR172_RECIPES,"FLOOR172_RECIPES"),(workshop125.FLOOR174_RECIPES,"FLOOR174_RECIPES"),(buffy245_rewards.RECIPES,"buffy245_rewards.RECIPES")]:
    for k,v in mapping.items():
        if isinstance(v,dict) and v.get("out"):
            r=add(v["out"],None,None,"backend/app/domains/crafting/workshop125.py:"+name)
            r["recipeIds"].append(k)
for v in (mire063.TROPHY,ridge067.TROPHY):
    add(v["code"],v["name"],"QUEST","backend/app/api/mire_063.py + ridge_067.py:TROPHY claim",priority=6)
for k,(c,n) in ridge067.LOOT.items():add(c,n,"RESOURCE","backend/app/domains/world/ridge067.py:LOOT",priority=5)
for c in ridge_gear163.SPECIAL:
    add(c,labels.get(c) or {"ridge_wind_cloak":"Ветровая накидка","ridge_signal_mallet":"Сигнальный молоточек","ridge_trail_marker":"Путевая метка"}.get(c),
        "ARMOR" if c==ridge_gear163.CLOAK else "TOOL","backend/app/api/ridge_067.py:special equipment factory",priority=6)
add(cudgel266.PART,cudgel266.PART_NAME,"QUEST","backend/app/domains/crafting/cudgel266.py:donor part",priority=6)
add(relic209.CODE,relic209.NAME,"WEAPON","backend/app/domains/world/relic209.py:build",base=relic209.BASE,variant=relic209.CODE,priority=6)
for k,v in relic284.DATA.items():add(k,v[1],recipes["recipes"][v[0]]["category"],"backend/app/domains/world/relic284.py:DATA",base=v[0],variant=k,priority=6)
add(scribe_relic213.CODE,scribe_relic213.NAME,"QUEST","backend/app/domains/world/scribe_relic213.py",scope="closed_runtime",priority=6)
add(leshy179.TROPHY["code"],leshy179.TROPHY["name"],leshy179.TROPHY["category"],"backend/app/domains/world/leshy179.py:TROPHY",priority=6)
for k,v in read("village309_late.json")["items"].items():
    code="story_dv315_"+k
    add(code,materials[code]["name"],"QUEST","backend/app/domains/world/village315.py:obtain",priority=6)
for k,v in buffy245_rewards.MATERIALS.items():add(k,v,"ARMOR" if k=="story_buffy_swallow" else "RESOURCE","backend/app/domains/world/buffy245_rewards.py:MATERIALS / buffy246_rewards",priority=6)
for k in fate200_catalog.FINDABLE:add(k, "Проволока" if k=="wire" else None,"RESOURCE" if k not in recipes["recipes"] else recipes["recipes"][k]["category"],"backend/app/domains/world/fate200_catalog.py:FINDABLE",priority=2)
for k,n in [(campaign396.POT,"Свадебный горшок Авдотьи"),(campaign396.COPY,"Слуховой горшок (копия)"),(campaign396.SAPLING,"Отросток груши"),("story_campaign396_receipt","Подлинная расписка")]:
    add(k,n,"QUEST","backend/app/domains/world/campaign396.py:effect native item factory",scope="closed_runtime",priority=6)
add("combat061_training_mark","Знак учебного боя","QUEST","backend/app/domains/combat/sandbox_061.py:REWARD",scope="pilot_only",priority=3)
# Legacy aliases are audited as legacy rows, not counted as new canonical items.
for k,v in labels.items():
    if k not in rows:add(k,v,"RIDDLE" if k.startswith("riddle_") else "RESOURCE","frontend/src/ui/labels042.json or items041.json",scope="legacy_client_only")
if "riddle_knotted_cudgel" in rows:rows["riddle_knotted_cudgel"]["scope"]="legacy_compatibility"
# Real inventory portrait state images are separate scenario rows, not new IDs.
for r in rows.values():
    r["sources"].sort();r["recipeIds"]=sorted(set(r["recipeIds"]));r.pop("priority",None)
    if r["name"]==r["id"]:r["name"]=labels.get(r["id"],r["name"])
primary=sorted(rows.values(),key=lambda r:(r["category"],r["id"]))
out=ROOT/"qa/703/catalogue-input.json"
out.write_text(json.dumps({"base":subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),"identities":primary,"dynamicFactories":dynamic},ensure_ascii=False,indent=2))
print("Rows",len(primary),"categories",dict(__import__("collections").Counter(x["category"] for x in primary)),"dynamic unresolved expressions",len(dynamic))
