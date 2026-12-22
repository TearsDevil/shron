"""Paired native combat, not player telemetry. Same starting stats, seeds, route and policy.
Run GAME_DATA_DIR=$PWD/game_data PYTHONPATH=backend python qa/balance166.py out.csv [candidate].
"""
import csv, sys, os
from functools import lru_cache
from statistics import mean
from collections import Counter
from types import SimpleNamespace
from gear160_balance import recipes, variants, DEFENSE
from hunt087_balance import decision, MIRE, RIDGE
from app.domains.combat import gear_062 as gear, sandbox_061 as mire, ridge_067 as ridge, gatekeeper_063 as boss, supplies_062
from app.domains.world import hunt087, sparks153
KITS={
 'none':(), 'weapon':('knotted_cudgel',), 'starter':('knotted_cudgel','bast_lapti'),
 'armor_only':('hide_coat','bast_lapti','bark_buckler'),
 'preboss':('160_grip_club','hide_coat','bast_lapti'),
 'mire_trophy':('160_leech_spear','hide_coat','bast_lapti','160_hunter_buckler'),
 'common':('hunter_spear','hide_coat','bast_lapti','bark_buckler'),
 'uncommon':('160_grip_club','hide_coat','160_firm_lapti','bark_buckler'),
 'rare':('160_leech_spear','160_wolf_coat','160_raven_boots','160_hunter_buckler'),
 'worn':('hunter_spear','hide_coat','bast_lapti','bark_buckler'),
 'broken':('hunter_spear','hide_coat','bast_lapti','bark_buckler'),
}

def items(name):
    quality=34 if name in ('starter','weapon') else 65 if name in ('uncommon','common','preboss','armor_only','worn','broken') else 80
    out=[]
    for code in KITS[name]:
        v=variants.get(code); base=v['base'] if v else code; r=recipes[base]; dur=v['durability'] if v else r['base_durability']
        out.append(SimpleNamespace(id=code,template_code=base,category=r['category'],equipped_slot=r['equipped_slot'],quantity=1,
            durability=0 if name=='broken' else dur//3 if name=='worn' else dur,max_durability=dur,quality_score=quality,
            genetics={'stats':v['stats'] if v else r['base_stats']}))
    return out

@lru_cache(maxsize=None)
def severity_rates(foe):
    encounter='boss' if foe in (boss.ID,ridge.BOSS) else 'elite' if foe in ('pilot_marsh_hunter','boundary_guard','frost_wanderer','lost_watchman') else 'normal'
    out=Counter(sparks153.resolve_defeat({},now=1760000000,outcome_id='probe:1',encounter=encounter,roll=roll)[1].get('severity') for roll in range(100))
    return out['heavy_wound']/100,out['death']/100

