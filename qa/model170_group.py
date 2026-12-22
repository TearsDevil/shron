"""Settlement event affordability from actual 167/168/169 inventory snapshots.
Separate from longitudinal solo run: independently close one event per scenario.
No free grants, shop/stock competition or changes to native battle mechanics.
"""
from __future__ import annotations
import argparse,json,random
from collections import Counter,defaultdict
from pathlib import Path
from app.domains.hut import needs170
from app.core.game_data import game_data_manager
import asyncio

async def main():
    p=argparse.ArgumentParser();p.add_argument('--capture',required=True,type=Path);p.add_argument('--out',required=True,type=Path);a=p.parse_args()
    await game_data_manager.reload(trigger='170-groups')
    captures=json.loads(a.capture.read_text())
    cap=game_data_manager.current.balance.hut.max_players
    assert cap==10
    populations=(1,2,5,10)
    styles=tuple(captures)
    result=[]
    for count in populations:
        for horizon in (8,32,96):
            for group in (styles if count==1 else ('mixed',)):
                for event,definition in needs170.DEFINITIONS.items():
                    targets=needs170.targets(definition,count)
                    row=dict(count=count,horizon=horizon,policy=group,event=event,targets=targets,results=Counter(),paid=Counter(),tests=32)
                    for sample in range(32):
                        rng=random.Random(170001+sample)
                        # independent settlements with heterogeneous donor policies;
                        # no assumption each member will donate. These are voluntary
                        # reserve-first offers, evaluated at latest snapshot only.
                        members=[rng.choice(styles) if group=='mixed' else group for _ in range(count)]
                        available=Counter()
                        for policy in members:
                            seat=rng.choice(tuple(captures[policy]))
                            available.update(captures[policy][seat][str(horizon)])
                        paid={k:min(v,available[k]) for k,v in targets.items()}
                        # Use actual classification, not a bespoke threshold.
                        end=needs170.outcome(targets,paid)
                        row['results'][str(end)]+=1
                        row['paid'].update(paid)
                    result.append(row)
    # 25 is not a permitted community size. Confirm defensive upper bound only.
    clamp=all(needs170.targets(d,25)==needs170.targets(d,10) for d in needs170.DEFINITIONS.values())
    a.out.write_text(json.dumps({'capacity':cap,'defensive_clamp_25':clamp,'rows':result},ensure_ascii=False,separators=(',',':'))+'\n')
    print(len(result),'rows',sum(x['tests'] for x in result),'group proposals')

if __name__=='__main__':asyncio.run(main())
