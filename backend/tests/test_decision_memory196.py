"""Private, signed action memory; all consequences arise from the native 164/195 resolver."""
import asyncio
from copy import deepcopy

import pytest
from sqlalchemy import select, text

from app.core.config import settings
from app.domains.world import decision_memory196 as memory, adventure164 as adv, sparks153
from app.models.game import Character
from .test_adventure164 import _enabled, make, follow, possible_paths, seed_trip, saved, stories
from .test_mire060 import game_view, ok
from .test_package5_integration import test_client


@pytest.fixture(autouse=True)
def memory_enabled(monkeypatch):
    # The standalone candidate workflow provisions the additive private SQL.
    # Ordinary Shelter checks still run with the new feature off.
    if not settings.enable_decision_memory196:
        pytest.skip("isolated 196 SQL and ENABLE_DECISION_MEMORY196=true required")


async def book(client,headers,**params):
    r=await client.get("/chronicle158/memory",headers=headers,params=params)
    assert r.status_code==200,r.text
    assert r.headers["cache-control"]=="private, no-store"
    return r.json()


@pytest.mark.asyncio
async def test_real_fatal_and_spark_jackpot_choices(test_client,monkeypatch):
    client,sessions=test_client
    flour=next(s for s in stories() if s["id"].endswith("_09_FLOUR"))
    thaw=next(s for s in stories() if s["id"].endswith("_13_THAW"))
    hero,headers,state=await make(client,sessions,flour,sparks=1)
    other,other_headers,_=await make(client,sessions,thaw,sparks=2)
    assert (await client.get("/chronicle158/memory")).status_code==401
    assert await book(client,headers)=={"items":[],"next_cursor":None}
    path=next(possible_paths(flour,lambda _,c:c["ending_id"]=="END_164_09_D"))
    state=await follow(client,headers,state,flour,path,concur_last=True)
    assert state["returnSummary"]["lifeOutcome153"]["severity"]=="death"
    page=await book(client,headers,story=flour["id"])
    assert len(page["items"])==len(path),page
    assert all(v["repeat_count"]==1 for row in page["items"] for v in row["observed"])
    terminal=next(row for row in page["items"] if row["stage_id"]==path[-1][0])
    observed=terminal["observed"][0]
    assert {"label":"Искры жизни","text":"-1"} in observed["effects"],observed
    assert {"label":"Последствие","text":"Смерть"} in observed["effects"],observed
    assert await book(client,other_headers,story=flour["id"])=={"items":[],"next_cursor":None}
    assert await book(client,headers,story=thaw["id"])=={"items":[],"next_cursor":None}
    # Consumption and memory are unchanged after another authenticated GET/reload.
    assert await book(client,headers,story=flour["id"])==page
    # Real spirit resurrection through native endpoint after passing its
    # configured time, not an administrative change to save data.
    from app.domains.world import life153
    spirit=state["sparks153"]
    assert spirit["spirit"] and spirit["sparks"]==0
    with monkeypatch.context() as patch:
        patch.setattr(life153,"now",lambda:spirit["returnAt"]+1)
        res=await client.post("/sparks153/action",headers=headers,json={"revision":spirit["commandRev"],"action":"resurrect"})
        assert res.status_code==200 and res.json()["applied"],res.text
        assert await book(client,headers,story=flour["id"])==page
    # Another real action rewards a spark. No previous player sees that result.
    state=await game_view(client,other_headers)
    path=next(possible_paths(thaw,lambda _,c:c["ending_id"]=="END_164_13_J"))
    state=await follow(client,other_headers,state,thaw,path,concur_last=True)
    assert state["sparks153"]["sparks"]==3
    page=await book(client,other_headers,story=thaw["id"])
    terminal=next(row for row in page["items"] if row["stage_id"]==path[-1][0])
    assert {"label":"Искры жизни","text":"+1"} in terminal["observed"][0]["effects"]
    # Persistent unique reward: repeat known route, not a second spark.
    await ok(client,other_headers,state,"home")
    await seed_trip(sessions,other,thaw,preserve=True)
    state=await follow(client,other_headers,await game_view(client,other_headers),thaw,path,concur_last=True)
    assert state["sparks153"]["sparks"]==3
    page=await book(client,other_headers,story=thaw["id"])
    terminal=next(row for row in page["items"] if row["stage_id"]==path[-1][0])
    assert len(terminal["observed"])==2 and all(v["repeat_count"]==1 for v in terminal["observed"])


@pytest.mark.asyncio
async def test_atomic_rollback_variants_paging_and_existing_save(test_client):
    client,sessions=test_client
    story=stories()[0]
    hero,headers,_=await make(client,sessions,story)
    # Existing save already has an discovered stage, but we have not accepted
    # a new action. No fictional historical records are built from source.
    assert not (await book(client,headers))["items"]

    async def write(seq,result,delta,commit=True):
        async with sessions() as db:
            char=await db.get(Character,hero,with_for_update=True)
            await memory.record(db,char,scope="test",location_id="road",location_label="Тропа",
                story_id="known",story_label="Дорога",stage_id="s1",stage_label="След",
                decision_id="c1",decision_label="Осмотреть",result=result,
                changes=[{"kind":"hp","name":"Здоровье","before":100,"after":100+delta,"delta":delta}],
                source=seq)
            if commit: await db.commit()
            else: await db.rollback()
    await write("rollback","НЕ ДОЛЖНО БЫТЬ ВИДНО",0,False)
    await asyncio.gather(write("same","Упал", -5),write("same","Упал",-5))
    await write("new","Упал",-5)
    await write("other","Ушёл",0)
    first=await book(client,headers,story="known",limit=1)
    assert first["next_cursor"] is not None
    other=await book(client,headers,story="known",limit=1,before=first["next_cursor"])
    assert other["next_cursor"] is None
    observations=[*first["items"][0]["observed"], *other["items"][0]["observed"]]
    assert sorted(x["repeat_count"] for x in observations)==[1,2]
    assert {x["result"] for x in observations}=={"Упал","Ушёл"}
    # Feature off is a read/write no-op; schema can stay installed during rollback.
    # Contract never includes unknown count, character/account/operation IDs.
    assert set(first["items"][0])=={"location_id","location_label","story_id","story_label","stage_id","stage_label","decision_id","decision_label","observed"}
