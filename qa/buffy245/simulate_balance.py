"""Text-author economy projection, not a live/HTTP run (native route tests separate).
No forced outcomes; sample only currently legal authored choices with a fixed RNG.
Mirror the adapter's real resource floors/caps, personal versus local flags and
physical effort discount. Demo start wallets are deliberately ignored.
"""
from collections import Counter
from pathlib import Path
import json, random, statistics
ROOT=Path(__file__).resolve().parents[2]
D={f:json.loads((ROOT/'game_data/buffy245'/f'{f}.json').read_text())['nodes'] for f in ('buffy','b2r','b3')}
PHYSICAL={('buffy',6,1),('buffy',8,1),('b2r',10,2),('b2r',12,0),('b3',14,1),('b3',18,3)}
PROFILES=[('новичок',100,100,0,0,0,True),('осторожный',75,65,1,1,0,True),('опытный',120,110,3,3,2,True),('без экипировки',55,40,0,-1,0,True),('Феликс погиб',100,100,1,2,1,False)]
SPECS=[('MEET','buffy',0,4),('HOUSE','buffy',4,16),('COURT','b2r',0,19),('TRADE','b2r',23,32),('NINTH','b3',0,20)]

def run(seed,profile):
    name,maxhp,maxst,fish,trust,discount,felix=profile
    hp,stamina= maxhp,maxst; xp=0; rng=random.Random(seed)
    prior={}; counts={}; steps=0; paid=[]
    for key,pack,node,terminal in SPECS:
        if key=='TRADE' and not felix:continue
        if key=='HOUSE':local=dict(prior['MEET'])
        elif key=='TRADE':local={k:v for k,v in prior['COURT'].items() if k in {'служу','суд','рядом','ночлег'}};local['свои']=int(trust>=2)
        else: local={'свои':int(trust>=2)}
        while node<terminal:
            opts=[]
            for i,c in enumerate(D[pack][node]['choices']):
                needs=dict(c['need'])
                if c['delta'].get('рыба',0)<0:needs['рыба']=max(needs.get('рыба',0),-c['delta']['рыба'])
                if all((fish if k=='рыба' else local.get(k,0))>=v for k,v in needs.items()):opts.append((i,c))
            if not opts:raise AssertionError((name,key,node,fish,local))
            i,c=rng.choice(opts);steps+=1
            for k,v in c['delta'].items():
                if k=='здоровье':hp=max(1,min(maxhp,hp+v))
                elif k=='силы':stamina=max(0,min(maxst,stamina+(min(-1,v+discount) if v<0 and (pack,node,i) in PHYSICAL else v)))
                elif k=='рыба':fish+=v;assert fish>=0
                elif k=='опыт':xp+=v
                else:
                    local[k]=local.get(k,0)+v
                    if k=='свои':trust=max(-5,min(15,trust+v))
            if c['delta'].get('укус') and key=='MEET':trust=max(-5,trust-1)
            node=c['to']
            if steps>83:raise AssertionError('cycle')
        counts[key]=node
        prior[key]=local
        if key!='MEET':paid.append((key,node))
    return dict(steps=steps,hp=maxhp-hp,stamina=maxst-stamina,xp=xp,fish=fish-profile[3],endings=counts,paid=len(paid))

def main():
    out={}; all_ends=Counter()
    for profile in PROFILES:
        rows=[run(i+2026245,profile) for i in range(1000)]
        ends=Counter(f'{k}:E{v}' for r in rows for k,v in r['endings'].items());all_ends.update(ends)
        out[profile[0]]={'sample':len(rows),'endings':dict(ends),'stats':{k:{'min':min(r[k] for r in rows),'median':statistics.median(r[k] for r in rows),'max':max(r[k] for r in rows)} for k in ('steps','hp','stamina','xp','fish','paid')}}
    report={'scope':'5000 seeded voluntary author-graph projections; no live writes; actual native HTTP final coverage separate; no ambient combat/rest or delayed boons modeled','profiles':out,'allEndings':dict(all_ends),'stalls':0}
    print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
