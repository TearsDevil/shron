"""Generate conservative, spoiler-safe material-source index from shipped game data.
No probabilities/secret flags, rewards or server commands in the index.
Only ungated events/actions with positive item outcomes are named; route/hunt
admission is subsequently intersected with signed player data on the client.
"""
import ast
import argparse
from collections import defaultdict, Counter
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "game_data"
TARGET = ROOT / "frontend/src/workshop160/sources160.json"

def load(name):
    return json.loads((DATA / (name + ".json")).read_text())

def assignment(path, name):
    tree = ast.parse((ROOT/path).read_text())
    return next(t.value for t in tree.body if isinstance(t, ast.Assign)
                and any(isinstance(v, ast.Name) and v.id == name for v in t.targets))

def generate():
    labels = {code: m["name"] for code,m in load("materials_genes")["materials"].items()}
    sources = defaultdict(list)
    def add(code, location, kind, **metadata):
        if code not in labels:
            return
        row = dict(location=location, kind=kind, **metadata)
        if row not in sources[code]:
            sources[code].append(row)

    roads = load("expeditions_045")
    road_labels = {r["id"]:r["name"] for r in roads["regions"]}
    # Never reveal named quest chains, flag-dependent choices or outcomes.
    def public_event(e):
        spawn=e.get("spawn_conditions",{})
        return not any((e.get("chain_id"),e.get("depends_on_events"),
                        spawn.get("required_flags"),spawn.get("forbidden_flags")))

    for event in roads["events"]:
        if not public_event(event):
            continue
        for choice in event["choices"]:
            if choice.get("required_flags") or any(k not in roads["kit"] for k in choice.get("required_items",[])):
                continue
            cost=Counter()
            for item in choice.get("required_items",[]):
                kit=roads["kit"][item];cost[kit["material"]]+=kit["amount"]
            for out in choice["outcomes"]:
                if out["probability"]>0:
                    for raw in out.get("loot_gain",[]):
                        add(roads["loot"][raw],event["region_id"],"road",
                            title=event["title"],time=event["spawn_conditions"].get("time_of_day",[]),
                            completed=event["spawn_conditions"].get("min_completed_expeditions",0),cost=dict(cost))

    trails=load("survival_042")
    trail_labels=dict(trails["areas"])
    for event in trails["events"]:
        if not public_event(event):
            continue
        for choice in event["choices"]:
            for out in choice["possible_outcomes"]:
                if out["chance"]>0:
                    for code in out.get("loot_gain",[]):
                        cost=choice.get("action_cost",{}).get("supplies",{})
                        add(code,event["location"],"trail",title=event["title"],
                            time=event["spawn_conditions"].get("time_of_day",[]),
                            stamina=choice.get("action_cost",{}).get("stamina",0),cost=cost)
    # Runtime survival.resolve adds one extra candidate after successful loot.
    for loc, tables in trails["regional_drops"].items():
        drops=load("drops")["tables"]
        for table, allowed in tables.items():
            for drop in drops[table]:
                if drop["template_code"] in allowed and drop["chance"]>0 and drop["category"]=="RESOURCE":
                    add(drop["template_code"],loc,"success")
    spec=load("trails_042")
    if spec["rare_chance"]>0:
        for table in spec["rare"]:
            for entry in table["entries"]:
                if entry["weight"]>0 and entry["min_qty"]>0:
                    add(entry["item_id"],table["location"],"rareSearch")
    workshop=load("workshop_043")
    recipes=load("recipes_riddles")["recipes"]
    for tool,(loc,code,_) in workshop["foraging"].items():
        add(code,loc,"forage",tool=recipes[tool]["name"])
    for variable,code in (("iron_chance","iron_strip"),("ash_chance","ash_dust")):
        if workshop[variable]>0:
            add(code,"burnt_graveyard","success")
    combat=Path("backend/app/domains/world/hunt087.py")
    trophies=Path("backend/app/domains/world/hunt_trophies088.py")
    rewards=ast.literal_eval(assignment(combat,"REWARDS"))
    # Foes already exposed by signed /v087/hunt; location/title are masked until
    # their matching region and foe appear in that projection.
    mire=ast.literal_eval(assignment(Path("backend/app/domains/world/mire063.py"),"VICTORY_LOOT"))
    region = {foe: "swamp_gate" if foe in mire else "belltower" for foe in rewards}
    for foe,(code,name) in rewards.items():
        add(code,region[foe],"hunt",foe=foe)
    tray=ast.literal_eval(assignment(combat,"TRAIL_FINDS"))
    for reg,(code,_) in tray.items():
        add(code,"swamp_gate" if reg=="mire" else "belltower","huntTrack")
    node=assignment(trophies,"TROPHIES")
    trophy_foes={}
    for key,call in zip(node.keys,node.values):
        foe=ast.literal_eval(key);code,name,chance=map(ast.literal_eval,call.args)
        labels[code]=name;trophy_foes[code]=foe
        add(code,region[foe],"trophy",foe=foe)
    # Ordinary scrap group mapping is enforced by CraftingService.salvage_item;
    # uncatalogued input is never claimed to be an available component.
    scrap_group={"WOOD":"wood_chips","METAL":"scrap_metal","FIBER":"rags","BONE":"bone_splinters"}
    balance=(DATA/"balance_formulas.yaml").read_text()
    for group,code in scrap_group.items():
        assert f'{group}: "{code}"' in balance
    salvage={c:True for c in scrap_group.values()}
    for label in labels:
        mat=load("materials_genes")["materials"].get(label)
        if mat and mat.get("tier_value",0)>=20 and not mat["is_catalyst"]:
            salvage[label]=False
    return dict(labels=labels,locations={**road_labels,**trail_labels,
                   "swamp_gate":"Болотные земли","belltower":"Сухой Кряж"},
                sources={k:sources[k] for k in sorted(sources)}, trophyFoes=trophy_foes, salvage=salvage)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--check",action="store_true")
    args=p.parse_args()
    rendered=json.dumps(generate(),ensure_ascii=False,indent=2)+"\n"
    if args.check:
        assert TARGET.read_text()==rendered, "Regenerate material source index"
    else:
        TARGET.write_text(rendered)
