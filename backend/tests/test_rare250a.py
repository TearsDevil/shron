"""250A fixed recipes: genuine inventory/version/repair and native journey actions.

Each directed fixture uses an isolated synthetic character. Access flags and
materials are supplied as fixtures, not a claim of natural campaign completion.
"""
import asyncio
from collections import Counter
from copy import deepcopy
from types import SimpleNamespace
from uuid import UUID

import pytest
from sqlalchemy import select

from app.core.config import settings
from app.core.game_data import game_data_manager
from app.domains.combat import gear_062
from app.domains.crafting import equipment160 as e, economy167, mastery, workshop125
from app.domains.hut.night230 import MATERIALS
from app.domains.world import expedition, fate200, hunt_trophies088
from app.models.game import Character, Item, ItemCategory, ItemRarity
from .test_equipment160 import book, give, make, prepare
from .test_hunt087 import actor, local, isolated, get, go, hunt_response
from .test_mire060 import items_by_code, make_hero, game_view, ok, command
from .test_package5_integration import test_client, fresh_hut_per_test

IDS = tuple(gear_062.FIXED_STATS_250A)
REPAIRS = {
    '160_quiet_step': {'bast': 2, 'rags': 1},
    '160_second_voice': {'bast': 2, 'dry_branch': 1},
    '160_gate_knocker': {'dry_branch': 2, 'rusty_nails': 1},
    '160_last_thaw': {'bast': 2, 'ash_dust': 2},
    '160_third_rooster': {'rusty_nails': 4, 'rags': 2},
    '160_reed_coat': {'bast': 2, 'dry_branch': 2},
}


def kit_row(entry, cfg, *, durability=None):
    base = cfg.recipes_riddles.recipes[entry.base]
    return SimpleNamespace(id=entry.id, quantity=1, template_code=entry.base, category=ItemCategory(base.category),
                           equipped_slot=base.equipped_slot, quality_score=60, max_durability=entry.durability,
                           durability=entry.durability if durability is None else durability,
                           genetics=e._genetics(entry, base))


@pytest.mark.asyncio
async def test_exact_250a_contract_sources_caps_and_art_fallbacks():
    cfg = await game_data_manager.reload('250a-contract')
    rows = e.rows(cfg)
    assert len(rows) == 24 and set(IDS) <= set(rows)
    source_by_code = {row['out']: row for row in workshop125.NIGHT230_RECIPES.values()}
    for code in IDS:
        row = rows[code]
        base = cfg.recipes_riddles.recipes[row.base]
        assert row.craft.rank == row.craft.level in (2, 3)
        assert row.craft.profession in mastery.rules['names']
        assert row.craft.profession in {name for name, _ in mastery.rules['recipes'].values()}
        assert row.craft.cost and len(e.trophy_foes(row)) == 1
        for foe, n in e.trophy_foes(row).items():
            assert n == 1 and 0 < e.trophy_wins(foe) <= 15
            assert hunt_trophies088.TROPHIES[foe].code in row.craft.cost
        upgrade = e._cost(row, object())
        first = next(k for k in row.craft.cost if not k.startswith('hunt_trophy_') and k not in MATERIALS)
        assert Counter(row.craft.cost)-Counter(upgrade) == Counter({first:1})
        assert all(upgrade[k] == n for k,n in row.craft.cost.items() if k.startswith('hunt_trophy_') or k in MATERIALS)
        for mat in row.craft.cost.keys() & MATERIALS:
            assert mat in source_by_code and not MATERIALS & source_by_code[mat]['cost'].keys()
        assert e._repair_cost(row, base) == REPAIRS[code]
        item = kit_row(row,cfg)
        assert e.canonical(code) == row.base
        assert e.metadata(item)['art_code'] == row.base
        assert gear_062.stats_for(item) == row.stats  # no hidden legacy chill/block
        assert fate200.stats(item) == row.stats
        item.durability = 0
        assert mastery.benefits([item]) == (0,0,0,0)
        assert economy167.repair_quote(item,cfg) == REPAIRS[code]
    boots, coat, ward, shield = (kit_row(rows[k],cfg) for k in ('160_quiet_step','160_reed_coat','160_last_thaw','160_third_rooster'))
    assert mastery.benefits([boots])[3] == .20
    assert mastery.benefits([boots,coat])[3] == .25
    assert mastery.benefits([ward,shield])[2] == .35
    loadout=gear_062.build_loadout([ward,shield],gear160=True)
    snap=gear_062.initial_condition(loadout)
    assert gear_062.trait(loadout,snap,'morok_resist_pct') == 35
    assert gear_062.trait(loadout,snap,'block_chance_pct') == 0
    assert gear_062.trait(loadout,snap,'chill_resist_pct') == 0


