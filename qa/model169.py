"""Paired 169 combat exercise using the same actual engines and policy as balance166.
APP_ENV=development GAME_DATA_DIR=$PWD/game_data PYTHONPATH=backend:qa python qa/model169.py --out docs/SHRON_169_MODEL_COMBAT.csv
This is conditional isolated encounter QA, not Production telemetry or a natural playthrough.
"""
from __future__ import annotations
import argparse, csv, asyncio, copy, json
from collections import Counter
from functools import lru_cache
from pathlib import Path
from statistics import mean
from types import SimpleNamespace
from unittest.mock import patch
import balance166 as base
from app.core.config import settings
from app.core.game_data import game_data_manager
from app.domains.crafting import equipment160
from app.domains.combat import gear_062 as gear, sandbox_061 as mire, ridge_067 as ridge, gatekeeper_063 as boss, duo157 as duo
from hunt087_balance import MIRE,RIDGE
import gear160_balance as original

# Same existing item instances, stats, quality and starting condition in both modes.
# Full hypothetical high-end combos may require both bosses already cleared; they are stress tests,
# not assertion of a natural initial-progression acquisition route.
KITS={
 'common':('hunter_spear','hide_coat','bast_lapti','bark_buckler'),
 'uncommon':('160_grip_club','160_road_coat','160_firm_lapti','bark_buckler','160_bark_ward'),
 'leech_combo':('160_leech_spear','160_wolf_coat','160_raven_boots','160_hunter_buckler','160_bark_ward'),
 'crusher_combo':('160_marsh_crusher','160_wolf_coat','160_raven_boots','160_hunter_buckler','160_bark_ward'),
 'pike_combo':('160_boundary_pike','160_wolf_coat','160_raven_boots','160_hunter_buckler','160_frost_ward'),
 'watch_combo':('160_watch_cleaver','160_wolf_coat','160_raven_boots','160_hunter_buckler','160_frost_ward'),
}
FOES=[('bog_wraith','story'),(boss.ID,'story'),('slope_wolf','story'),(ridge.BOSS,'story'),*((f,'hunt') for f in (*MIRE,*RIDGE))]
GEAR_BUILD=gear.build_loadout
MIRE_ADVANCE=mire.advance
RIDGE_ADVANCE=ridge.advance

@lru_cache(maxsize=None)
def templates(kit,condition):
    cfg=game_data_manager.current
    out=[]
    quality=65 if kit in ('common','uncommon') else 80
    for code in KITS[kit]:
        entry=equipment160.rows(cfg).get(code)
        bc=entry.base if entry else code
        r=cfg.recipes_riddles.recipes[bc]
        dur=entry.durability if entry else r.base_durability
        genes=equipment160._genetics(entry,r) if entry else {'stats':dict(r.base_stats)}
        # Property recognition must use real canonical template and variant identity; no fake stats/IDs.
        out.append(SimpleNamespace(id=code,template_code=bc,category=r.category,equipped_slot=r.equipped_slot,quantity=1,
            durability=0 if condition=='broken' else dur//3 if condition=='worn' else dur,max_durability=dur,quality_score=quality,
            genetics=genes))
    return out


def cases():
    for kit in KITS:
        for condition in ('intact','worn','broken'):
            # Intact and damaged test all foes; broken same comparison, avoid redundant excessive seeds.
            for foe,kind in FOES:
                for policy in ('blind','tactical','imperfect','careful') if foe in (boss.ID,ridge.BOSS) else ('blind','tactical'):
                    for hp,stamina,stock in ((100,100,3),(75,50,0)):
                        if condition=='broken' and policy not in ('blind','tactical'):continue
                        yield kit,condition,foe,kind,policy,hp,stamina,stock


