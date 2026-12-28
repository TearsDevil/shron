"""Directed native Seven Nights coverage: 24 authored actions, four end rewards.

Only synthetic signed characters; controlled server cycle to prove seven
distinct night admissions and stale/replayed requests (no real time waits).
"""
import asyncio
from copy import deepcopy
from datetime import datetime, timezone
from types import SimpleNamespace
import uuid

import pytest
from sqlalchemy import select, text

from app.core.config import settings
from app.core.game_data import game_data_manager
from app.domains.hut.service import _add_item_stack, compute_msk_cycle
from app.domains.world import buffy245, buffy_nights246 as nights, buffy246_rewards, fate201
from app.models.game import Character, Hut, HutPhase, Item, ItemCategory
from tests.test_package5_integration import test_client, fresh_hut_per_test, _build_signed_init_data

ROUTES={
    "home":   (0,2,2,0,0,2,0),
    "duet":   (1,1,0,1,1,0,1),
    "mitten": (2,0,1,2,2,1,3),
    "hearth": (0,1,3,1,1,3,2),
}


@pytest.fixture
def admitted(monkeypatch):
    for name in ("enable_buffy245","enable_buffy_nights246","enable_road_content232",
                 "enable_adventure164","five_sparks153_enabled","enable_fate201","enable_decision_memory196"):
        monkeypatch.setattr(settings,name,True)
    monkeypatch.setattr(settings,"app_env","production")
    monkeypatch.setattr(settings,"bot_token","123456:TEST_BOT_TOKEN")
    monkeypatch.setattr(settings,"fate201_secret","test-private-secret-for-isolated-nights246-only")
    monkeypatch.setattr(nights,"initial_roll",lambda *args:True)


async def account(client,sessions, *, fish=2, trust=0, met=True):
    signed=_build_signed_init_data(uuid.uuid4().int % 2**51, "Испытатель",settings.bot_token)
    reply=await client.post("/auth/telegram",json={"init_data":signed})
    assert reply.status_code==200,reply.text
    data=reply.json(); actor=uuid.UUID(data["snapshot"]["me"]["id"])
    async with sessions() as db:
        c=await db.get(Character,actor)
        c.onboarding_step=5
        c.narrative={"resident":True,"room":"izba","revision":0,"rest":int(datetime.now().timestamp()),
                     "roadStories164":{buffy245.MEET:{"endings":["E4"],"lastEnding":"E4"} } if met else {}}
        if trust:
            c.narrative=buffy245.adjust(c.narrative,trust,"prior acquaintance")
        c.hp=80;c.stamina=70
        await _add_item_stack(db,c,game_data_manager.current,"fresh_fish",ItemCategory.RESOURCE,fish)
        await _add_item_stack(db,c,game_data_manager.current,"starosta_key",ItemCategory.QUEST,1)
        await db.commit()
    return actor,{"Authorization":"Bearer "+data["access_token"]}


async def snapshot(client,auth):
    r=await client.get("/hut/snapshot",headers=auth)
    assert r.status_code==200,r.text
    return r.json()


def panel(s):
    return (s["hut"].get("buffy245") or {}).get("night246")


async def call(client,auth,action,**payload):
    return await client.post("/hut/buffy/night246/"+action,headers=auth,json=payload)


