"""Accelerated hypothetical post-prologue cohorts. Offline; production not queried.
Run from repo: GAME_DATA_DIR=$PWD/game_data PYTHONPATH=backend python qa/balance159_campaign.py --runs 32 --csv docs/SHRON_159_CAMPAIGN.csv
Add --candidate to turn on 159 cooperative boss rules where implemented.
"""
from __future__ import annotations
import argparse, csv, inspect, json, math, random, statistics
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from app.domains.combat import gear_062 as gear, sandbox_061 as mire, ridge_067 as ridge, duo157 as duo, supplies_062 as supplies
from app.domains.world import hunt087 as hunt, hunt_trophies088 as trophy, sparks153 as sparks, life153, survival, mire063
from app.models.game import CharacterStatus
from hunt087_balance import decision, MIRE, RIDGE
from ridge153_balance import DEFENSE

RECIPES=json.loads((Path(__file__).resolve().parents[1]/'game_data/recipes_riddles.json').read_text())['recipes']
# Policies have explicitly different gear, route and rest behaviors, not random stats.
# Identical canonical equipment across cautious/novice/aggressive where indicated.
STYLES={
 'novice':    ('starter','novice',300,1,'cautious',False),
 'cautious':  ('starter','read',900,4,'cautious',False),
 'aggressive':('starter','heavy',180,1,'quick',False),
 'unprepared':('worn','blind',120,0,'quick',False),
 'expert':    ('expert','read',900,6,'ambush',False),
 'cooperate': ('medium','read',600,3,'cautious',True),
 'duo_attack':('medium','blind',600,3,'quick',True),
}
KITS={
 'starter':(['knotted_cudgel','bast_lapti'],45,100),
 'worn':(['knotted_cudgel','bast_lapti'],30,34),
 'medium':(['hunter_spear','hide_coat','bark_buckler'],65,100),
 'expert':(['polearm_pike','hide_coat','bark_buckler','marsh_boots'],78,100),
}
BASE_RES={'bast':12,'dry_branch':6,'rawhide_strap':3,'wolf_sinew':3,'rusty_nails':4,'bog_oak':3,'hazel_rod':2}
DEADLINE=(1,3,7,30)