def solo(case,seed,enabled,trace=None):
    kit,condition,foe,kind,policy,hp,stamina,stock=case
    n=0
    final={}
    def build(items,**kw):return GEAR_BUILD(items,**(kw|{'gear160':True,'preparation166':True,'trait169':enabled}))
    def track(engine):
        def wrapper(*args,**kwargs):
            nonlocal n,final
            result=engine(*args,**kwargs);n+=1;final=result
            if trace is not None:
                before=args[0]; action=args[1]
                trace.append(dict(action=action,revision=result.get('revision'),intent=before.get('intent'),phase_before=boss.number(before['enemyHp']) if before.get('enemyHp') is not None else None,
                                  hp_before=before.get('hp'),stamina_before=before.get('stamina'),enemy_before=before.get('enemyHp'),hp_after=result.get('hp'),stamina_after=result.get('stamina'),enemy_after=result.get('enemyHp'),
                                  status=result.get('status'),effect=result.get('trait169_notice'),weapon=result.get('condition',{}).get('weapon')))
            return result
        return wrapper
    with patch.object(base,'items',lambda _:copy.deepcopy(templates(kit,condition))),patch.object(gear,'build_loadout',build),\
         patch.object(mire,'advance',track(MIRE_ADVANCE)),patch.object(ridge,'advance',track(RIDGE_ADVANCE)):
        r=base.solo(foe,kind,kit,seed,True,policy,stock,hp,stamina)
    assert final and final['status']==r[0] and n>0
    # These are the native terminal outcomes rather than policy predictions. Include final enemy HP as a useful stress metric.
    used=tuple(sorted(final.get('trait169Used',())))
    assert len(used)==len(set(used)), ('repeated trait trigger',case,seed,used)
    return (*r,final['enemyHp'],final.get('stamina',0),used)


def duo_probe(debug=False):
    # Even explicitly pinned solo data must not accidentally change any team outcome.
    checked=0
    for kit in ('crusher_combo','pike_combo','watch_combo'):
        for foe in ('bog_wraith',boss.ID):
            for tactical in (False,True):
                def run(enabled,seed):
                    def build(items,**kw):return GEAR_BUILD(items,**(kw|{'gear160':True,'preparation166':True,'trait169':enabled}))
                    with patch.object(original,'items',lambda _:copy.deepcopy(templates(kit,'intact'))),patch.object(gear,'build_loadout',build):
                        return original.pair(foe,kit,seed,True,tactical)
                for seed in range(2 if debug else 12):
                    a,b=run(False,seed),run(True,seed)
                    assert a==b,('duo trait leaked',kit,foe,tactical,seed,a,b)
                    checked+=1
    return checked


def main(path,debug=False,kit_filter=None):
    rows=[]; total=0; blocked=0;newguaranteed=[]
    for case in cases():
        kit,condition,foe,kind,policy,hp,stamina,stock=case
        if kit_filter and kit!=kit_filter:continue
        if debug and (kit not in ('crusher_combo','common') or foe not in (boss.ID,ridge.BOSS,'pilot_leech') or condition=='worn'):continue
        ns=2 if debug else 64 if foe==boss.ID else 12
        off=[solo(case,seed,False) for seed in range(ns)]
        on=[solo(case,seed,True) for seed in range(ns)]
        if condition=='broken' or kit=='common':
            assert off==on,('inactive-trait regression',case,off,on)
            blocked+=ns
        total+=ns*2
        row=dict(kit=kit,condition=condition,foe=foe,kind=kind,policy=policy,hp=hp,stamina=stamina,stock=stock,pairs=ns)
        for field,rr in [('off',off),('on',on)]:
            cnt=Counter(r[0] for r in rr)
            row.update({field+'_wins':cnt['victory'],field+'_defeats':cnt['defeat'],field+'_retreated':cnt['retreated'],field+'_active':cnt['active']})
            for v,ix in [('net_hp_loss',1),('heals',2),('weapon_wear_pct',3),('armor_wear_pct_sum',4),('turns',6),('damage',7),('enemy_hp_remaining',8),('stamina_remaining',9)]:
                row[field+'_'+v]=round(mean(r[ix] for r in rr),3)
            row[field+'_death_pct']=round(100*mean(r[5][1] for r in rr),3)
        row['wins_new']=sum(a[0]!='victory' and b[0]=='victory' for a,b in zip(off,on))
        row['wins_lost']=sum(a[0]=='victory' and b[0]!='victory' for a,b in zip(off,on))
        row['changed_pairs']=sum(a!=b for a,b in zip(off,on))
        row['worst_added_damage']=max(b[7]-a[7] for a,b in zip(off,on))
        proc_counts=Counter(prop for r in on for prop in r[10])
        row['trigger_pairs']=sum(bool(r[10]) for r in on)
        row['properties_triggered']=';'.join(f'{k}:{v}' for k,v in sorted(proc_counts.items()))
        if foe in (boss.ID,ridge.BOSS) and row['off_wins']<ns and row['on_wins']==ns:
            newguaranteed.append(case)
            print('newly all-win',case,row['off_wins'],'→',row['on_wins'],flush=True)
        rows.append(row)
        if len(rows)%150==0:print('paired scenarios completed',len(rows),flush=True)
    with open(path,'w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n');w.writeheader();w.writerows(rows)
    duos=duo_probe(debug)
    print(f'{len(rows)} paired scenarios, {total} encounters; {blocked} control pairs identical; {duos} duo pairs identical; newly all-win boss scenarios={newguaranteed}',flush=True)


