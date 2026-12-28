"""SHR-NIGHT-234 on the original night230 settlement/receipt path.

The completed-history fixture is directed, not a natural road playthrough.
Actual story reachability is covered by the separately verified content engine.
"""
import asyncio
from types import SimpleNamespace as S

import pytest

from app.core.config import settings
from app.domains.combat.service import resolve_siege_wave_for_hut
from app.domains.hut import night230, siege226, service
from app.domains.world import content232
from app.models.game import Character, Hut, HutPhase

from .test_mire060 import make_hero, items_by_code
from .test_package5_integration import test_client, fresh_hut_per_test
from .test_night230 import Always


CASES = [
    ('wood_guest234','DOOR_TRAPS','CUCKOO','E5','cu_home'),
    ('wet_sentry234','WATCH_GUARD','HAY','E7','hay_twins'),
    ('dry_milk234','HEARTH_MEDIC','HAY','E4','hay_home'),
]
OLD = set(night230.BY_ID) - set(night230.EVENT_FACTS234)


@pytest.mark.parametrize('ident,role,source,ending,fact', CASES)
def test_only_committed_ending_and_wave_post_can_admit(ident,role,source,ending,fact):
    char = S(narrative={})
    data = night230.ledger(char)
    sid = content232.key(source)
    assert len(OLD) == 12
    for duty in (*night230.ROLE_MATS, 'SLEEP'):
        assert set(night230.available_event_ids(char,duty,data)) == OLD
    # Marks from incomplete choices, or an unrelated ending, cannot admit.
    char.narrative = {'roadStories164': {sid: {'stage':'3','flags':[fact],
                      'endingFacts232':{ending:[fact]}, 'endings':['E1']}}}
    assert ident not in night230.available_event_ids(char,role,data)
    char.narrative['roadStories164'][sid]['endings'] = [ending]
    assert set(night230.available_event_ids(char,role,data)) == OLD | {ident}
    for other in (*night230.ROLE_MATS, 'SLEEP'):
        if other != role:
            assert ident not in night230.available_event_ids(char,other,data)
    data['seen'].append(ident)
    assert ident not in night230.available_event_ids(char,role,data)


@pytest.mark.asyncio
@pytest.mark.parametrize('choice',['0','1'])
@pytest.mark.parametrize('ident,role,source,ending,fact', CASES)
async def test_admitted_wave_and_personal_payout_replay(
        ident,role,source,ending,fact,choice,test_client,fresh_hut_per_test,monkeypatch):
    client,sessions = test_client
    for flag in ('enable_fate201','enable_siege226','enable_night230','enable_road_content232','enable_adventure164'):
        monkeypatch.setattr(settings,flag,True)
    monkeypatch.setattr(settings,'app_env','development')
    # Directed deterministic wave roll; this proves admission and transaction,
    # not a new frequency estimate. RNG odds and old role formula are unchanged.
    monkeypatch.setattr(night230,'rng_for',lambda *a,**k:Always())
    day = 314
    clock = [HutPhase.DAY,day,'18:00']
    monkeypatch.setattr(service,'compute_msk_cycle',lambda:tuple(clock))
    cid,headers = await make_hero(client,sessions,arm=True)
    peer,peer_headers = await make_hero(client,sessions,arm=False)
    async with sessions() as db:
        char=await db.get(Character,cid)
        hut=await db.get(Hut,char.hut_id); hid=hut.id
        hut.phase=HutPhase.DAY; hut.day_number=day; hut.world_flags={}; hut.door_hp=150
        char.narrative={**char.narrative,'roadStories164':{
            content232.key(source):{'endings':[ending],
                'endingFacts232':{ending:[fact]}, 'firstSeenAt':'2026-12-27'}},
            night230.KEY:{'pending':None,'receipts':{},'seen':sorted(OLD),'lastEventDay':0}}
        await db.commit()
    async def posture(duty,revision,header=headers):
        r=await client.post('/night/duty',headers=header,json={'duty':duty,'day':day,'revision':revision})
        assert r.status_code==200,r.text
        return r.json()['snapshot']
    snap=await posture(role,0)
    clock[0]=HutPhase.NIGHT
    async with sessions() as db:
        hut=await db.get(Hut,hid,with_for_update=True)
        service.synchronize_hut_phase(hut)
        await db.commit()

    async def resolve(hour):
        async with sessions() as db:
            return await resolve_siege_wave_for_hut(db,hid,hour,expected_day=day)
    prior_wave = await items_by_code(sessions,cid)
    results=await asyncio.gather(resolve(3),resolve(3))
    assert sum(not r.get('skipped') for r in results)==1
    snap=(await client.get('/hut/snapshot',headers=headers)).json()
    report=snap['hut']['night226']
    wave=report['waves'][0]['personal'][str(cid)]
    assert wave['role']==role and wave['power']>0 and wave['xp']>0
    wave_delta=wave['rewards']
    after_wave=await items_by_code(sessions,cid)
    assert all(after_wave[k]==prior_wave[k]+n for k,n in wave_delta.items())
    event,=report['pendingEvents']
    scene=night230.BY_ID[ident]
    assert event['id']==f'{day}:3:{ident}' and event['title']==scene[1] and event['text']==scene[2]
    assert set(event)=={'id','title','text','choices'}
    assert event['choices']==[{'id':str(i),'label':c[0]} for i,c in enumerate(scene[3:])]
    peer_snap=(await client.get('/hut/snapshot',headers=peer_headers)).json()
    assert peer_snap['hut']['night226']['pendingEvents']==[]
    assert str(cid) not in peer_snap['hut']['night226']['waves'][0]['personal']
    # Role changed after the wave: the saved encounter is still personal.
    snap=await posture('SLEEP',snap['hut']['world_flags']['community_rev'])
    assert snap['hut']['night226']['pendingEvents']==[event]
    req={'eventId':event['id'],'choiceId':choice}
    assert (await client.post('/night/event',headers=peer_headers,json=req)).status_code==409
    # While sleeping between waves, no duplicate pending and no duty payout.
    assert (await resolve(13))['active']==0
    assert await items_by_code(sessions,cid)==after_wave
    after_sleep=(await client.get('/hut/snapshot',headers=headers)).json()
    assert after_sleep['hut']['night226']['pendingEvents']==[event]
    # New admission/reward dispatch off: already accepted choice remains valid.
    monkeypatch.setattr(settings,'enable_night230',False)
    _,expected_text,code,n=scene[3+int(choice)]
    paid=await asyncio.gather(*[client.post('/night/event',headers=headers,json=req) for _ in range(2)])
    assert all(r.status_code==200 for r in paid),[(r.status_code,r.text) for r in paid]
    receipt=paid[0].json()['result']
    assert receipt==paid[1].json()['result']
    assert receipt['text']==expected_text and receipt['changes']=={code:n}
    assert receipt['hpDelta']==0 and receipt['xp']>0
    after=await items_by_code(sessions,cid)
    assert after[code]==after_wave[code]+n
    assert {k:after[k]-after_wave[k] for k in after.keys()|after_wave.keys() if after[k]!=after_wave[k]}==receipt['changes']
    assert (await client.post('/night/event',headers=headers,json={**req,'choiceId':str(1-int(choice))})).status_code==409
    reload=(await client.get('/hut/snapshot',headers=headers)).json()['hut']['night226']
    assert reload['pendingEvents']==[] and reload['eventReceipts'][-1]==receipt
    async with sessions() as db:
        char=await db.get(Character,cid)
        assert ident in night230.ledger(char)['seen']
        assert len(night230.ledger(char)['receipts'])==1
        assert char.biography_log[-1]['text']==expected_text
