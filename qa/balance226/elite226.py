"""Directed native combat comparison, not a longitudinal campaign simulation.
No DB, account, grant or gameplay writes. Actual HP/energy, wear, cures, death
resolver, enemy policy, and deterministic set of paired scenarios.
"""
import asyncio, json, os, sys, time, random
from collections import Counter,defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'qa/balance225'))
from paired_stats225 import *
from app.domains.combat import hunt_tactics_088 as hunt
from app.domains.world import fate201
CONDITIONS=[('rested',100,1.0,1.0,()),('fatigue',75,.45,.65,()),('worn',85,.70,.30,()),('curse',70,.55,.55,('cold_blood','ash_thirst','rust_breath')),('severe',35,.30,.15,('sleepless',))]
POLICIES=('aggressive','novice','cautious','expert')
def policy(name,s):
 if name=='expert' and s['hp']<=17:return 'retreat'
 return action(name,s)
async def trial(profile,condition,foe,strategy,mode,seed,arm):
 label,hp,start_stamina,condition_pct,curses=condition
 c=make_actor(profile); rows=make_rows(profile)
 for r in rows:r.owner_char_id=c.id;r.durability=max(1,int(r.max_durability*condition_pct))
 max_hp=100; c.hp=hp; c.max_hp=max_hp
 kit=gear.build_loadout(rows,gear160=True,preparation166=True,trait169=True);kit['hp']=max_hp;c.max_stamina=kit['stamina'];c.stamina=int(kit['stamina']*start_stamina)
 w=next((x for x in rows if x.category==ItemCategory.WEAPON),None)
 s=combat.advance(combat.initial(),'start',kit,foe);s.update(hp=c.hp,stamina=c.stamina)
 if mode=='hunt':s[hunt.KEY]=1
 magic.pin(s,str(w.id) if w else None)
 if w:wear222.pin(s,w)
 if arm=='proposed' and foe=='pilot_marsh_hunter' and mode=='road':
  from app.domains.combat import elite226
  elite226.pin(s,seed)
 cond=fate201.condition_state(c);cond['curses']={x:{'until_step':cond['step']+50,'until_at':int(time.time())+86400} for x in curses};fate201.save_condition_state(c,cond)
 rec={'gearRows':mire_063.gear_rows(rows)}; stats=Counter(); start_dur={r.template_code:r.durability for r in rows}
 while s['status']=='active':
  pre=magic.effective(c,s); a=policy(strategy,pre);stats['turns']+=1;stats['stamina_spend']+=combat.action_cost(pre,a)
  before=[r.durability for r in rows]
  s=await magic.advance(None,c,c.narrative,rows,s,a);mire_063.apply_wear(rec,s,rows);c.hp=max(1,s['hp']);c.stamina=s['stamina']
  for old,r in zip(before,rows):
   stats['wear']+=old-r.durability
   if old and not r.durability:stats['break']+=1
 stats[s['status']]+=1;stats['hp_loss']+=hp-s['hp'];stats['final_stamina']+=s['stamina']
 if s['status']=='defeat':
  _,result=sparks153.resolve_defeat({},now=1,outcome_id=f'226-sim-{seed}',encounter=life153.foe_class(foe),roll=(seed*17+10)%100);stats['spark_loss']+=int(result.get('lost_spark',False))
  if result.get('lost_spark'):
   for row in rows:
    if row.equipped_slot and row.durability:
     loss=min(row.durability,max(1,math.ceil(row.max_durability*sparks153.wear_percent()/100)))
     row.durability-=loss;stats['death_wear']+=loss
     if not row.durability:stats['break']+=1
 for row in rows:
  if row.durability<=row.max_durability//4:
   stats['repair_due']+=1;stats['repair_units']+=sum(economy167.repair_quote(row,cfg).values())
 return {'profile':profile,'condition':label,'foe':foe,'strategy':strategy,'mode':mode,'seed':seed,'arm':arm,'stats':dict(stats)}
async def main():
 arms=['225']+(['proposed'] if '--compare' in sys.argv else [])
 # Baseline full cross-product x six stratified death rolls. Variant uses same seeds and
 # only changes elite road mechanics, so do not repeat unrelated opponents.
 rows=[]
 for arm in arms:
  for profile in PROFILES:
   for c in CONDITIONS:
    for foe in enemies_063.PROFILES:
     for strategy in POLICIES:
      for mode in ('road','hunt'):
       if arm=='proposed' and (foe!='pilot_marsh_hunter' or mode!='road'):continue
       for seed in range(6):rows.append(await trial(profile,c,foe,strategy,mode,seed,arm))
 summary=defaultdict(Counter)
 for r in rows:
  key='|'.join(r[k] for k in ('arm','profile','condition','foe','mode','strategy'));summary[key].update(r['stats'])
 result={'source':'native deterministic combat turn + magic adapter + actual wear/repair and five-sparks outcome with synthetic HP/kit, matched seeds. No natural progression or repair payment claimed.','rows':rows,'summary':{k:dict(v) for k,v in summary.items()}}
 Path(sys.argv[1]).write_text(json.dumps(result,ensure_ascii=False,indent=2))
 for arm in arms:
  for condition in CONDITIONS:
   m=Counter()
   for r in rows:
    if r['arm']==arm and r['condition']==condition[0] and r['foe']=='pilot_marsh_hunter' and r['mode']=='road' and r['profile'] in ('prepared','expert'):m.update(r['stats'])
   print(arm,condition[0],dict(m))
if __name__=='__main__':asyncio.run(main())