def parity_probe(path):
    # Hardened rollback markers are exact revisions instead of old booleans. Recheck
    # actual legal guard->attack trajectories in each foe and gear condition without
    # repeating the full grid of unaffected cases.
    raw=list(csv.DictReader(path.open(encoding='utf-8')))
    selected={}
    for row in raw:
        m=row['properties_triggered']
        if '160_grip_club' not in m and '160_hunter_buckler' not in m:continue
        marker='grip' if '160_grip_club' in m else 'buckler'
        key=(marker,row['foe'],row['kind'],row['condition'])
        selected.setdefault(key,row)
    pairs=0
    for row in selected.values():
        case=tuple(row[k] for k in ('kit','condition','foe','kind','policy'))+tuple(int(row[k]) for k in ('hp','stamina','stock'))
        ns=int(row['pairs']);pairs+=ns
        rr=[solo(case,seed,True) for seed in range(ns)]
        off=[solo(case,seed,False) for seed in range(ns)]
        for field,res in (('on',rr),('off',off)):
            for k,v in (('wins','victory'),('defeats','defeat'),('retreated','retreated')):
                assert sum(r[0]==v for r in res)==int(row[field+'_'+k]),('guard-marker outcome mismatch',case,field,k)
            for v,ix in [('net_hp_loss',1),('heals',2),('weapon_wear_pct',3),('armor_wear_pct_sum',4),('turns',6),('damage',7),('enemy_hp_remaining',8),('stamina_remaining',9)]:
                assert abs(round(mean(r[ix] for r in res),3)-float(row[field+'_'+v]))<1e-6, ('guard-marker numerical mismatch',case,field,v)
        proc=Counter(p for r in rr for p in r[10])
        assert ';'.join(f'{k}:{v}' for k,v in sorted(proc.items()))==row['properties_triggered'],('guard-marker proc mismatch',case,proc,row['properties_triggered'])
    print(f'Guard-marker parity: {len(selected)} settings, {pairs} pairs, numeric results and native property activations identical')


def trace_probe(path):
    case=('watch_combo','worn',boss.ID,'story','tactical',100,100,3)
    t0=[];t1=[];v0=solo(case,17,False,t0);v1=solo(case,17,True,t1)
    # Replay the legal original actions with enabled properties and exactly the same seed.
    load={**GEAR_BUILD(copy.deepcopy(templates('watch_combo','worn')),gear160=True,preparation166=True,trait169=True),'hp':100}
    s=MIRE_ADVANCE(mire.initial(),'start',load,boss.ID,enemy_seed=17);s.update(hp=100,stamina=load['stamina']);used=0
    replay=[]
    for e in t0[1:]:
        a=e['action']
        if s['status']!='active':break
        if a=='use':
            if base.supplies_062.reason(s,'field_wrap'):raise AssertionError(('use unavailable',s['revision']))
            s=MIRE_ADVANCE(s,a,consumable='field_wrap',debit={'before':3-used,'after':2-used});used+=1
        else:
            if a not in {x['id'] for x in mire.view(s)['actions'] if x['enabled']}:raise AssertionError(('action unavailable',s['revision'],a))
            s=MIRE_ADVANCE(s,a)
        replay.append({k:s.get(k) for k in ('revision','hp','enemyHp','stamina','status','trait169_notice')}|{'action':a})
    path.write_text(json.dumps({'case':case,'seed':17,'off_result':v0,'on_adaptive_result':v1,'off_turns':t0,'on_adaptive_turns':t1,'on_fixed_commands':replay,
        'fixed_result':{'status':s['status'],'hp':s['hp'],'enemyHp':s['enemyHp'],'stamina':s['stamina'],'revision':s['revision'],'wraps':used}},ensure_ascii=False,separators=(",",":"))+'\n')
    print('Seed 17 native fixed-command replay',s['status'],s['hp'],s['enemyHp'],s['revision'],used)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',required=True,type=Path);p.add_argument('--debug',action='store_true');p.add_argument('--kit',choices=list(KITS));p.add_argument('--trace',action='store_true');p.add_argument('--parity',action='store_true');a=p.parse_args()
    settings.enable_equipment160=True;settings.enable_gear160=True;settings.enable_traits169=True
    asyncio.run(game_data_manager.reload(trigger='trait169-model'))
    trace_probe(a.out) if a.trace else parity_probe(a.out) if a.parity else main(a.out,a.debug,a.kit)
