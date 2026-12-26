"""Directed native rules, no database or network."""
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import patch
from app.models.game import CharacterStatus
from app.domains.world import fate203_recovery as r, fate201, fate200, sparks153

NOW=1798182000

def hero(hp=1,st=0,narrative=None):
    return SimpleNamespace(hp=hp,max_hp=100,stamina=st,max_stamina=100,status=CharacterStatus.EXPEDITION,
        narrative={'rest':NOW-120,'recover_until':NOW+600,**(narrative or {})})


def test_held_recovery_uses_existing_clock_once_and_no_grants():
    c=hero();prior={'captivity':'held','stage':None,'wounds':4,'claims':['old'],'custody':{'item':{'state':'lost'}}}
    before=deepcopy(prior)
    with patch('time.time',lambda:NOW):
        obs=r.captive_rest(c,prior,NOW)
        assert (c.hp,c.stamina)==(5,12)
        assert obs==[{'label':'Здоровье','text':'+4'},{'label':'Силы','text':'+12'}]
        assert c.status==CharacterStatus.EXPEDITION and prior==before
        assert c.narrative['recover_until']==NOW+600
        assert r.captive_rest(c,prior,NOW)==[] and (c.hp,c.stamina)==(5,12)
        assert r.carried_wounds(c,prior,NOW)==4
    with patch('time.time',lambda:NOW+86400):
        assert r.captive_rest(c,prior,NOW+86400)
        assert (c.hp,c.stamina)==(50,50) and 'recover_until' not in c.narrative
        assert r.carried_wounds(c,prior,NOW+86400)==4


def test_prison_recovery_preserves_sleepless_and_healthy_caps():
    curses={'sleepless':{'until_step':8,'until_at':NOW+3600}}
    c=hero(narrative={fate201.CONDITIONS:{'step':0,'curses':curses}})
    with patch('time.time',lambda:NOW):
        assert r.captive_rest(c,{'captivity':'held'},NOW)
        assert (c.hp,c.stamina)==(5,6)
        healthy=hero(93,80)
        assert r.captive_rest(healthy,{'captivity':'held'},NOW)==[]
        assert (healthy.hp,healthy.stamina)==(93,80)


def test_active_stage_offline_does_not_heal_and_real_home_healing_clears_residue_only():
    c=hero();prior={'captivity':'held','stage':'S03','wounds':3}
    before=deepcopy(c.narrative)
    assert r.captive_rest(c,prior,NOW)==[]
    assert (c.hp,c.stamina,c.narrative)==(1,0,before)
    prior={'captivity':'released','wounds':3,'claims':['historical']}
    c=hero(100,50,{'recover_until':NOW-1});prev=deepcopy(prior)
    assert r.carried_wounds(c,prior,NOW)==0 and prior==prev
    for raw in ({'poison':1},{'recover_until':NOW+60},{sparks153.KEY:{'sparks':2,'heavy_wound_until':NOW+60}}):
        x=hero(100,50,{'recover_until':NOW-1,**raw})
        assert r.carried_wounds(x,prior,NOW)==3
    assert r.carried_wounds(hero(99,50,{'recover_until':NOW-1}),prior,NOW)==3


def test_legacy_missing_or_future_rest_anchor_does_not_invent_elapsed_time():
    for raw in ({},{'rest':None},{'rest':NOW+100}, {'rest':NOW}):
        c=hero();c.narrative=raw
        assert r.captive_rest(c,{'captivity':'held'},NOW)==[]
        assert (c.hp,c.stamina,c.narrative)==(1,0,raw)


def test_protected_or_held_resources_cannot_make_magic_ready():
    import uuid
    from app.models.game import Item,ItemCategory,ItemRarity
    c=hero(100,100);c.id=uuid.uuid4();c.hut_id=uuid.uuid4()
    w=Item(id=uuid.uuid4(),owner_char_id=c.id,hut_id=c.hut_id,template_code='knotted_cudgel',quantity=1,
           category=ItemCategory.WEAPON,rarity=ItemRarity.COMMON,durability=35,max_durability=35,equipped_slot='MAIN_HAND',genetics={})
    fate200.roll_incantation(w,b'local'*10,'test',force='ash_edge')
    a=Item(id=uuid.uuid4(),owner_char_id=c.id,hut_id=c.hut_id,template_code='ash_dust',quantity=1,
           category=ItemCategory.RESOURCE,genetics={'protected':True},durability=1,max_durability=1)
    run={'step':0,'now':NOW,'custody':{}}
    assert fate200.ready_magic(c,run,[w,a]) is None
    a.genetics={};run['custody'][str(a.id)]={'state':'held'}
    assert fate200.ready_magic(c,run,[w,a]) is None
    run['custody'][str(a.id)]={'state':'returned'}
    assert fate200.ready_magic(c,run,[w,a])=='ash_edge'
    # Native wear surcharge must be affordable; instance resistance may make
    # a lower but real cost available. No broken weapon cast.
    w.durability=4;fate200.inflict(run,'rust_breath')
    assert fate200.ready_magic(c,run,[w,a]) is None
    w.genetics={**w.genetics,'stats':{'wear_reduction_pct':60}}
    assert fate200.ready_magic(c,run,[w,a])=='ash_edge'
    from app.domains.crafting import economy167
    assert economy167.salvage_policy(w)=='valuable'