@pytest.mark.asyncio
@pytest.mark.parametrize('variant', IDS)
async def test_native_forge_upgrade_and_repair(local, monkeypatch, variant):
    c, ss = local
    monkeypatch.setattr(settings, 'enable_equipment160', True)
    cid, h = await actor(c, ss)
    await prepare(ss,cid,level=3,rank=10)
    cfg=game_data_manager.current
    entry=e.rows(cfg)[variant]
    base=cfg.recipes_riddles.recipes[entry.base]
    async with ss() as db:
        char=await db.get(Character,cid)
        base_job=mastery.rules['recipes'][entry.base][0]
        char.skills={**(char.skills or {}),**{'profession_'+job:{'level':3,'exp':20} for job in {entry.craft.profession,base_job}}}
        await db.commit()
    foe,=e.trophy_foes(entry)
    trophy=hunt_trophies088.TROPHIES[foe]
    for code,n in entry.craft.cost.items():
        if code!=trophy.code: await give(ss,cid,code,n*2)
    wrong=next(k for k in hunt_trophies088.TROPHIES if k!=foe)
    await give(ss,cid,trophy.code,2,ItemCategory.QUEST,{'huntTrophy':wrong})
    fresh=await book(c,h)
    recipe=lambda b: next(r for r in b['equipment160']['recipes'] if r['id']==variant)
    assert not recipe(fresh)['ready']
    stock=await items_by_code(ss,cid)
    denied=await make(c,h,variant,fresh['inventory_version'])
    assert denied.status_code==409,denied.text
    assert await items_by_code(ss,cid)==stock
    await give(ss,cid,trophy.code,2,ItemCategory.QUEST,{'huntTrophy':foe})
    # Genuine ordinary crafted blank, not an empty-stat row fabricated solely
    # to pass the old strictly-better predicate. Keep original stats/perks.
    slots={'base_item_id':base.slots.base,'binding_item_id':base.slots.binding,'working_part_item_id':base.slots.working_part}
    part_ids={mat:await give(ss,cid,mat,n) for mat,n in Counter(m for m in slots.values() if m).items()}
    body={'version':(await book(c,h))['inventory_version'],**{field:str(part_ids[mat]) for field,mat in slots.items() if mat}}
    base_made=await c.post('/crafting/craft',headers=h,json=body)
    assert base_made.status_code==200,base_made.text
    blank_item=base_made.json()['result']['item'];blank=blank_item['id']
    assert blank_item['template_code']==entry.base and blank_item['genetics']['stats']
    fresh=await book(c,h);row=recipe(fresh)
    assert row['ready'] and row['stats']==entry.stats and row['repair_cost']
    assert row['profession']['id']==entry.craft.profession and row['profession']['rank']==3
    assert {m['code']:m['quantity'] for m in row['repair_cost']}==REPAIRS[variant]
    assert {m['code']:m['quantity'] for m in row['cost']}==entry.craft.cost
    stock=await items_by_code(ss,cid)
    replies=await asyncio.gather(*(make(c,h,variant,fresh['inventory_version']) for _ in range(2)))
    assert sorted(r.status_code for r in replies)==[200,409],[(r.status_code,r.text) for r in replies]
    item=next(r.json() for r in replies if r.status_code==200)['result']['items'][0]
    assert item['equipment160']['id']==variant and item['genetics']['stats']==entry.stats
    assert item['durability']==item['max_durability']==entry.durability
    assert item['display_rarity']==entry.rarity and item['equipped_slot'] is None
    after=await items_by_code(ss,cid)
    assert stock-after==Counter(entry.craft.cost)
    assert after-stock==Counter({entry.base:1})
    current=await book(c,h)
    upgrade=next(r for r in current['equipment160']['upgrades'] if r['id']==variant and r['upgrade_item_id']==blank)
    assert upgrade['ready'] and upgrade['reforge250a'] and {m['code']:m['quantity'] for m in upgrade['cost']}==e._cost(entry,object())
    assert all(upgrade['upgrade_base_stats250a'][k]==n for k,n in blank_item['genetics']['stats'].items())
    assert upgrade['upgrade_base_durability250a']==blank_item['max_durability']
    refused=await make(c,h,variant,current['inventory_version'],upgrade_item_id=blank)
    assert refused.status_code==409 and 'подтверди' in refused.text and await items_by_code(ss,cid)==after
    result=await make(c,h,variant,current['inventory_version'],upgrade_item_id=blank,confirm_reforge250a=True)
    assert result.status_code==200,result.text
    improved=result.json()['result']['items'][0]
    assert improved['id']==blank and improved['equipment160']['id']==variant
    assert improved['quality_score']>=blank_item['quality_score'] and improved['genetics']['perks']==blank_item['genetics']['perks']
    assert after-(await items_by_code(ss,cid))==Counter(e._cost(entry,object()))
    again=await make(c,h,variant,(await book(c,h))['inventory_version'],upgrade_item_id=blank,confirm_reforge250a=True)
    assert again.status_code==409,again.text
    eq=await c.post('/crafting/equip',headers=h,json={'item_id':item['id']})
    assert eq.status_code==200,eq.text
    assert eq.json()['result']['equipped_slot']==base.equipped_slot
    current=await book(c,h)
    assert current['worn_stats161'][item['id']]==entry.stats
    # Test the normal full-repair path under actual inventory locking. 1/total
    # missing rounds to the entire quoted tariff; no extra trophies charged.
    async with ss() as db:
        physical=await db.get(Item,UUID(item['id']));physical.durability=1
        await db.commit()
    for code,n in REPAIRS[variant].items(): await give(ss,cid,code,n)
    stock=await items_by_code(ss,cid)
    expected=REPAIRS[variant]
    body={'item_id':item['id'],'version':(await book(c,h))['inventory_version']}
    repairs=await asyncio.gather(*(c.post('/crafting/maintain',headers=h,json=body) for _ in range(2)))
    assert sorted(r.status_code for r in repairs)==[200,409],[(r.status_code,r.text) for r in repairs]
    new=(await c.get('/hut/snapshot',headers=h)).json()
    repaired=next(x for x in new['me']['inventory'] if x['id']==item['id'])
    assert repaired['equipped_slot']==base.equipped_slot and repaired['equipment160']==item['equipment160']
    assert repaired['genetics']==item['genetics'] and repaired['quality_score']==item['quality_score']
    assert repaired['durability']==entry.durability
    assert stock-(await items_by_code(ss,cid))==Counter(expected)


