"""Presentation coverage for active travel catalogues; rewards remain in existing resolver."""
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from app.domains.world import decision_receipt163 as receipts, expedition, secrets131, survival
from tests.test_secrets131 import hero, DAY
from tests.test_weather130 import road


def test_active_long_route_saga_catalogue_has_authored_outcomes():
    groups = (expedition.events, expedition.saga.scenes)
    totals = []
    for group in groups:
        outcomes = [o for event in group.values() for choice in event['choices'] for o in choice['outcomes']]
        assert all(o['narrative'].strip() and len(o['narrative']) >= 32 for o in outcomes)
        totals.append(len(outcomes))
    assert totals == [385, 254]


@pytest.mark.parametrize('chain', secrets131.chains, ids=lambda c: c['id'])
def test_every_secret_receipt_exposes_discovered_authored_history_only(chain):
    raw = {}
    edge = road(secrets131=True, bag={})
    for stage in chain['stages']:
        secrets131.open_scene(edge, chain['region'], stage, '')
        answer = stage.get('riddle', {}).get('answer', 'inspect')
        secrets131.choose(raw, edge, stage, secrets131.action_id(stage, answer))
        assert stage['history'] in edge[receipts.PROSE]
        assert all(other['history'] not in edge[receipts.PROSE] for other in chain['stages'] if other != stage)


@pytest.mark.asyncio
async def test_secret_failure_and_success_receipts_reconnect(monkeypatch):
    from app.core.config import settings
    monkeypatch.setattr(settings,"enable_chronicle158",False)  # pure receipt fixture; signed chronicle tests use real rows
    stage = next(s for s in secrets131.by_id.values() if 'riddle' in s and s.get('reward'))
    chain = next(c for c in secrets131.chains if stage in c['stages'])
    region = next(i for i, row in enumerate(expedition.regions) if row['id'] == chain['region'])
    edge = road(secrets131=True, region=region, solved=3, bag={})
    raw = {'edge': edge, 'revision': 15, secrets131.STATE:[s['id'] for s in chain['stages'][:-1]]}
    char = hero(narrative=deepcopy(raw))
    db = AsyncMock()
    monkeypatch.setattr(survival, 'inventory', AsyncMock(return_value=[]))
    def public():
        return survival.present(char, deepcopy(char.narrative['edge']), air=DAY)
    await survival.advance(db, char, secrets131.opening(stage), public_before=public())
    wrong = next(c['id'] for c in stage['riddle']['choices'] if c['id'] != stage['riddle']['answer'])
    for _ in range(2):
        await survival.advance(db, char, secrets131.action_id(stage, wrong), public_before=public())
        assert 'Не сходится' in public()[receipts.KEY]['text']
        assert stage['history'] not in public()[receipts.KEY]['text']
    await survival.advance(db, char, secrets131.action_id(stage, stage['riddle']['answer']), public_before=public())
    result=public()[receipts.KEY]
    assert stage['history'] in result['text']
    assert any(d['code']==stage['reward'] and d['delta']==1 for d in result['changes'] if d['kind']=='bag')
    char=hero(narrative=deepcopy(char.narrative))
    assert public()[receipts.KEY]==result


def test_delayed_prose_only_at_maturity_and_once():
    effect=next(iter(survival.effects.values()))
    raw={'journeys':1,'trail_flags':[effect['trigger_flag']]}
    edge={'bag':{}}
    assert survival.after_trip(raw,edge)==[]
    raw['journeys']+=effect['delay_expeditions']
    assert effect['description'] in survival.after_trip(raw,edge)
    assert survival.after_trip(raw,edge)==[]


def test_ambush_strike_receipt_context_is_known_enemy_only():
    assert receipts.locate({'enemy':5,'title':'Чернолесье'}, 'strike')['choice']=='Ударить'
    assert receipts.locate({'title':'Чернолесье'}, 'strike') is None

# Enumerate the resolver, not merely the JSON schema. The deterministic RNG
# injection chooses each catalogued result exactly once, with optional regional
# drops disabled. No production state or ability/loot formula is mocked.
BASE_OUTCOMES=[(e,c,i) for e in survival.catalog.values() for c in e['choices'] for i,_ in enumerate(c['possible_outcomes'])]

@pytest.mark.asyncio
@pytest.mark.parametrize('event,choice,index',BASE_OUTCOMES,ids=[f"{e['id']}-{c['id']}-{i}" for e,c,i in BASE_OUTCOMES])
async def test_every_short_outcome_reaches_public_receipt(event,choice,index,monkeypatch):
    import json
    from app.models.game import ItemCategory
    import random
    from uuid import uuid4
    char=hero(traits={},hp=100,max_hp=100,stamina=100,max_stamina=100)
    stock=[SimpleNamespace(id=uuid4(),template_code=code,category=ItemCategory.RESOURCE,
                           quantity=20,equipped_slot=None,durability=0,max_durability=0,genetics={})
           for code in ('dry_branch','bast')]
    edge=dict(area=event['location'],event=event['id'],phase='day',sick=False,bag={},stock=survival.stock(stock),visited=[event['id']],notice='')
    raw={};db=AsyncMock();outcome=choice['possible_outcomes'][index]
    before=receipts.capture(char,edge,stock)
    monkeypatch.setattr(random,'choices',lambda options,**kwargs:[options[index]])
    monkeypatch.setattr(random,'random',lambda:0.999999)
    await survival.resolve(db,char,raw,edge,choice,items=stock)
    after=receipts.capture(char,edge,stock)
    result=receipts.create(1,dict(title=event['title'],choice=choice['label'],eventId=event['id']),before,after,edge[receipts.PROSE])
    assert result['text'].startswith(outcome['narrative'])
    edge[receipts.KEY]=json.loads(json.dumps(result,ensure_ascii=False))
    char.narrative={'edge':edge}
    # The published engine view includes the server-confirmed receipt once and
    # does not expose unchosen narratives from possible_outcomes.
    visible=survival.present(char,edge)
    assert visible[receipts.KEY]==result
    assert 'possible_outcomes' not in visible
