"""Verify native resolver hooks, privacy and no duplicate records on replay.

Uses the same disposable signed command integration tests; spies preserve actual
memory writes in the resolver transaction, and no new gameplay fixtures are needed.
"""
import os
from collections import Counter

import pytest
from sqlalchemy import text
from app.core.config import settings
from app.domains.world import decision_memory196 as memory
from . import test_coop156_integration as coop, test_floor172 as floor2, test_floor174 as floor3
from . import test_floor176 as floor4, test_voices072 as voices
from .test_package5_integration import test_client, fresh_hut_per_test

pytestmark = pytest.mark.skipif(os.getenv('ENABLE_DECISION_MEMORY196','').lower() != 'true',
                                reason='Explicit isolated decision-memory SQL required')

@pytest.fixture
def seen(monkeypatch):
    monkeypatch.setattr(settings, 'enable_decision_memory196', True)
    observed = []
    actual = memory.record
    async def spy(db, char, **payload):
        observed.append((char.user_id, payload))
        await actual(db,char,**payload)
    monkeypatch.setattr(memory,'record',spy)
    return observed

async def persisted(sessions, seen):
    async with sessions() as db:
        for uid in {u for u,_ in seen}:
            rows = (await db.execute(text('SELECT scope,stage_id,decision_id,result,repeat_count FROM public.shron_memory196 WHERE user_id=:u'),{'u':uid})).mappings().all()
            for owner,payload in seen:
                if owner != uid: continue
                matches=[r for r in rows if r['scope']==payload['scope'] and r['stage_id']==str(payload['stage_id']) and r['decision_id']==payload['decision_id'] and r['result']==payload['result']]
                assert len(matches)==1, payload
                assert matches[0]['repeat_count']==sum(1 for u,p in seen if u==uid and p['scope']==payload['scope'] and p['stage_id']==payload['stage_id'] and p['decision_id']==payload['decision_id'] and p['result']==payload['result'])

@pytest.mark.asyncio
async def test_voice_memory_after_accepted_response(test_client,monkeypatch,seen):
    await voices.test_disposable_dialogues_revision_eligibility_and_no_economy(test_client,monkeypatch)
    rows=[(u,p) for u,p in seen if p['scope']=='voices072']
    assert len(rows)==5
    assert {p['stage_id'] for _,p in rows}=={'meet_borislav','first_workbench','first_expedition','gatekeeper_return','gatekeeper_warning'}
    assert all(p['decision_label'] and p['result'] for _,p in rows)
    await persisted(test_client[1],rows)

@pytest.mark.asyncio
async def test_coop_memory_each_member_own_choice_and_consequence(test_client,monkeypatch,seen,fresh_hut_per_test):
    monkeypatch.setattr(settings,'enable_coop156',True)
    await coop.test_coop_signed_api(test_client,monkeypatch)
    rows=[(u,p) for u,p in seen if p['scope']=='coop156']
    assert len(rows)==8 and sorted(Counter(u for u,_ in rows).values())==[4,4]
    for uid,p in rows:
        if 'Следопыт удержал опору.' in p['result']:
            assert p['decision_id']=='cross_together' and 'Светонос отметил тропу.' not in p['result']
        if 'Светонос отметил тропу.' in p['result']:
            assert p['decision_id']=='keep_light' and 'Следопыт удержал опору.' not in p['result']
    assert len({(uid,p['source']) for uid,p in rows})==8
    await persisted(test_client[1],rows)

@pytest.mark.asyncio
@pytest.mark.parametrize('which',[2,3,4])
async def test_floor_choice_is_captured_before_later_report_without_future_text(test_client,monkeypatch,seen,which):
    for flag in ('enable_floor172','enable_floor174','enable_floor176','enable_grave173','enable_memory175','five_sparks153_enabled'):
        monkeypatch.setattr(settings,flag,True)
    for flag in ('enable_coop156','enable_coop157'):
        monkeypatch.setattr(settings,flag,False)
    monkeypatch.setattr(settings,'app_env','development')
    if which==2:
        await floor2.test_story_sequence_open_navigation_reconnect_and_flag_off(test_client,monkeypatch)
        scope='floor172'
    elif which==3:
        await floor3.test_two_players_share_paid_passage_and_restoration_not_personal_choices(test_client,monkeypatch)
        scope='floor174'
    else:
        # One accepted reaction plus replay and denied alternative already covered by native fixture.
        await floor4.test_prior_branch_private_reactions_and_cascade(test_client,monkeypatch,'keep','question','Умолчал')
        scope='floor176'
    rows=[(u,p) for u,p in seen if p['scope']==scope]
    assert len(rows)==2
    (u,choice),(v,report)=rows
    assert u==v and choice['stage_id']=='decision' and report['stage_id']=='report'
    assert choice['result'].startswith('Принято решение:') and report['result'] not in choice['result']
    assert report['result'] and choice['decision_id']=='question'
    await persisted(test_client[1],rows)
