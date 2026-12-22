"""Targeted settlement economy model. Reuses 169/168/167 native game policies.
No database or production data. See SHRON_170_MODEL.md for assumptions.
APP_ENV=development GAME_DATA_DIR=$PWD/game_data PYTHONPATH=backend:qa \
 MODEL170_MODE=off python qa/model170.py --runs 16 --styles novice crafter explorer optimal --out /tmp/170off.json
"""
from __future__ import annotations
import asyncio, json, os, statistics, random
from unittest.mock import patch
from collections import Counter, defaultdict
from pathlib import Path
import model169_economy as native
import model168 as trade
import economy167_model as base
from app.core.game_data import game_data_manager
from app.domains.hut.stores import depositable
from app.models.game import ItemRarity

MODE=os.getenv('MODEL170_MODE','off')
CAPTURE=defaultdict(dict)
NEED=None


def stats(values):
    v=sorted(values);n=len(v)
    return {'median':statistics.median(v),'p10':v[int(.1*(n-1))], 'p90':v[int(.9*(n-1))], 'min':v[0], 'max':v[-1]}

class Hero(native.Hero):
    def __init__(self,*args):
        super().__init__(*args)
        self.community_seq=0
        self.community_event=None
        self.community_paid=Counter()
        self.community_starts=Counter()
        self.community_results=Counter()
        self.community_by_type=Counter()
        self.first_donation=None
        self.reserved=Counter()
        self.opportunities={}
        CAPTURE[self.style][self.seed]=self.opportunities

    def surplus(self):
        held=Counter()
        for item in self.char.items:
            if depositable(item) and item.rarity in (ItemRarity.COMMON,ItemRarity.TRASH):held[item.template_code]+=item.quantity
        # First use the existing native craft/repair policy, then reserve actual
        # merchant targets plus extra for two bandages/repair needs. Not a game rule.
        reserve=self.merchant_targets()
        reserve['bast']=max(reserve['bast'],4+self.p.bandage*2)
        reserve['dry_branch']=max(reserve['dry_branch'],4)
        reserve['rusty_nails']=max(reserve['rusty_nails'],2)
        return held-reserve

    async def preparation(self,for_boss=False):
        await super().preparation(for_boss)
        spare=self.surplus()
        self.opportunities[self.n]=dict(spare)
        if MODE=='off':return
        await self.community_tick(spare)

    async def community_tick(self,spare):
        # Call authoritative event lifecycle/targets/classification; SQL history
        # and socket presence are replaced by the one synthetic resident.
        async def actors(_db,_hut,ids):return [self.char] if str(self.char.id) in ids else []
        async def online(_hut):return [str(self.char.id)]
        async def history(_db,_hut,event,stage):
            if stage=='start':self.community_starts[event['code']]+=1
            elif stage=='finish':
                self.community_results[event['status']]+=1
                self.community_by_type[event['code']+':'+event['status']]+=1
        with patch.object(NEED.ws_manager,'get_online_char_ids',online),patch.object(NEED.ws_manager,'away',lambda *_:False),patch.object(NEED,'actors',actors),patch.object(NEED,'history',history):
            await NEED.advance(self.db,self.hut,self.now,initiator=self.char)
            state=NEED.saved(self.hut)
            event=state.get('event')
            if not event or event['status']!='active':return
            # Purposeful player chooses a supply goal after maintaining gear.
            # Keep two wood, two bast (one bandage), one nail. This is less
            # conservative than merchant targets; exact trade-off is measured.
            if MODE=='target':
                held=Counter()
                for item in self.char.items:
                    if NEED.usable(item):held[item.template_code]+=item.quantity
                spare=held-Counter({'dry_branch':2,'bast':2,'rusty_nails':1})
            for code in event['needs']:
                quantity=min(spare[code],NEED.required(event,code))
                if not NEED.amount(event,code,spare[code],quantity):continue
                left=quantity
                for item in list(self.char.items):
                    if item.template_code!=code or not NEED.usable(item):continue
                    take=min(left,item.quantity);item.quantity-=take;left-=take
                    if item.quantity==0:await self.db.delete(item)
                    if not left:break
                assert left==0
                await self.db.commit()
                event['collected'][code]=event['collected'].get(code,0)+quantity
                self.community_paid[code]+=quantity
                self.first_donation=self.first_donation or self.n
                self.count['community_contributions']+=1
            NEED.store(self.hut,state)
            if NEED.outcome(event['needs'],event['collected'])=='success':
                await NEED.finish(self.db,self.hut,state,event,self.now)

    def weights(self):
        weights=super().weights()
        if MODE!='target' or NEED is None:return weights
        event=NEED.saved(self.hut).get('event')
        if event and event['status']=='active':
            # Deliberate gathering, not free supply: native scoring uses actual
            # event odds, costs and loot. Novice continues random choices.
            for code in event['needs']:
                if NEED.required(event,code):weights[code]=weights.get(code,1)+3
        return weights

    def snapshot(self):
        row=super().snapshot()
        row.update(community_paid=dict(self.community_paid),community_results=dict(self.community_results),
                   community_starts=dict(self.community_starts),community_by_type=dict(self.community_by_type))
        row['count']['community_first_donation_attempt']=self.first_donation or 0
        return row


async def main():
    global NEED
    if MODE!='off':
        from app.domains.hut import needs170
        NEED=needs170
        native.settings.enable_needs170=True
        native.settings.enable_chronicle158=True
    native.Hero=Hero
    # The original script swaps `trade.Hero`, `base.Hero` and installs mocks.
    # Keep these mocks and all formulas; wrap the final summary only.
    original=trade.summarize
    def with_community(data):
        # summarize() uses trade.summarize, so call captured original to avoid recursion.
        rows=original(data)
        for r in rows:
            samples=[run[r['horizon']] for run in data[r['style']]]
            for k in ('community_paid','community_results','community_starts','community_by_type'):
                keys=set().union(*(s[k] for s in samples))
                r[k]={i:stats([s[k].get(i,0) for s in samples]) for i in sorted(keys)}
                r['totals'][k]=stats([sum(s[k].values()) for s in samples])
        return rows
    trade.summarize=with_community
    await native.main()
    if capture:=os.getenv('MODEL170_CAPTURE'):
        Path(capture).write_text(json.dumps(CAPTURE,ensure_ascii=False,separators=(',',':'))+'\n')

if __name__=='__main__':asyncio.run(main())
