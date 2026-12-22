"""Merchant economy simulation: reuse SHR-167 domain model with native peddler endpoint.
Usage: PYTHONPATH=backend:qa GAME_DATA_DIR=$PWD/game_data APP_ENV=development
  python qa/model168.py --runs 16 --out docs/SHRON_168_MODEL_AFTER.json
For baseline run this same file against isolated 0.8.17 backend/game_data.
All database records are synthetic; no network or production connection.
"""
from __future__ import annotations
import asyncio, copy, json, os, statistics
from collections import Counter
from datetime import datetime, timezone
from types import SimpleNamespace as NS
from unittest.mock import patch
from fastapi import HTTPException
from app.api import hut as hut_api
from app.domains.hut import service as hut_service
from app.domains.hut.stores import depositable
from app.models.game import HutPhase
try:
    from app.domains.hut import peddler168
except ImportError:
    peddler168=None
import economy167_model as base

# Use actual DAY/NIGHT cycles (legacy simulation timestamp predated day-number epoch).
base.START=int(datetime(2026,12,8,0,tzinfo=timezone.utc).timestamp())
NativeHero=base.Hero
NativeSummary=base.summarize
native_cycle=hut_service.compute_msk_cycle
TRADE=os.environ.get('MODEL168_TRADE','native')!='off'

class TradeDB(base.MemoryDB):
    async def scalar(self,stmt):
        params=stmt.compile().params
        entities=[d.get('entity') for d in stmt.column_descriptions] if hasattr(stmt,'column_descriptions') else []
        if any(getattr(e,'__name__','')=='Hut' for e in entities):return self.h.hut
        if any(getattr(e,'__name__','')=='Character' for e in entities):return self.h.char
        if any(getattr(e,'__name__','')=='Item' for e in entities) and any(k.startswith('template_code') for k in params):
            rows=(await self.scalars(stmt)).all()
            return rows[0] if rows else None
        return await super().scalar(stmt)
    async def scalars(self,stmt):
        params=stmt.compile().params
        codes=[v for k,v in params.items() if k.startswith('template_code')]
        cats=[v for k,v in params.items() if k.startswith('category')]
        rows=[i for i in self.h.char.items if i.quantity>0 and (not codes or i.template_code in codes) and (not cats or i.category in cats)]
        return NS(all=lambda: rows)