def solo(foe,kind,kit,seed,candidate,policy,stock,hp,stamina):
    rows=items(kit)
    load={**gear.build_loadout(rows,gear160=True), 'hp':100}
    if candidate: load['preparation166']=True
    raw=next((x.durability for x in rows if x.category=='WEAPON'),0)
    style={'pierce':'quick','slash':'heavy'}.get(load['damageType'],'balanced'); is_mire=foe in MIRE or foe==boss.ID
    engine=mire if is_mire else ridge; initial_stamina=min(stamina,load['stamina']) if is_mire else stamina
    if kind=='hunt':
        s=hunt087.combat_initial(foe,'cautious','contact',hp=hp,stamina=max(1,initial_stamina-hunt087.APPROACHES['cautious'].stamina),max_hp=100,max_stamina=100,
            mire_loadout=load,ridge_kit={'field_wrap':stock},style=style,condition=raw,seed=seed)
    elif is_mire:
        s=mire.advance(mire.initial(),'start',load,foe,enemy_seed=seed);s.update(hp=hp,stamina=initial_stamina)
    else:
        s=ridge.start(foe,hp=hp,stamina=stamina,route='shelter',seed=seed,style=style,supplies={'field_wrap':stock},
            weapon_condition=raw,combat_balance=153,gear_loadout=load);s['maxHp']=100;s['maxStamina']=100
    start=s.get('condition') if is_mire else s.get('gearCondition'); used=0;damage=0
    for _ in range(80):
        if s['status']!='active': break
        board=engine.view(s); allowed={a['id'] for a in board['actions'] if a['enabled']}; intent=board['enemy']['intent']['id']; opened=bool(s.get('opening'))
        before=s['hp']
        if policy=='careful' and ((s['hp']<=20 and used>=stock) or ((s.get('condition') if is_mire else s.get('gearCondition')).get('weapon') in (0,None))): action='retreat'
        elif policy=='blind': action='attack' if 'attack' in allowed else 'guard'
        elif is_mire:
            if s['hp']<=55 and (intent=='brace' or opened) and used<stock and not supplies_062.reason(s,'field_wrap'):
                s=mire.advance(s,'use',consumable='field_wrap',debit={'before':stock-used,'after':stock-used-1});used+=1
                damage+=sum(e.get('amount',0) for e in s.get('turnEvents',[]) if e['type']=='damage' and e['target']=='player');continue
            if foe==boss.ID:
                phase=boss.number(s['enemyHp']); action='dodge' if intent=='heavy' else 'guard' if s['stamina']<16 or (phase==2 and intent=='brace' and load['damageType']!='pierce') else 'heavy' if phase==3 and intent=='brace' else 'attack'
            else: action=decision(foe,s,board,adaptive=True)
        else:
            if s['hp']<=55 and (opened or intent=='rest') and 'field_wrap' in allowed: action='field_wrap'; used+=1
            elif kind=='hunt': action=decision(foe,s,board,adaptive=True)
            elif opened or intent=='rest': action='heavy' if 'heavy' in allowed else 'attack'
            else: action=DEFENSE[intent]
        # Sensitivity: a player reads most tells but chooses a plain hit every sixth turn.
        # The error schedule is fixed across all revisions and kits, not a random outcome.
        if policy=='imperfect' and s['revision']%6==0 and 'attack' in allowed: action='attack'
        if action not in allowed: action='guard'
        s=engine.advance(s,action)
        damage+=max(0,before+(min(16,100-before) if action=='field_wrap' else 0)-s['hp']) if not is_mire else sum(e.get('amount',0) for e in s.get('turnEvents',[]) if e['type']=='damage' and e['target']=='player')
    end=s.get('condition') if is_mire else s.get('gearCondition'); wear=max(0,(start.get('weapon') or 0)-(end.get('weapon') or 0))
    armorwear=sum(max(0,p['condition']-end.get('armorPieces',{}).get(p['slot'],p['condition'])) for p in load['armor'] if p['protection'])
    rates=severity_rates(foe) if s['status']=='defeat' else (0,0)
    return s['status'],hp-s['hp'],used,wear,armorwear,rates,s['revision'],damage

def main(path,candidate):
    result=[]
    for kit in KITS:
      for foe,kind in [('bog_wraith','story'),(boss.ID,'story'),('slope_wolf','story'),(ridge.BOSS,'story'),*((f,'hunt') for f in (*MIRE,*RIDGE))]:
       if os.environ.get('BOSSES_ONLY') and foe not in (boss.ID,ridge.BOSS): continue
       for policy in (('imperfect',) if os.environ.get('IMPERFECT_ONLY') else ('blind','tactical','careful')):
        for stock in (0,3):
         for hp,stamina in ((100,100),(75,50)):
          # Gatekeeper 64 paired seeds; other Mire foes deterministic;
          # Ridge exactly 12 offsets (not independent random trials).
          runs=[solo(foe,kind,kit,seed,candidate,policy,stock,hp,stamina) for seed in range(int(os.environ.get('SEED_OFFSET','0')), int(os.environ.get('SEED_OFFSET','0'))+(64 if foe==boss.ID else 12))]
          c=Counter(r[0] for r in runs); n=len(runs); avg=lambda i:round(mean(r[i] for r in runs),2)
          result.append(dict(kit=kit,kind=kind,foe=foe,policy=policy,stock=stock,hp=hp,stamina=stamina,n=n,
              wins=c['victory'],defeats=c['defeat'],retreats=c['retreated'],active=c['active'],mean_net_hp_loss=avg(1),mean_damage_received=avg(7),mean_heals=avg(2),weapon_wear_pct=avg(3),armor_wear_pct_sum=avg(4),heavy_wound_pct=round(100*mean(r[5][0] for r in runs),1),death_pct=round(100*mean(r[5][1] for r in runs),1),mean_turns=avg(6)))
    with open(path,'w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=result[0],lineterminator='\n');w.writeheader();w.writerows(result)
if __name__=='__main__':main(sys.argv[1],len(sys.argv)>2 and sys.argv[2]=='candidate')
