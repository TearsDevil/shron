"""Targeted 168 adverse-policy follow-up, not a second economy audit.
Reuse native 168 trade and 167 journey/craft/repair simulations on just crafter/explorer.
Set MODEL169_TRAITS=off|on and MODEL169_SHOP_AFTER_REPAIR=1 to compare the
same 16 seeds with a preparation-first policy; no tariffs/probabilities are changed.
"""
from __future__ import annotations
import os, asyncio, inspect
from collections import Counter
from unittest.mock import patch
import model168 as trade
import economy167_model as base
from app.core.config import settings
from app.domains.combat import gear_062 as gear
try:
    from app.domains.combat import traits169
except ImportError:
    traits169=None
from app.domains.crafting import equipment160

ON=os.environ.get('MODEL169_TRAITS','on')=='on'
AFTER=os.environ.get('MODEL169_SHOP_AFTER_REPAIR')=='1'
NativeHero=trade.Hero
NativeBuild=gear.build_loadout

class Hero(NativeHero):
    def edge(self):
        edge=super().edge()
        if traits169 and ON:
            traits169.pin_journey(edge,self.char.items)
            self.count['trait_pinned_journeys']+=int(bool(edge.get(traits169.FLAG)))
        return edge
    async def preparation(self,for_boss=False):
        if AFTER:
            # Prepare first, shop only remaining stock: no free material, no RNG override.
            await trade.NativeHero.preparation(self,for_boss)
            await self.shop()
        else:
            await super().preparation(for_boss)
    def snapshot(self):
        r=super().snapshot()
        r['count']['property_gear_equipped_at_cut']=sum(bool((i.genetics or {}).get(equipment160.KEY)) and bool(i.equipped_slot) and i.durability>0 for i in self.char.items)
        return r

def load(*args,**kwargs):
    # Model bypasses API entrypoint, so pin the same switch directly at fresh gear loadout.
    if 'trait169' not in inspect.signature(NativeBuild).parameters:
        assert not ON, 'trait169 backend not ready'
        return NativeBuild(*args,**kwargs)
    return NativeBuild(*args,**(kwargs|{'trait169':ON}))

async def main():
    trade.Hero=Hero
    if traits169:settings.enable_traits169=ON
    # The source model is memory-only and carries the original native server domain calls.
    if traits169 is not None:
        native_mark=traits169.mark
        def mark(holder,code):
            result=native_mark(holder,code)
            if result and base.CURRENT is not None:
                base.CURRENT.count['trait_proc_'+code]+=1
            return result
        with patch.object(gear,'build_loadout',load),patch.object(traits169,'mark',mark):
            await trade.main()
    else:
        with patch.object(gear,'build_loadout',load):
            await trade.main()

if __name__=='__main__':asyncio.run(main())