@pytest.mark.asyncio
async def test_reforge_preserves_protected_equipped_and_higher_rarity_blanks():
    cfg=await game_data_manager.reload('250a-protection')
    entry=e.rows(cfg)['160_quiet_step'];base=cfg.recipes_riddles.recipes[entry.base]
    data=dict(template_code=entry.base,category=ItemCategory.ARMOR,quantity=1,equipped_slot=None,
              max_durability=base.base_durability,durability=base.base_durability,rarity=ItemRarity.COMMON,
              genetics={'stats':dict(base.base_stats)})
    assert e._upgradable(SimpleNamespace(**data),entry)
    for delta in ({'equipped_slot':'BOOTS'},{'quantity':2},{'durability':0},{'rarity':ItemRarity.MYTHIC},
                  {'genetics':{'questReward':True}},{'genetics':{'storyReward':True}},
                  {'genetics':{'equipment160':'160_firm_lapti'}},{'genetics':{'protected':True}}):
        assert not e._upgradable(SimpleNamespace(**(data|delta)),entry),delta


@pytest.mark.asyncio
async def test_native_earned_wolf_pelt_becomes_quiet_step(local,monkeypatch):
    c,ss=local;monkeypatch.setattr(settings,'enable_equipment160',True)
    cid,h=await actor(c,ss)
    foe='slope_wolf';trophy=hunt_trophies088.TROPHIES[foe]
    async with ss() as db:
        char=await db.get(Character,cid)
        char.narrative={**char.narrative,hunt_trophies088.KEY:{foe:14}}
        await db.commit()
    v=await go(c,h,await get(c,h),'start',enemyId=foe)
    v=await go(c,h,v,'ambush')
    for _ in range(25):
        if v['status']!='active':break
        v=await go(c,h,v,hunt_response(v,foe))
    assert v['status']=='victory' and any(r['code']==trophy.code and r['guaranteed'] for r in v['receipt']['loot'])
    await go(c,h,v,'dismiss')
    await prepare(ss,cid,level=2)
    async with ss() as db:
        char=await db.get(Character,cid);char.skills={**char.skills,'profession_tanner':{'level':2,'exp':8}}
        await db.commit()
    entry=e.rows(game_data_manager.current)['160_quiet_step']
    for code,n in entry.craft.cost.items():
        if code!=trophy.code:await give(ss,cid,code,n)
    got=await make(c,h,entry.id,(await book(c,h))['inventory_version'])
    assert got.status_code==200,got.text
    assert got.json()['result']['items'][0]['equipment160']['id']==entry.id
    assert (await items_by_code(ss,cid))[trophy.code]==0