class Hero:
 def __init__(self,style,i):
    kit,self.policy,self.rest_seconds,meds,self.approach,self.duo=STYLES[style]
    codes,q,pct=KITS[kit]
    self.items=[]
    for code in codes:
      r=RECIPES[code]; cap=r['base_durability']; self.items.append(SimpleNamespace(id=code,template_code=code,category=r['category'],equipped_slot=r['equipped_slot'],max_durability=cap,durability=max(1,cap*pct//100),quality_score=q,quantity=1,genetics={'stats':r['base_stats']}))
    self.char=SimpleNamespace(hp=100,stamina=100,max_hp=100,max_stamina=100,status=CharacterStatus.IDLE)
    self.raw={'rest':0};self.now=0;self.inv=Counter(BASE_RES) if kit!='worn' else Counter();self.med=meds; self.i=i
    self.count=Counter();self.stage=0; self.first_boss=None;self.nav=False;self.ridge_step=0
    self.story_route=(['pilot_marsh_hunter','mavka','pilot_leech'] if self.policy=='heavy' else ['mavka'] if self.policy=='novice' else [])+['bog_wraith',duo.BOSS]
    if self.duo:self.story_route=['bog_wraith',duo.BOSS]
    self.ridge_route=(['slope_wolf','boundary_guard','frost_wanderer','lost_watchman'] if self.policy in {'heavy','novice','blind'} else [])+[ridge.BOSS]
 def rest(self, t):
    if t<self.now:return
    self.now=t
    with patch.object(survival.time,'time',return_value=t):
      survival.rest(self.char,self.raw,t)
    life=sparks.public(self.raw,now=t)
    if life['spirit']:
      if self.policy=='read':
        for act in life['actions']:
          self.raw,_=sparks.spirit_action(self.raw,now=t,action=act['id'])
      self.raw,ret=sparks.resurrect(self.raw,now=t)
      if ret['applied']:
        self.count['resurrections']+=1
        self.char.hp=max(1,self.char.hp)
    return not sparks.public(self.raw,now=t)['spirit']
 def pay(self,cost):
    if cost and all(self.inv[k]>=v for k,v in cost.items()):
      self.inv.subtract(cost);return True
    return False
 def prep(self):
    # Use canonical full-repair cost/quantity and inventory check. No free new equipment.
    if self.policy!='blind':
      for i in self.items:
        if i.durability < i.max_durability*(.65 if self.policy=='read' else .25) and self.pay(RECIPES[i.template_code].get('repair_cost',{})):
          self.count['repair']+=1; i.durability=i.max_durability
      if self.policy=='read' and self.med<2 and self.pay({'bast':2}):self.med+=1;self.count['crafted']+=1
    p=sparks.public(self.raw,now=self.now)
    if p['sparks'] in (3,4) and self.policy=='read':
      cost=sparks.ritual_cost(p['sparks']+1)
      if self.pay(cost):
        self.raw,result=sparks.ritual(self.raw,now=self.now,target=p['sparks']+1);assert result['applied']
 def load(self):
    load=gear.build_loadout(self.items);load['hp']=self.char.max_hp;return load
 def end(self, foe, status, hp,stamina, used, rng, hunt_status=False):
    self.count['attempts']+=1;self.count[status]+=1;self.count['med']+=used; self.med-=used
    self.char.hp=max(1,hp);self.char.stamina=max(0,stamina)
    if status=='defeat':
      self.raw['recover_until']=self.now+survival.rules['recovery_seconds']
      self.raw, r=sparks.resolve_defeat(self.raw,now=self.now,outcome_id=f'sim:{self.count["attempts"]}',encounter=life153.foe_class(foe, duo.BOSS if foe==duo.BOSS else ridge.BOSS),roll=rng.randrange(100))
      if r['lost_spark']:
        self.count['death']+=1
        for i in self.items:
          self.wear(i,max(1,math.ceil(i.max_durability*sparks.wear_percent()/100)))
      if r['state']['spirit']:self.nav=True;self.count['nav_entries']+=1
    if status=='victory' and not hunt_status:
      if foe in mire063.VICTORY_LOOT:self.inv[mire063.VICTORY_LOOT[foe]]+=1
      if self.stage<len(self.story_route):
        self.stage+=1
        if foe==duo.BOSS:
          self.first_boss=self.count['attempts'];self.count['mire_completed']=1
      elif self.ridge_step<len(self.ridge_route):
        self.ridge_step+=1
        if foe==ridge.BOSS:self.count['ridge_completed']=1
    if hunt_status and status in {'found','victory'}:
      for row in hunt.cap_receipt(foe,status):self.inv[row['code']]+=row['quantity']
      if status=='victory':
        with patch.object(trophy,'roll_percent',side_effect=lambda:rng.randrange(100)):
          drop=trophy.outcome(self.raw,foe)
        if drop:self.inv[drop['code']]+=1;self.count['trophy']+=1
    self.raw.update(rest=self.now,rest_h=0,rest_s=0)
 def wear(self,item,loss):
    actual=min(item.durability,max(0,loss));self.count['wear']+=actual;item.durability-=actual
 def wear_percent(self,item,pct):
    self.wear(item,item.durability-min(item.durability,(item.max_durability*pct+99)//100))
 def foe(self, day, slot):
    if self.stage<len(self.story_route):return self.story_route[self.stage],False
    # After first chapter alternate eligible Mire hunts and the Ridge storyline.
    if self.ridge_step<len(self.ridge_route) and slot%2==0:return self.ridge_route[self.ridge_step],False
    return (MIRE if self.ridge_step<len(self.ridge_route) else MIRE+RIDGE)[(day+slot+self.i)% (4 if self.ridge_step<len(self.ridge_route) else 9)],True


def solo(hero,foe,is_hunt,rng):
    load=hero.load();weapon=hero.items[0];hp0=hero.char.hp;stamina0=hero.char.stamina;seed=rng.getrandbits(64)
    is_mire=foe in MIRE or foe==duo.BOSS
    carried=min(hero.med,3)
    med=0
    if is_hunt:
      fee=hunt.APPROACHES[hero.approach].stamina
      if stamina0<fee:return
      stamina0-=fee;result=hunt.trail(hero.approach,rng.randrange(100))
      if result in {'found','lost'}:
        hero.end(foe,result,hp0,stamina0,0,rng,True);return
      state=hunt.combat_initial(foe,hero.approach,result,hp=hp0,stamina=stamina0,max_hp=100,max_stamina=100,mire_loadout=load,ridge_kit={'field_wrap':carried},style=load['profile'],condition=weapon.durability,seed=seed)
    elif is_mire:
      state=mire.advance(mire.initial(),'start',load,foe,enemy_seed=seed);state.update(hp=hp0,stamina=min(stamina0,load['stamina']))
    else:
      state=ridge.start(foe,hp=hp0,stamina=max(1,stamina0),style=load['profile'],route='shelter' if hero.policy=='read' else 'main',seed=seed,supplies={'field_wrap':carried},weapon_condition=weapon.durability,combat_balance=ridge.STORY_BALANCE if foe!=ridge.BOSS else None);state['maxHp']=100
    engine=mire if is_mire else ridge
    for _ in range(40):
      if state['status']!='active':break
      board=engine.view(state);allowed={a['id'] for a in board['actions'] if a['enabled']};intent=board['enemy']['intent']['id'];policy=hero.policy
      if policy in ('read','novice') and state['hp']< (20 if policy=='read' else 12) and state['enemyHp']>25 and med==carried:
        action='retreat'
      elif policy in ('read','novice') and state['hp']<=(42 if policy=='read' else 30) and med<carried and (intent in {'brace','rest'} or board.get('opening')) and ((is_mire and supplies.reason(state,'field_wrap') is None) or 'field_wrap' in allowed):
        action='use' if is_mire else 'field_wrap';med+=1
      elif policy=='blind':action='attack'
      elif policy=='heavy':action='heavy'
      elif policy=='novice':action=('guard' if intent in {'heavy','bell','rampage'} else 'attack')
      elif is_hunt:action=decision(foe,state,board,adaptive=True)
      elif is_mire and foe==duo.BOSS:
        phase=board['enemy']['phase']['number']
        action='dodge' if intent=='heavy' else 'guard' if state['stamina']<22 or (phase==2 and intent=='brace' and load['damageType']!='pierce') else 'heavy' if (phase==3 and intent=='brace') else 'attack'
      elif is_mire:action='dodge' if intent=='heavy' else 'guard' if (foe=='mavka' and intent=='brace' or foe=='pilot_marsh_hunter' and intent=='brace') else 'heavy' if state['stamina']>35 and (intent=='brace' or state.get('opening')) else 'attack'
      else:action='heavy' if board.get('opening') or intent=='rest' else DEFENSE[intent]
      if action=='use':state=mire.advance(state,action,consumable='field_wrap',debit={'before':hero.med-med+1,'after':hero.med-med});continue
      if action not in allowed:action='attack' if action!='guard' and 'attack'in allowed else 'guard'
      state=engine.advance(state,action)
    assert state['status']!='active'
    if is_mire:
      cond=state['condition'];hero.wear_percent(weapon,cond['weapon'])
      for p in gear.armor_pieces(state['loadout'],cond):
        i=next(i for i in hero.items if i.equipped_slot==p['slot']);hero.wear_percent(i,p['condition'])
    else:hero.wear(weapon,weapon.durability-state['weaponCondition'])
    hero.end(foe,state['status'],state['hp'],state['stamina'],med,rng,is_hunt)


def cooperative(heroes,foe,rng,candidate):
    config=[]
    for h in heroes:
      load=h.load();shown=gear.show(load,{'weapon': load['weaponCondition'],'armor':load['armorCondition']});
      config.append(dict(id=str(h.i),name=str(h.i),hp=h.char.hp,maxHp=100,stamina=min(h.char.stamina,load['stamina']),maxStamina=load['stamina'],attack=shown['attack'],armor=shown['defense'],damageType=shown['damageType'],attackCost=load['costs']['attack'],aidCharges=int(h.med>0),aidPower=16 if h.med else 0))
    kw={'balance159':True} if candidate else {}
    state=duo.initial(foe,config,seed=rng.getrandbits(64),**kw)
    for _ in range(40):
      if state['status']!='active':break
      moves=[]
      for i in range(2):
        options=duo.available(state,i); h,partner=state['heroes'][i],state['heroes'][1-i]
        if not options:a=None
        elif heroes[i].policy=='blind':a='attack' if 'attack'in options else 'defend'
        elif 'aid'in options and (partner['down'] or partner['hp']<15):a='aid'
        elif h['hp']<15 and partner['hp']<15 and state['enemyHp']>25:a='retreat'
        elif state['intent']=='heavy':a=('defend' if h['hp']<25 else 'cover' if i==state['round']%2 else 'attack')
        elif state['phase']==2 and state['intent']=='brace':a='distract' if i==state['round']%2 else 'attack'
        elif state['intent']=='strike' and h['hp']<21:a='defend'
        else:a='attack'
        moves.append(a if a is None or a in options else 'defend')
      state=duo.turn(state,moves)
    assert state['status']!='active'
    for i,(h,p) in enumerate(zip(heroes,state['heroes'])):
      personal='retreated' if p['retreated'] else 'defeat' if p['defeated'] or p['down'] or state['status']=='defeat' else 'victory' if state['status']=='victory' else 'retreated'
      h.wear_percent(h.items[0],max(0,gear.condition(h.items[0])-p['weaponWear']))
      for item in h.items[1:]:h.wear_percent(item,max(0,gear.condition(item)-p['armorWear']))
      h.end(foe,personal,p['hp'],p['stamina'],p['aidUsed'],rng)


def run(style,seed,candidate):
    rng=random.Random(seed);heroes=[Hero(style,0),Hero(style,1)] if STYLES[style][-1] else [Hero(style,0)]
    snapshots={}
    for day in range(1,31):
      # Four attempted trips/day in one bounded session, one encounter per trip.
      # Style-dependent rest intervals; skipped due to Navi no make-up runs.
      for slot in range(4):
        ready=[]
        for h in heroes:
          now=1_800_000_000 + (day-1)*86400 + slot*(300+h.rest_seconds)
          if h.rest(now):
            h.prep();ready.append(h)
          else:h.count['nav_skipped']+=1
        paired=len(ready)==2 and len(heroes)==2 and ready[0].stage==ready[1].stage and ready[0].stage<len(ready[0].story_route)
        if paired:
          cooperative(ready,ready[0].story_route[ready[0].stage],rng,candidate)
        else:
          for h in ready:solo(h,*h.foe(day,slot),rng)
      if day in DEADLINE:
        snapshots[day]=[dict(h.count,sparks=sparks.public(h.raw,now=h.now)['sparks'],ever_nav=int(h.nav),first_boss=h.first_boss,resources=sum(h.inv.values()),net_resource=sum(h.inv.values())-(sum(BASE_RES.values()) if STYLES[style][0]!='worn' else 0),hp=h.char.hp) for h in heroes]
    return snapshots


def main():
 p=argparse.ArgumentParser();p.add_argument('--runs',type=int,default=32);p.add_argument('--candidate',action='store_true');p.add_argument('--csv',type=Path,required=True);a=p.parse_args()
 if a.candidate and 'balance159' not in inspect.signature(duo.initial).parameters:raise ValueError('candidate engine required')
 rows=[]
 for style in STYLES:
  cohorts={d:[] for d in DEADLINE}
  for seed in range(a.runs):
   for day,heroes in run(style,159000+seed,a.candidate).items():cohorts[day].extend(heroes)
  for day,cs in cohorts.items():
   n=len(cs);avg=lambda k:round(sum(s.get(k,0) for s in cs)/n,2);fights=sum(s.get('victory',0)+s.get('defeat',0)+s.get('retreated',0) for s in cs)
   wins=sum(s.get('victory',0) for s in cs);loss=sum(s.get('defeat',0) for s in cs);ret=sum(s.get('retreated',0) for s in cs);boss=[s['first_boss'] for s in cs if s['first_boss'] is not None]
   rows.append(dict(mode='candidate' if a.candidate else 'baseline',style=style,day=day,characters=n,attempts_mean=avg('attempts'),battles=fights,win_pct=round(100*wins/max(1,fights),1),defeat_pct=round(100*loss/max(1,fights),1),retreat_pct=round(100*ret/max(1,fights),1),deaths_mean=avg('death'),sparks_mean=avg('sparks'),nav_ever_pct=round(100*sum(s.get('ever_nav',0) for s in cs)/n,1),nav_skipped_mean=avg('nav_skipped'),resurrections_mean=avg('resurrections'),heals_used_mean=avg('med'),wear_units_mean=avg('wear'),repair_mean=avg('repair'),net_resources_mean=avg('net_resource'),trophies_mean=avg('trophy'),gatekeeper_clear_pct=round(100*len(boss)/n,1),gatekeeper_attempts_mean=round(statistics.mean(boss),2) if boss else '-',ridge_clear_pct=round(100*sum(s.get('ridge_completed',0) for s in cs)/n,1)))
  print(style,'ok',flush=True)
 with a.csv.open('w') as f:w=csv.DictWriter(f,fieldnames=rows[0],lineterminator="\n");w.writeheader();w.writerows(rows)

if __name__=='__main__':main()
