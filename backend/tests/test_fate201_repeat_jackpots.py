"""Final rebase check: claimed rare outcomes must not falsely recur in prose."""
from app.domains.world import fate201 as f
from copy import deepcopy

def test_rare_claimed_no_false_special_ending():
    c=next(c for s in f.catalogue()['scenes'] for c in s['choices'] if c['id']=='CN12_B'); orig=deepcopy(c)
    assert any(o['id']=='ON12_B_SPARK' for o in f.without_claimed_jackpots(c,{'claims':[]})['outcomes'])
    filtered=f.without_claimed_jackpots(c,{'claims':['spark:one_survivor_echo']})
    assert not any(o['id']=='ON12_B_SPARK' for o in filtered['outcomes'])
    assert any(o.get('when') is None for o in filtered['outcomes']) and c==orig

def test_unique_amber_claim_no_false_second_award():
    c=next(c for s in f.catalogue()['scenes'] for c in s['choices'] if c['id']=='CN09_C'); orig=deepcopy(c)
    assert any(o['id']=='ON09_C_AMBER' for o in f.without_claimed_jackpots(c,{'claims':[]})['outcomes'])
    filtered=f.without_claimed_jackpots(c,{'claims':['find:200_rescued_villager_amber']})
    assert not any(o['id']=='ON09_C_AMBER' for o in filtered['outcomes'])
    assert any(o.get('when') is None for o in filtered['outcomes']) and c==orig
