"""QA220/221 timing: no changed rate, no poll-dependent recovery floor."""
from types import SimpleNamespace
import pytest
from app.core.config import settings
from app.domains.hut import hearth
from app.domains.world import survival, sparks153
from app.models.game import CharacterStatus

NOW=2_000_000_000

def hero(hp=1,stamina=0,status=CharacterStatus.INFIRMARY):
    return SimpleNamespace(hp=hp,max_hp=100,stamina=stamina,max_stamina=100,status=status,skills={},narrative={})

def flags(mode):
    if mode=='cold':return {}
    # Start during, halfway, or ending partway across the recovery deadline.
    start=NOW if mode=='warm' else NOW-hearth.BURN+185 if mode=='ending' else NOW+91
    f={};stock={'dry_branch':2}
    hearth.change(f,stock,'fuel',start);hearth.change(f,stock,'ignite',start)
    return f

@pytest.mark.parametrize('mode',['cold','warm','ending','starting'])
@pytest.mark.parametrize('duration',[120,181,300,600,1801])
def test_recovery_cutoff_independent_of_poll_cadence(mode,duration):
    def settle(stamps):
        c=hero();raw={'rest':NOW,'recover_until':NOW+120,'rest_s':3,'rest_h':7,'warm_fraction':21,
             sparks153.KEY:{'version':1,'sparks':1,'updated_at':NOW,'regen_at':NOW+48*3600}}
        c.narrative=raw
        for stamp in stamps:survival.rest(c,raw,NOW+stamp,hearth_flags=flags(mode))
        return c.hp,c.stamina,c.status,raw
    single=settle([duration])
    for split in ([119,120,duration],[1,17,89,120,duration],[17,91,121,duration] if duration>=121 else [17,91,duration]):
        assert single==settle(split),(mode,duration,single,split)
    assert 'recover_until' not in single[-1] and single[-1][sparks153.KEY]['sparks']==1

def test_measured_cold_and_warm_300s_and_duplicate_boundary():
    for mode,expected in [('cold',(56,68)),('warm',(58,72))]:
        c=hero();r={'rest':NOW,'recover_until':NOW+120}
        survival.rest(c,r,NOW+300,hearth_flags=flags(mode))
        assert (c.hp,c.stamina)==expected
        saved=dict(r)
        survival.rest(c,r,NOW+300,hearth_flags=flags(mode))
        survival.rest(c,r,NOW+200,hearth_flags=flags(mode))
        assert (c.hp,c.stamina)==expected and r==saved

def test_incomplete_recovery_old_missing_anchor_and_nonrecovery_unchanged():
    c=hero();r={'rest':NOW,'recover_until':NOW+120}
    survival.rest(c,r,NOW+119)
    assert (c.hp,c.stamina)==(4,11) and 'recover_until' in r
    survival.rest(c,r,NOW+120)
    assert (c.hp,c.stamina)==(50,50) and 'recover_until' not in r
    # Sparse historical rows do not gain retroactive time before a known anchor.
    c=hero();r={'recover_until':NOW+120}
    survival.rest(c,r,NOW+900,hearth_flags=flags('warm'))
    assert (c.hp,c.stamina)==(50,50)
    # Ordinary rest still +1/30 +1/10 with same +20% actual overlap.
    c=hero(40,15);r={'rest':NOW}
    survival.rest(c,r,NOW+300,hearth_flags=flags('warm'))
    assert (c.hp,c.stamina)==(52,51)
    survival.bed_rest_action(c,r,NOW+300,'bed_sleep')
    assert r['bed_sleep_until']==NOW+600
    survival.rest(c,r,NOW+600,hearth_flags=flags('warm'))
    survival.bed_rest_action(c,r,NOW+600,'bed_collect')
    assert (c.hp,c.stamina)==(100,100)

def test_stable_sleepless_rate_preserved(monkeypatch):
    monkeypatch.setattr(settings,'enable_fate201',True)
    result=[]
    for stamps in ([300],[120,300]):
        c=hero();raw={'rest':NOW,'recover_until':NOW+120,
            'fate201Conditions':{'step':0,'curses':{'sleepless':{'until_step':10000,'until_at':NOW+86400}}}}
        c.narrative=raw
        for t in stamps:survival.rest(c,raw,NOW+t,hearth_flags=flags('cold'))
        assert (c.hp,c.stamina)==(56,59)
        result.append((c.hp,c.stamina,raw))
    assert result[0]==result[1]

# Native auth keeps neighbors within this test but never reuses a prior test's hut.
from tests.test_package5_integration import fresh_hut_per_test
pytestmark = pytest.mark.usefixtures("fresh_hut_per_test")
