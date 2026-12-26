"""Finite six-day wood pressure model, paired actual authored 045 distributions.

No full adventure progression, combat, NPC behavior, XP or real elapsed time.
Scenario: already admitted forest + Mire or all eight known, 2 short three-scene
outings/player/day. No hidden admin stock other than the same explicit start.
Choose real no-tool actions; 3-way branch consumption uses actual native fuel
and authentic recipe/door/F2 tariff, with illustrative action schedule. If
short of material, sample a separate Opushka recovery cart exactly via its
guaranteed positive authored outcome (opportunity cost: 1 emergency outing).
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import random
import statistics

from app.core.config import settings
from app.domains.world import expedition as x, survival, wood226
from app.domains.hut import hearth

p=argparse.ArgumentParser()
p.add_argument("--out",required=True);p.add_argument("--seeds",type=int,default=128)
a=p.parse_args()
MATERIALS={"dry_branch", "bast", "raw_firewood", "wood_chips","bog_amber","hazel_rod"}
DAYS=6
# Verified native recipes and construction rates. Dates/frequency assumptions,
# not a statement that every actual player builds F2 on day 5 (a separate early stress scenario is optional).
recipes=json.loads((settings.game_data_dir/"recipes_riddles.json").read_text())["recipes"]
repair=recipes["knotted_cudgel"]["repair_cost"]
floor=json.loads((settings.game_data_dir/"floors.json").read_text())["floors"][1]["cost"]
# Positive no-tool action, no hidden flag or mutually exclusive choice.
def trace(seed,n,scope):
    rng=random.Random(seed)
    rows=[]
    for day in range(DAYS):
        region=1 if scope=="mire" else (day+1)%8
        pool=[e for e in x.events.values() if e["region_id"]==x.regions[region]["id"]
              and e["id"] not in x.SCENES_122 and
              not e["spawn_conditions"].get("required_flags")
              and "day" in e["spawn_conditions"]["time_of_day"]]
        for player in range(n):
            for trip in range(2):
                for event in rng.sample(pool,3):
                    # Prefer actual resource actions with observable prose; no
                    # risk knowledge is used to pick between resource actions.
                    choices=[c for c in event["choices"] if not x.price(c) and not c.get("required_flags")
                             and not c.get("available_if_any_flags")]
                    choice=rng.choice(choices)
                    outcome=rng.choices(choice["outcomes"],weights=[o["probability"] for o in choice["outcomes"]])[0]
                    rows.append((day, player, trip, event, choice, outcome))
    return rows

def model(seed,n,scope,burns,updated,floor_day=4):
    settings.enable_stove222=updated;settings.enable_wood226=updated
    stock=Counter(dry_branch=5*n,bast=5*n)
    demand=Counter(); obtained=Counter(); lost=Counter(); emergency=0; trading=0; shortage=Counter()
    stove={}; branch_trades=0; gather_stops=0
    rows=trace(seed,n,scope)
    def spend(code,qty,purpose):
        demand[purpose]+=qty if code=="dry_branch" else 0
        # The cart is a guaranteed recovery choice, but 1 branch and 1 bast
        # costs a whole emergency Opushka excursion (conservative proxy).
        nonlocal emergency
        if code in ("dry_branch","bast") and stock[code]<qty:
            shortage[purpose]+=qty-stock[code]
            while stock[code]<qty:
                stock["dry_branch"]+=1;stock["bast"]+=1;emergency+=1
        if stock[code]<qty:return False
        stock[code]-=qty
        return True
    for day in range(DAYS):
        for _,player,trip,event,c,o in filter(lambda t:t[0]==day,rows):
            # Count successful common loot only. The model omits combat and cumulative bag losses; do not infer actual trip completion.
            for key in o.get("loot_gain",[]):
                code=x.cfg["loot"][key]
                if code in MATERIALS:stock[code]+=1;obtained[code]+=1
            if updated and (extra:=wood226.reward({"wood226":True}, event,c,o)):
                code,qty,_=extra;stock[code]+=qty;obtained[code]+=qty
        if updated:
            # One optional six-energy stop per substantive three-scene route,
            # only if the model anticipates material need. Assume the three
            # authored outcomes were resolved and sufficient energy remains;
            # alternative complete failure/avoidance is not simulated.
            for _ in range(n*2):
                if stock["dry_branch"]>=20+3*n:break
                stock["dry_branch"]+=2;obtained["dry_branch"]+=2;gather_stops+=1
        if updated:
            # Limited quote, keep a reserve for non-wood crafting and chapter.
            for _ in range(3):
                if stock["bog_amber"]<4 or stock["dry_branch"]>=8*n:break
                stock["bog_amber"]-=2;stock["dry_branch"]+=1;branch_trades+=1
        if day==0:spend("dry_branch",3,"bench")
        if day in (0,2,4):spend("dry_branch",1,"door")
        if day==floor_day:
            needed=floor["dry_branch"]
            if updated:
                left=max(0,needed-stock["dry_branch"])
                for code in ("raw_firewood","hazel_rod"):
                    qty=min(left,stock[code]);spend(code,qty,"floor2")
                    needed-=qty;left-=qty
            spend("dry_branch",needed,"floor2")
            spend("bast",floor["bast"],"floor2")
        if day==1:spend("dry_branch",n,"new_weapon")  # recipe base knotted/spiked
        if day in (1,3,5):
            for code,qty in repair.items():spend(code,n*qty,"repair")
        if scope=="mixed" and day==4:spend("dry_branch",1,"smelting")
        if scope=="mixed" and day==5:spend("dry_branch",3,"herbalist_restoration")
        # At most the real three stock/day. Do not trade away the last 2*n
        # bast needed by the next day's expected work.
        fuel_trades_today=0
        for b in range(burns):
            now=(day*24+b*4)*3600+100
            if hearth.public(stove,now)["state"]=="damaged":
                spend("dry_branch",1,"stove_repair")
                stock["dry_branch"]+=1
                hearth.change(stove,stock,"mend_stove",now)
            if updated and stock["raw_firewood"]<1 and stock["wood_chips"]<3 and fuel_trades_today<3 and stock["bast"]>=2*n+2:
                stock["bast"]-=2;stock["raw_firewood"]+=1;trading+=1;fuel_trades_today+=1
            action="fuel"
            if updated and stock["raw_firewood"]>=1:action="fuel_wood"
            elif updated and stock["wood_chips"]>=3:action="fuel_chips"
            code,qty,_=hearth.FUEL[action]
            spend(code,qty,"fuel")
            stock[code]+=qty # real hearth owns the debit; spend above funds/quotes
            hearth.change(stove,stock,action,now);hearth.change(stove,stock,"ignite",now)
    return dict(emergency=emergency, trades=trading, branch_trades=branch_trades, gather_stops=gather_stops, gather_energy=gather_stops*wood226.GATHER_COST,demand=dict(demand), gain=dict(obtained), shortage=dict(shortage), remain=dict(stock))

def mean_rows(rows):
    out={k:round(statistics.mean(r[k] for r in rows),2) for k in ("emergency","trades","branch_trades","gather_stops","gather_energy")}
    for k in ("demand","gain","shortage","remain"):
        keys=sorted(set().union(*(set(r[k]) for r in rows)))
        out[k]={c:round(statistics.mean(r[k].get(c,0) for r in rows),2) for c in keys}
    return out

results=[]
for n in (1,2,5,10):
    for scope in ("mire","mixed"):
        for burns in (1,6):
            old=[model(seed,n,scope,burns,False) for seed in range(a.seeds)]
            new=[model(seed,n,scope,burns,True) for seed in range(a.seeds)]
            results.append(dict(players=n,days=DAYS,scope=scope,burns_per_day=burns,seeds=a.seeds,
                                old=mean_rows(old),new=mean_rows(new),raw=[dict(seed=i,old=x,new=y) for i,(x,y) in enumerate(zip(old,new))]))
Path(a.out).write_text(json.dumps({"disclaimer":__doc__,"results":results},ensure_ascii=False,indent=2))
for r in results:
    print(r["players"],r["scope"],r["burns_per_day"],"emergency",r["old"]["emergency"],"→",r["new"]["emergency"],"fuel branch",r["old"]["demand"].get("fuel",0),"→",r["new"]["demand"].get("fuel",0))