@pytest.mark.asyncio
async def test_all_authored_actions_endings_and_private_replay(test_client,fresh_hut_per_test,admitted,monkeypatch):
    client,sessions=test_client
    base=compute_msk_cycle()[1]+10
    current=[HutPhase.DAY,base]
    monkeypatch.setattr(nights,"clock",lambda:tuple(current))
    actors = {ending:await account(client,sessions) for ending in ROUTES}
    novice,not_met=await account(client,sessions,met=False)
    assert panel(await snapshot(client,not_met)) is None
    assert (await call(client,not_met,"open",revision=0)).status_code==409
    # Nothing opens in the day, nor from a GET. Other actors can't see receipts.
    first, auth=actors["home"]
    assert panel(await snapshot(client,auth)) is None
    assert (await call(client,auth,"open",revision=0)).status_code==409
    async with sessions() as db:
        c=await db.get(Character,first)
        assert nights.KEY not in c.narrative
    all_actions=set()
    expected_xp={"home":18,"duet":16,"mitten":17,"hearth":12}
    for ending, ordinals in ROUTES.items():
        actor, auth=actors[ending]
        for n,ordinal in enumerate(ordinals):
            current[:]=[HutPhase.NIGHT,base+n*2]
            s=await snapshot(client,auth)
            p=panel(s)
            assert p["offer"] and not p["opened"] and not p.get("title") and not p["choices"]
            # Admission is a saved real night (no public future art/hidden states).
            rev=p["revision"]
            opened,retry=await asyncio.gather(call(client,auth,"open",revision=rev),call(client,auth,"open",revision=rev))
            assert opened.status_code==retry.status_code==200,(opened.text,retry.text)
            assert opened.json()["result"]==retry.json()["result"]
            p=panel(opened.json()["snapshot"]);assert p["opened"] and p["night"]==n
            assert p.get("art")==f"/assets/buffy246/night-{nights.source()['nights'][n][0]}.webp"
            assert p.get("title")==nights.source()["nights"][n][1]
            assert all(set(c)=={"id","label"} for c in p["choices"])
            cid=f"N{n}_{ordinal}"
            assert cid in {c["id"] for c in p["choices"]},(ending,n,p)
            all_actions.add(cid)
            # Missed actual nights don't multiply the next decision budget.
            if ending=="home" and n==2:
                current[:]=[HutPhase.DAY,base+n*2+1]
                persisted=panel(await snapshot(client,auth))
                assert persisted["opened"] and persisted["night"]==n
            elif ending=="home" and n==3:
                current[:]=[HutPhase.NIGHT,base+n*2+1]
            # Continue same pending stage on exact original revision.
            accepted,duplicate=await asyncio.gather(
                call(client,auth,"choice",revision=p["revision"],night=n,choice=cid),
                call(client,auth,"choice",revision=p["revision"],night=n,choice=cid))
            assert accepted.status_code==duplicate.status_code==200,(accepted.text,duplicate.text)
            r=accepted.json()["result"]
            assert r==duplicate.json()["result"] and r["text"]==nights.source()["nights"][n][3+ordinal][1]
            assert r["choiceId"]==cid
            p2=panel(accepted.json()["snapshot"]);assert p2["night"]==n+1 and not p2["opened"] and not p2["offer"]
            assert (await call(client,auth,"open",revision=p2["revision"])).status_code==409
            conflict=f"N{n}_{(ordinal+1)%len(nights.source()['nights'][n][3:])}"
            assert (await call(client,auth,"choice",revision=p["revision"],night=n,choice=conflict)).status_code==409
            assert panel(await snapshot(client,auth))["receipt"]==r
            if n==0 and ending=="home":
                _,other_auth=actors["duet"]
                other=panel(await snapshot(client,other_auth))
                assert other["night"]==0 and other["receipt"] is None and not other["opened"]
                # Same hut, private ledgers. No shared raw memory serialized.
                other_snapshot=await snapshot(client,other_auth)
                assert nights.KEY not in other_snapshot["hut"]["world_flags"]
        assert r["ending"]["id"]==ending and p2["ended"]
        xp_delta=next(d for d in r["changes"] if d["kind"]=="xp" and d["name"]=="Опыт героя")
        assert xp_delta["delta"]==expected_xp[ending]
        async with sessions() as db:
            c=await db.get(Character,actor)
            state=nights.read(c.narrative)
            assert len(state["receipts"])==7 and state["ending"]==ending
            assert len({row["day"] for row in state["shownHistory"]})==7
            assert all(r["choiceId"] in row["atChoice"] for r,row in zip(state["receipts"],state["shownHistory"]))
            assert not c.narrative.get("edge")
            assert state["lastNight"]==current[1]
            # Stable real character trust was used, not a second personal wallet.
            assert "hero" not in state["guestMemory"]
            assert fate201.profile(c)["xp"]==expected_xp[ending]
            rows=(await db.scalars(select(Item).where(Item.owner_char_id==actor))).all()
            counts={code:sum(i.quantity for i in rows if i.template_code==code)
                    for code in ("fresh_fish","starosta_key","story_buffy_whistle")}
            assert counts["starosta_key"]==1
            assert counts["fresh_fish"]==(3 if ending=="home" else 1 if ending=="hearth" else 2)
            assert counts["story_buffy_whistle"]==int(ending=="duet")
            assert await db.scalar(text("select count(*) from public.shron_memory196 where user_id=:u and scope='buffyNights246'"),{"u":c.user_id})==7
    assert len(all_actions)==24
    # Saturday guest: first visit only +3 actual capped stamina; same weekly
    # date and repeat request do not repeat it, next allowed Saturday no gain.
    actor,auth=actors["hearth"]
    saturday=[datetime(2027,1,2,12,tzinfo=timezone.utc)]
    monkeypatch.setattr(buffy246_rewards,"local_day",lambda now=None:saturday[0].date())
    async with sessions() as db:
        c=await db.get(Character,actor);c.stamina=40
        await db.commit()
    p=panel(await snapshot(client,auth))
    assert p["shadowOffer"]
    one,two=await asyncio.gather(call(client,auth,"visit",revision=p["revision"]),call(client,auth,"visit",revision=p["revision"]))
    assert one.status_code==two.status_code==200 and one.json()["result"]==two.json()["result"]
    result=one.json()["result"]
    assert next(d["delta"] for d in result["changes"] if d["kind"]=="stamina")==3
    assert (await call(client,auth,"visit",revision=p["revision"]+1)).status_code==409
    saturday[0]=datetime(2027,1,9,12,tzinfo=timezone.utc)
    next_visit=await call(client,auth,"visit",revision=p["revision"]+1)
    assert next_visit.status_code==200 and next_visit.json()["result"]["changes"]==[]


