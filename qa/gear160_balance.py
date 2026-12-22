"""Paired native, isolated encounter model: full HP and three owned wraps, no telemetry."""
from collections import Counter
import csv, json, os, sys
from pathlib import Path
from statistics import median
from types import SimpleNamespace
from app.domains.combat import gear_062 as gear, sandbox_061 as mire, ridge_067 as ridge, duo157 as duo, gatekeeper_063 as boss, supplies_062
from app.domains.world import hunt087
from hunt087_balance import decision, MIRE, RIDGE

ROOT=Path(__file__).resolve().parents[1]
recipes=json.loads((ROOT/'game_data/recipes_riddles.json').read_text())['recipes']
variants={r['id']:r for r in json.loads(Path(os.environ.get('SHRON_EQUIPMENT160_CATALOG',str(ROOT/'game_data/equipment160.json'))).read_text())['items']}
KITS={
    'naked':(), 'weapon':('knotted_cudgel',), 'armor':('hide_coat','bast_lapti','bark_buckler'),
    'broken':('knotted_cudgel','hide_coat','bast_lapti','bark_buckler'),
    'base':('knotted_cudgel','bast_lapti'), 'medium':('hunter_spear','hide_coat','bast_lapti','bark_buckler'),
    'rare':('160_leech_spear','160_wolf_coat','160_raven_boots','160_hunter_buckler'),
    'best':('160_watch_cleaver','160_wolf_coat','160_raven_boots','160_hunter_buckler','160_frost_ward'),
}
DEFENSE={'pounce':'cover','circle':'flank','screech':'cover','dive':'guard','brace':'flank','thrust':'guard','freeze':'cover','feint':'flank','listen':'lure','swing':'guard','bell':'cover','rampage':'cover'}
def items(name):
    quality=30 if name in ('base','weapon','broken','armor') else 65 if name=='medium' else 80 if name=='rare' else 95
    out=[]
    for code in KITS[name]:
        v=variants.get(code)
        base=v['base'] if v else code
        r=recipes[base]
        dur=v['durability'] if v else r['base_durability']
        out.append(SimpleNamespace(id=code,template_code=base,category=r['category'],equipped_slot=r['equipped_slot'],
            quantity=1,durability=0 if name=='broken' else dur,max_durability=dur,quality_score=quality,
            genetics={'stats':v['stats'] if v else r['base_stats']}))
    return out

def solo(foe,kind,kit,seed,new,tactical):
    rows=items(kit)
    load={**gear.build_loadout(rows,gear160=new),'hp':100}
    raw=next((x.durability for x in rows if x.category=='WEAPON'),0)
    style={'pierce':'quick','slash':'heavy'}.get(load['damageType'],'balanced')
    in_mire=foe in MIRE or foe==boss.ID
    engine=mire if in_mire else ridge
    if kind=='hunt':
        s=hunt087.combat_initial(foe,'cautious','contact',hp=100,stamina=54,max_hp=100,max_stamina=60,
            mire_loadout=load,ridge_kit={'field_wrap':3},style=style,condition=raw,seed=seed)
    elif in_mire:
        s=mire.advance(mire.initial(),'start',load,foe,enemy_seed=seed)
    else:
        s=ridge.start(foe,hp=100,stamina=60,route='shelter',seed=seed,style=style,supplies={'field_wrap':3},
            weapon_condition=raw,combat_balance=153,gear_loadout=load)
    used=0
    for _ in range(80):
        if s['status']!='active': break
        board=engine.view(s)
        allowed={a['id'] for a in board['actions'] if a['enabled']}
        intent=board['enemy']['intent']['id']; opened=bool(s.get('opening'))
        if not tactical: action='attack' if 'attack' in allowed else 'guard'
        elif in_mire:
            if s['hp']<=45 and (intent=='brace' or opened) and used<3 and not supplies_062.reason(s,'field_wrap'):
                s=mire.advance(s,'use',consumable='field_wrap',debit={'before':3-used,'after':2-used});used+=1;continue
            if foe==boss.ID:
                phase=boss.number(s['enemyHp'])
                action='dodge' if intent=='heavy' else 'guard' if s['stamina']<16 or (phase==2 and intent=='brace') else 'heavy' if phase==3 and intent=='brace' else 'attack'
            else: action=decision(foe,s,board,adaptive=True)
        else:
            if s['hp']<=45 and (opened or intent=='rest') and 'field_wrap' in allowed: action='field_wrap'; used+=1
            elif kind=='hunt': action=decision(foe,s,board,adaptive=True)
            elif opened or intent=='rest': action='heavy' if 'heavy' in allowed else 'attack'
            else: action=DEFENSE[intent]
        s=engine.advance(s,action if action in allowed else 'guard')
    return s['status'],s['hp'],used,s['revision']

def pair(foe,kit,seed,new,tactical):
    load=gear.build_loadout(items(kit),gear160=new)
    w=gear.show(load,gear.initial_condition(load))
    heroes=[dict(id=str(i),name=str(i),hp=76,maxHp=76,stamina=56,maxStamina=56,
        attack=w['attack'],armor=w['defense'],attackCost=w['costs']['attack'],aidCharges=1,aidPower=16,
        **({'gearKit':load} if new else {})) for i in range(2)]
    s=duo.initial(foe,heroes,seed=seed,balance159=True)
    for _ in range(80):
        if s['status']!='active': break
        actions=[]
        for i in range(2):
            h,o=s['heroes'][i],s['heroes'][1-i]; options=duo.available(s,i)
            if not options: a=None
            elif not tactical: a='attack'
            elif 'aid' in options and (o['down'] or o['hp']<15): a='aid'
            elif s['intent']=='heavy': a='distract' if i==0 and h['hp']>=25 else 'defend'
            elif (s['intent']=='strike' and h['hp']<21): a='defend'
            else: a='attack'
            actions.append(a if a is None or a in options else 'defend')
        s=duo.turn(s,actions)
    return s['status'],sum(x['hp'] for x in s['heroes']),sum(x['aidUsed'] for x in s['heroes']),s['round']-1

def main(path):
    result=[]
    for kit in KITS:
        for foe,kind in [('bog_wraith','story'),(boss.ID,'story'),('slope_wolf','story'),(ridge.BOSS,'story'),*((f,'hunt') for f in (*MIRE,*RIDGE)),('bog_wraith','duo'),(boss.ID,'duo')]:
            for tactical in (False,True):
                for new in (False,True):
                    runs=[pair(foe,kit,seed,new,tactical) if kind=='duo' else solo(foe,kind,kit,seed,new,tactical) for seed in range(12)]
                    outcomes=Counter(r[0] for r in runs)
                    result.append(dict(kit=kit,kind=kind,foe=foe,policy='tactical' if tactical else 'blind',revision=160 if new else 159,
                        wins=outcomes['victory'],defeats=outcomes['defeat'],retreats=outcomes['retreated'],active=outcomes['active'],
                        median_win_hp=median([r[1] for r in runs if r[0]=='victory']) if outcomes['victory'] else '',
                        mean_heals=round(sum(r[2] for r in runs)/len(runs),2),mean_turns=round(sum(r[3] for r in runs)/len(runs),2)))
    with open(path,'w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=result[0]);writer.writeheader();writer.writerows(result)
if __name__=='__main__': main(sys.argv[1])
