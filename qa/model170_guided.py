"""One early event per synthetic community, deliberate gathering by a new hero.
Same native shallow domain, no cheats / admin stock, reserve-first, 8 outings.
This estimates *possibility* under an intentional goal, not live success rate.
"""
from __future__ import annotations
import asyncio, json, os, random
from collections import Counter, defaultdict
from pathlib import Path
import model169_economy as native
import model168 as trade
import economy167_model as base
from app.domains.world import survival as surv, sparks153
from app.domains.hut import needs170
from app.models.game import CharacterStatus

CAPTURE=defaultdict(dict)
RESERVE=Counter({'dry_branch':2,'bast':2,'rusty_nails':1})

class Hero(native.Hero):
    def __init__(self,event,seed):
        super().__init__('novice',seed)
        self.event170=event
        self.target=needs170.targets(needs170.DEFINITIONS[event],1)

    def spendable(self):
        hold=Counter()
        for item in self.char.items:
            if needs170.usable(item):hold[item.template_code]+=item.quantity
        return hold

    def score(self,event,choice,edge,road=False):
        # A synthetic idealized gathering policy targets the materials known
        # from the map/card, using actual configured expected values (the UI
        # does not expose these numerical odds).
        held=self.spendable();target=self.target
        weights={k:(5 if held[k]<v+RESERVE[k] else 1) for k,v in target.items()}
        p=surv.odds(self.char,edge,choice,self.char.items,self.raw.get('trail_flags',[]))
        outcomes=choice['possible_outcomes']
        def val(o):
            return sum(weights.get(x,1) for x in o.get('loot_gain',[]))-.24*o.get('wound',{}).get('hp_loss',0)-2*o.get('loot_loss_ratio',0)
        return sum(w*val(o) for w,o in zip(p,outcomes))/sum(p)-sum(choice['action_cost'].get('supplies',{}).values())

    async def run(self):
        first=None
        for self.n in range(1,9):
            random.seed(self.seed*1000003+self.n);self.now+=21600
            if sparks153.public(self.raw,now=self.now)['spirit']:
                due=sparks153.public(self.raw,now=self.now)['returnAt'];self.now=max(self.now,due)
                updated,_=sparks153.resurrect(self.raw,now=self.now);self.raw.update(updated)
            self.char.hp=max(1,self.char.hp);surv.rest(self.char,self.raw,self.now)
            if self.char.status==CharacterStatus.INFIRMARY:self.char.status=CharacterStatus.IDLE
            self.char.room_location='izba'
            # Keep ordinary starter supplies and the same novice crafting policy.
            # No trade or artificial starting material is used.
            await trade.NativeHero.preparation(self)
            await self.db.commit()
            self.raw.pop('return_summary',None)
            await self.shallow()
            self.raw['rest']=self.now;self.raw['rest_s']=0;self.raw['rest_h']=0
            stock=self.spendable()-RESERVE
            if first is None and all(stock[k]>=v for k,v in self.target.items()):first=self.n
        stock=self.spendable()-RESERVE
        CAPTURE[self.event170][self.seed]={'stock':dict(stock),'first':first,'repair_units':sum(self.repair_cost.values()),'crafted':sum(self.crafted.values()),'attempts':self.n}
        return {8:self.snapshot()}

async def main():
    native.Hero=Hero
    base.POLICIES={**base.POLICIES,**{name:base.POLICIES['novice'] for name in needs170.DEFINITIONS}}
    base.CUTS=(8,)
    await native.main()
    path=Path(os.environ['MODEL170_GUIDED_CAPTURE'])
    path.write_text(json.dumps(CAPTURE,ensure_ascii=False,separators=(',',':'))+'\n')
    rows=[]
    for event,draws in CAPTURE.items():
        for count in (1,2,5,10):
            target=needs170.targets(needs170.DEFINITIONS[event],count)
            states=Counter();paid=Counter()
            for k in range(32):
                rng=random.Random(170001+k)
                # Members' results independent; sampling with replacement means
                # not 32 independent observed communities. Real mixed groups vary.
                stock=Counter()
                for _ in range(count):stock.update(rng.choice(tuple(draws.values()))['stock'])
                take={c:min(v,stock[c]) for c,v in target.items()}
                paid.update(take);states[needs170.outcome(target,take)]+=1
            first=Counter(str(v['first']) for v in draws.values())
            rows.append(dict(event=event,count=count,target=target,states=states,paid=paid,first_solo=first))
    Path(os.environ['MODEL170_GUIDED_GROUP']).write_text(json.dumps({'individual':CAPTURE,'groups':rows},ensure_ascii=False,separators=(',',':'))+'\n')
if __name__=='__main__':asyncio.run(main())
