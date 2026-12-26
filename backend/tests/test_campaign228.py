"""Pure generation, protocol and launch guards. No DB needed."""
import time,uuid
import pytest
from fastapi import HTTPException
from app.core.config import settings
from app.core import campaign228 as c
from app.domains.auth.telegram import issue_session_token,decode_session_token

def configure(monkeypatch):
    monkeypatch.setattr(settings,"campaign228_id",str(uuid.uuid4()))
    monkeypatch.setattr(settings,"campaign228_epoch",2)
    monkeypatch.setattr(settings,"campaign228_started_at",int(time.time())-5)
    monkeypatch.setattr(settings,"secret_key","synthetic-campaign-secret-stable-222222222222")
    return c.configured()

def blank(monkeypatch):
    for k,v in (("campaign228_id",""),("campaign228_epoch",0),("campaign228_started_at",0)):
        monkeypatch.setattr(settings,k,v)

def denied(callback,code):
    with pytest.raises(HTTPException) as e:
        callback()
    assert e.value.status_code==code

def test_claims_stable_and_not_legacy(monkeypatch):
    blank(monkeypatch)
    uid=uuid.uuid4()
    old=issue_session_token(uid,123)
    world=configure(monkeypatch)
    denied(lambda:decode_session_token(old),401)
    a=decode_session_token(issue_session_token(uid,123))
    b=decode_session_token(issue_session_token(uid,123))
    assert a["campaign228"]==world.id
    assert a["campaignEpoch228"]==2
    assert a["generation228"]==b["generation228"]
    assert c.generation(world,uuid.uuid4())!=a["generation228"]

def test_wrong_epoch_wrong_uid_and_legacy_restart_rejected(monkeypatch):
    configure(monkeypatch)
    uid=uuid.uuid4()
    t=issue_session_token(uid,123)
    a=decode_session_token(t)
    denied(lambda:c.validate_claims({**a,"sub":str(uuid.uuid4())}),401)
    denied(lambda:c.validate_claims({**a,"campaignEpoch228":True}),401)
    denied(lambda:c.validate_claims({**a,"campaignEpoch228":1}),401)
    blank(monkeypatch)
    denied(lambda:decode_session_token(t),401)

def test_protocol_and_telegram_timestamp_fail_closed(monkeypatch):
    configure(monkeypatch)
    c.admit(228)
    denied(lambda:c.admit(None),426)
    denied(lambda:c.admit(225),426)
    world=c.configured()
    c.validate_init_date(world.starts_at)
    denied(lambda:c.validate_init_date(world.starts_at-1),401)

def test_namespace_covers_legacy_and_fixed_world(monkeypatch):
    blank(monkeypatch)
    assert c.namespace("lock:hut")== "lock:hut"
    world=configure(monkeypatch)
    assert c.namespace("lock:hut")==f"shron:{world.id}:2:lock:hut"
    monkeypatch.setattr(settings,"campaign228_epoch",3)
    assert c.namespace("lock:hut")!=f"shron:{world.id}:2:lock:hut"

@pytest.mark.parametrize("field,value",[("campaign228_id","bad"),("campaign228_epoch",0),
                                       ("campaign228_started_at",9999999999),("secret_key","weak")])
def test_bad_world_setting(monkeypatch,field,value):
    configure(monkeypatch)
    monkeypatch.setattr(settings,field,value)
    denied(c.configured,503)

def test_production_mandatory_flags_and_world_bind(monkeypatch):
    blank(monkeypatch)
    monkeypatch.setattr(settings,"app_env","production")
    denied(lambda:c.release_requirements(require_bound=True),503)
    configure(monkeypatch)
    for name in c.REQUIRED_RELEASE_FLAGS:
        monkeypatch.setattr(settings,name,True)
    monkeypatch.setattr(settings,"mire063_mode","on")
    monkeypatch.setattr(settings,"ridge067_mode","on")
    monkeypatch.setattr(settings,"bot_token","12345:synthetic_not_a_real_bot")
    monkeypatch.setattr(settings,"fate201_secret","synthetic_fate_secret_111111111111111111")
    for flag in ("enable_owner_reset211a","enable_owner_reset211b","enable_fate210_last_ferry","enable_fate213_relic"):
        monkeypatch.setattr(settings,flag,False)
    monkeypatch.setenv("WEB_CONCURRENCY","1")
    c.release_requirements(require_bound=True)
    for count in ("2","0","not-a-number"):
        monkeypatch.setenv("WEB_CONCURRENCY",count)
        denied(lambda:c.release_requirements(require_bound=True),503)
    monkeypatch.setenv("WEB_CONCURRENCY","1")
    monkeypatch.setattr(settings,"database_pool_size",13)
    denied(lambda:c.release_requirements(require_bound=True),503)
    monkeypatch.setattr(settings,"database_pool_size",None)
    for name in c.REQUIRED_RELEASE_FLAGS:
        monkeypatch.setattr(settings,name,False)
        denied(lambda:c.release_requirements(require_bound=True),503)
        monkeypatch.setattr(settings,name,True)
    for flag in ("enable_owner_reset211a","enable_owner_reset211b","enable_fate210_last_ferry","enable_fate213_relic"):
        monkeypatch.setattr(settings,flag,True)
        denied(lambda:c.release_requirements(require_bound=True),503)
        monkeypatch.setattr(settings,flag,False)

def test_bound_production_path_enables_new_cohort_only_when_complete(monkeypatch):
    from app.domains.world import progression222
    blank(monkeypatch)
    monkeypatch.setattr(settings,"app_env","production")
    monkeypatch.setattr(settings,"database_url","postgresql+asyncpg://fake@db.invalid/shron_private")
    for flag in c.REQUIRED_RELEASE_FLAGS:
        monkeypatch.setattr(settings,flag,True)
    monkeypatch.setattr(settings,"mire063_mode","on")
    monkeypatch.setattr(settings,"ridge067_mode","on")
    monkeypatch.setattr(settings,"bot_token","12345:synthetic_not_a_real_bot")
    assert not progression222.configured()
    configure(monkeypatch)
    assert progression222.configured()
    assert progression222.new_narrative()[progression222.KEY]["v"]==1
    monkeypatch.setattr(settings,"enable_floor174",False)
    assert not progression222.configured()
