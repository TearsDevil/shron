"""One directed native route for first equipment improvement; no injected materials."""
from collections import Counter
from app.domains.world import survival
from app.models.game import ItemCategory
from .test_first_evening224 import to_bench,bag
from .test_prologue217 import execute,getstate
from .test_package5_integration import test_client

async def test_real_material_route_lapti(test_client,monkeypatch):
    client,sessions=test_client
    uid,h,me,st=await to_bench(client,monkeypatch,sessions)
    for a in ('first_weapon_crafted','first_weapon_equipped','ready_night','upstairs','door_exited','depart','fallen_birch','pry_bark_with_tool_or_hand','home','first_expedition_resolved','door_entered','loot_deposited_to_chest'):
        st=await execute(client,h,st,a)
    while not st['done']:
        a=st['dialogue']['choices'][0]['id'] if st.get('dialogue') else st['action'];st=await execute(client,h,st,a)
    # The test directs the RNG to feasible known positive-weight events and
    # outcomes, not an artificial grant. Every choice must still be admitted by
    # the real server (conditions, energy, bag, return, inventory, rank, recipe).
    original=survival.random.choices
    targeted={'event':None}
    def chosen(population,weights=None,*args,**kwargs):
        if population and isinstance(population[0],dict):
            if 'id' in population[0] and 'location' in population[0]:
                if targeted['event']:
                    p=next((x for x in population if x['id']==targeted['event']),None)
                    if p is not None:
                        assert weights[population.index(p)]>0
                        return [p]
            elif 'chance' in population[0] and 'loot_gain' in population[0]:
                assert weights[0]>0
                return [population[0]]
        return original(population,weights,*args,**kwargs)
    monkeypatch.setattr(survival.random,'choices',chosen)
    # No rare/regional bonus assumed; preserve ordinary authored loot.
    monkeypatch.setattr(survival.random,'random',lambda:0.999999)
    count=lambda rows:Counter({k:sum(r.quantity for r in rows if r.template_code==k and r.category==ItemCategory.RESOURCE) for k in ('dry_branch','bast','rawhide_strap')})
    route=[]
    for trip in range(1,5):
        st=await execute(client,h,st,'depart:overgrown_edge')
        for _ in range(5):
            stock=count(await bag(sessions,me))
            held={k:v['qty'] for k,v in st['edge']['bag'].items()}
            stock.update(held)
            if stock['bast']>=2 and stock['rawhide_strap']>=1:break
            target='PROP_042_EVT_OE_02' if stock['rawhide_strap']<1 else 'PROP_042_EVT_OE_01'
            targeted['event']=target
            if st['edge'].get('exhausted'):break
            st=await execute(client,h,st,'explore')
            event=st['edge']['event']['id']
            choice='c2' if event in ('PROP_042_EVT_OE_02','PROP_042_EVT_OE_04') else 'c1'
            if event not in ('PROP_042_EVT_OE_02','PROP_042_EVT_OE_04','PROP_042_EVT_OE_01'):
                raise AssertionError(('Unplanned event',event,target))
            st=await execute(client,h,st,choice)
            route.append((trip,event,choice,{k:v['qty'] for k,v in st['edge']['bag'].items()}))
        st=await execute(client,h,st,'home')
        rows=await bag(sessions,me);stock=count(rows)
        if stock['bast']>=2 and stock['rawhide_strap']>=1:
            break
    assert stock['bast']>=2 and stock['rawhide_strap']>=1,route
    before=stock.copy(); bycode={r.template_code:str(r.id) for r in rows if r.category==ItemCategory.RESOURCE}
    book=(await client.get('/crafting/book',headers=h)).json()
    r=await client.post('/crafting/craft',headers=h,json={'version':book['inventory_version'],'base_item_id':bycode['bast'],'binding_item_id':bycode['bast'],'working_part_item_id':bycode['rawhide_strap']})
    assert r.status_code==200,r.text
    item=r.json()['result']['item'];assert item['template_code']=='bast_lapti' and item['id']
    rows=await bag(sessions,me); after=count(rows)
    assert before['bast']-after['bast']==2 and before['rawhide_strap']-after['rawhide_strap']==1
    assert any(str(i.id)==item['id'] for i in rows)
    equip=await client.post('/crafting/equip',headers=h,json={'item_id':item['id'],'equip':True});assert equip.status_code==200,equip.text
    assert any(str(i.id)==item['id'] and i.equipped_slot=='BOOTS' for i in await bag(sessions,me))
    print('DIRECTED MATERIAL ROUTE',trip,route,'crafted',item['template_code'],item['genetics']['stats'])

# Scope real synthetic auth allocation per case to avoid shared-hut state leakage.
import pytest
from tests.test_package5_integration import fresh_hut_per_test
pytestmark = pytest.mark.usefixtures("fresh_hut_per_test")