@pytest.mark.asyncio
async def test_native_road_event_saving_and_actual_gate_knocker_retaliation(test_client,fresh_hut_per_test,monkeypatch):
    c,ss=test_client
    monkeypatch.setattr(settings,'app_env','development')
    monkeypatch.setattr(settings,'enable_equipment160',True)
    cid,h=await make_hero(c,ss,roads=8,hp=95)
    v=await ok(c,h,await game_view(c,h),'depart:road:0:0')
    cfg=game_data_manager.current;rows=e.rows(cfg)
    async def set_event(*gear):
        async with ss() as db:
            char=await db.get(Character,cid)
            raw=deepcopy(char.narrative)
            raw['edge'].update(region=6,encounter='EVT_045_SIS_04',foe=0,visited=['EVT_045_SIS_04'])
            char.narrative=raw;char.hp=95;char.stamina=40
            for i in (await db.scalars(select(Item).where(Item.owner_char_id==cid,Item.equipped_slot.is_not(None)))).all():
                i.equipped_slot=None
            for code in gear:
                row=rows[code];base=cfg.recipes_riddles.recipes[row.base]
                db.add(Item(owner_char_id=cid,hut_id=char.hut_id,template_code=row.base,category=ItemCategory(base.category),
                            quantity=1,equipped_slot=base.equipped_slot,quality_score=60,durability=row.durability,max_durability=row.durability,
                            rarity=ItemRarity(e.STORAGE[row.rarity]),genetics=e._genetics(row,base)))
            await db.commit()
        return await game_view(c,h)
    for kit, cost in [((),10),(('160_quiet_step',),8),(('160_quiet_step','160_reed_coat'),8)]:
        before=await set_event(*kit)
        assert before['edge']['energy']==40 and before['edge']['event']['id']=='EVT_045_SIS_04'
        after=await ok(c,h,before,'c3')
        assert before['edge']['energy']-after['edge']['energy']==cost,after['edge']
        assert next(x['delta'] for x in after['edge']['decisionResult163']['changes'] if x['kind']=='stamina')==-cost
    wounds=[]
    for special in (False,True):
        async with ss() as db:
            char=await db.get(Character,cid);raw=deepcopy(char.narrative)
            raw['edge'].update(region=6,encounter=None,foe=100)
            char.narrative=raw;char.hp=95;char.stamina=40
            for i in (await db.scalars(select(Item).where(Item.owner_char_id==cid,Item.equipped_slot.is_not(None)))).all():
                i.equipped_slot=None
            row=rows['160_gate_knocker'];base=cfg.recipes_riddles.recipes[row.base]
            genes=e._genetics(row,base) if special else {'stats':{'dmg_min':10,'dmg_max':15}}
            db.add(Item(owner_char_id=cid,hut_id=char.hut_id,template_code=row.base,category=ItemCategory.WEAPON,
                        quantity=1,equipped_slot='MAIN_HAND',quality_score=60,durability=58,max_durability=58,
                        rarity=ItemRarity.FINE,genetics=genes))
            await db.commit()
        before=await game_view(c,h)
        assert before['edge']['strikeCost']==2
        after=await ok(c,h,before,'strike')
        assert before['edge']['energy']-after['edge']['energy']==2 and after['edge']['enemy']>0
        wounds.append(before['edge']['hp']-after['edge']['hp'])
    assert wounds==[14,13]