class Hero(NativeHero):
    def __init__(self,style,seed):
        super().__init__(style,seed)
        old=self.db; self.db=TradeDB(self); self.db.seq=old.seq
        self.hut=NS(id=self.char.hut_id,phase=HutPhase.NIGHT,day_number=0,peddler_stock={},world_flags={})
        self.paid=Counter();self.bought=Counter()

    def merchant_targets(self):
        # Shopping rule: target actual shortages, retain input for own immediate repairs/crafts.
        # A policy can pay surplus ordinary resources, never a valuable unique or quest item.
        needs=Counter({'dry_branch':4,'bast':6,'rags':2,'rawhide_strap':2,'wolf_sinew':2,'rusty_nails':2,'hazel_rod':2,'bog_oak':1,'iron_strip':1,'field_wrap':self.p.bandage})
        if self.style in ('novice','ignore_repair'):
            needs=Counter({'dry_branch':3,'bast':4,'rags':1,'rusty_nails':1,'rawhide_strap':1})
        if self.style=='cautious':needs.update({'rags':1,'bast':2,'rawhide_strap':1})
        if self.chapter>=2 and self.style in ('hunter','crafter','optimal'):
            needs.update({'bog_oak':1,'iron_strip':1,'ash_dust':1,'bone_splinters':1})
        return needs

    def merged_stock(self):
        return peddler168.merged_stock(self.hut) if peddler168 else self.hut.peddler_stock

    async def shop(self):
        if not TRADE:return
        phase,day,_=native_cycle(datetime.fromtimestamp(self.now,tz=timezone.utc))
        # Stock generation and reset are native. The same stock covers every outing of this hut DAY.
        # This model uses one player per synthetic hut, so no competition in same stock.
        hut_service.synchronize_hut_phase(self.hut)
        if phase!=HutPhase.DAY:return
        max_orders=1 if self.style in ('novice','ignore_repair','explorer') else 2
        for _ in range(max_orders):
            held=self.stock()+self.consumables();desired=self.merchant_targets()
            spendable=Counter()
            for item in self.char.items:
                if depositable(item):spendable[item.template_code]+=item.quantity
            eligible=[]
            visible=(peddler168.public_stock(self.merged_stock(),self.char) if peddler168 else self.hut.peddler_stock)
            for key,offer in visible.items():
                if offer.get("locked_reason"):continue
                cand=self.offer_candidate(key,offer,held,spendable,desired)
                if cand:eligible.append(cand)
            if not eligible:break
            score,key,offer=max(eligible,key=lambda c:(c[0],c[1]))
            if not await self.buy(key,offer,day):break

    def offer_candidate(self,key,offer,held,spendable,desired):
        # Baseline and candidate both use the actual offered price and quantity. Candidate
        # can add access/quotes through its own server contract; adapt view once finalized.
        code=offer.get('template_code',key)
        if code.startswith('riddle_') or offer.get('stock',0)<1 or desired[code]<=held[code]:return None
        price=Counter({offer['price_code']:offer['price_qty']})
        if any(spendable[k]-desired[k]<v for k,v in price.items()):return None
        return ((desired[code]-held[code])/sum(price.values()),key,offer)

    async def buy(self,key,offer,day):
        before=self.stock()+self.consumables(); old=copy.deepcopy(self.merged_stock())
        body=hut_api.PeddlerRequest(template_code=key,expected_day=day,expected_stock=offer['stock'])
        try:await hut_api.trade(body,user_id=self.char.user_id,db=self.db)
        except HTTPException:
            assert self.stock()+self.consumables()==before and self.merged_stock()==old
            self.count['trade_rejected']+=1
            return False
        after=self.stock()+self.consumables();self.paid.update(before-after);self.bought.update(after-before)
        self.count['trade_orders']+=1
        return True

    async def preparation(self,for_boss=False):
        await self.shop()
        return await super().preparation(for_boss)

    def snapshot(self):
        r=super().snapshot()
        r.update(trade_paid=dict(self.paid),trade_bought=dict(self.bought),
                 trade_offers=dict(self.merged_stock()),trade_used=sum(self.bought.values()))
        # gained in the mother model only counts native drops/salvage, never merchant output.
        return r

async def load_char(*args,**kwargs):return base.CURRENT.char
async def sync_hut(*args,**kwargs):return args[2] if len(args)>2 else {}
def cycle(now_utc=None):return native_cycle(now_utc or datetime.fromtimestamp(base.CURRENT.now,tz=timezone.utc))

def summarize(data):
    rows=NativeSummary(data)
    def stat(values):
        v=sorted(values);n=len(v)
        return {"median":statistics.median(v),"p10":v[int(.1*(n-1))],"p90":v[int(.9*(n-1))],"min":v[0],"max":v[-1]}
    for r in rows:
        samples=[run[r['horizon']] for run in data[r['style']]]
        for k in ('trade_paid','trade_bought'):
            keys=set().union(*(s[k] for s in samples));r[k]={i:stat([s[k].get(i,0) for s in samples]) for i in sorted(keys)}
            r['totals'][k]=stat([sum(s[k].values()) for s in samples])
        # Native grants include ordinary quest/gear/salvage outputs, per original model.
        # A separate non-merchant gross fraction avoids calling barter a primary source.
        r['self_nontrade_share']=stat([sum(s['gained'].values())/max(1,sum(s['gained'].values())+sum(s['trade_bought'].values())) for s in samples])
    return rows

async def main():
    base.Hero=Hero;base.summarize=summarize
    if peddler168:hut_service.settings.enable_peddler168=True
    with patch.object(hut_api,'load_character',load_char),patch.object(hut_api,'sync_hut',sync_hut),patch.object(hut_api,'compute_msk_cycle',cycle),patch.object(hut_service,'compute_msk_cycle',cycle):
        await base.main()
if __name__=='__main__':asyncio.run(main())