@pytest.mark.asyncio
async def test_no_fish_hidden_no_foreign_spend_and_admitted_drain(test_client,fresh_hut_per_test,admitted,monkeypatch):
    client,sessions=test_client
    current=[HutPhase.NIGHT,compute_msk_cycle()[1]+10]
    monkeypatch.setattr(nights,"clock",lambda:tuple(current))
    actor,auth=await account(client,sessions,fish=0)
    other,other_auth=await account(client,sessions,fish=2)
    opened=await call(client,auth,"open",revision=0)
    assert opened.status_code==200,opened.text
    q=panel(opened.json()["snapshot"])
    assert "N0_0" not in {a["id"] for a in q["choices"]}
    monkeypatch.setattr(settings,"enable_siege226",True)
    hut=opened.json()["snapshot"]["hut"]
    duty=await client.post("/night/duty",headers=auth,json={"duty":"WATCH_GUARD","day":hut["day_number"],"revision":hut["world_flags"].get("community_rev",0)})
    assert duty.status_code==200,duty.text
    hut=duty.json()["snapshot"]["hut"]
    assert panel(duty.json()["snapshot"])["opened"]
    duty=await client.post("/night/duty",headers=auth,json={"duty":"SLEEP","day":hut["day_number"],"revision":hut["world_flags"].get("community_rev",0)})
    assert duty.status_code==200,duty.text
    assert panel(duty.json()["snapshot"])["opened"]
    assert (await call(client,auth,"choice",revision=q["revision"],night=0,choice="N0_0")).status_code==409
    # Acquiring fish outside the already opened encounter does not authorize
    # an originally unseen action (or allow forging it from another tab).
    async with sessions() as db:
        c=await db.get(Character,actor)
        await _add_item_stack(db,c,game_data_manager.current,"fresh_fish",ItemCategory.RESOURCE,1)
        await db.commit()
    assert "N0_0" not in {a["id"] for a in panel(await snapshot(client,auth))["choices"]}
    assert (await call(client,auth,"choice",revision=q["revision"],night=0,choice="N0_0")).status_code==409
    # Block both new admissions, continue a previously opened seven-night
    # run through a night-only projection with ordinary interactions off.
    monkeypatch.setattr(settings,"enable_buffy_nights246",False)
    monkeypatch.setattr(settings,"enable_buffy245",False)
    assert panel(await snapshot(client,other_auth)) is None
    snapshot_while_closed=await snapshot(client,auth)
    assert panel(snapshot_while_closed)["opened"]
    assert snapshot_while_closed["hut"]["buffy245"]["actions"]==[]
    assert (await client.post("/hut/buffy/action",headers=auth,json={"action":"observe","revision":0})).status_code==409
    async with sessions() as db:
        c=await db.get(Character,actor)
        c.narrative={**c.narrative,"edge":{"buffyHut245":True}}
        await db.commit()
    assert panel(await snapshot(client,auth)) is None
    assert (await call(client,auth,"choice",revision=q["revision"],night=0,choice="N0_1")).status_code==409
    async with sessions() as db:
        c=await db.get(Character,actor)
        raw=deepcopy(c.narrative);raw.pop("edge");c.narrative=raw
        await db.commit()
    accepted=await call(client,auth,"choice",revision=q["revision"],night=0,choice="N0_1")
    assert accepted.status_code==200
    current[1]+=3
    resumed=panel(await snapshot(client,auth))
    assert resumed["offer"] and resumed["night"]==1
    assert (await call(client,auth,"open",revision=resumed["revision"])).status_code==200
    async with sessions() as db:
        fish=(await db.scalars(select(Item).where(Item.owner_char_id==other,Item.template_code=="fresh_fish"))).one()
        assert fish.quantity==2
