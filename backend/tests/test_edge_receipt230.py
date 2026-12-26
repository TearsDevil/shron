"""QA061: accepted prologue choices, exact measured deltas and replay safety."""
from copy import deepcopy
from types import SimpleNamespace
from uuid import UUID
import asyncio
import pytest
from sqlalchemy import text
from app.core.config import settings
from app.domains.world import edge, edge_result230, decision_receipt163 as receipts
from app.models.game import Character
from .test_edge218 import to_edge, fresh_hut_per_test
from .test_prologue217 import auth, execute, getstate, test_client
from .test_mire060 import items_by_code

pytestmark = pytest.mark.usefixtures("fresh_hut_per_test")


def compare_observed(before, after, result):
    assert result["text"] and result["text"] != result["choice"]
    for row in result["changes"]:
        assert row["delta"] == row["after"] - row["before"] and row["delta"]
        field = {"hp": "hp", "stamina": "energy"}.get(row["kind"])
        if field:
            assert (row["before"], row["after"]) == (before[field], after[field])
    def bag_view(s):
        return {**{k:v["qty"] for k,v in s["bag"].items()}, "starosta_key": int(s["key"])}
    old,new=bag_view(before),bag_view(after)
    assert {d["code"]:d["delta"] for d in result["changes"] if d["kind"]=="bag"} == {
        k:new.get(k,0)-old.get(k,0) for k in old.keys()|new.keys() if old.get(k,0)!=new.get(k,0)
    }


@pytest.mark.parametrize("memory_on",[False,True])
async def test_full_opening_five_places_native_receipts(test_client,monkeypatch,memory_on):
    client,sessions=test_client
    monkeypatch.setattr(settings,"enable_decision_memory196",memory_on)
    uid,h,me,state=await to_edge(client,monkeypatch)
    hid=UUID(me["id"])
    before_bag=await items_by_code(sessions,hid)
    state=await execute(client,h,state,"depart")
    routes=[("starosta_cart","distract_shishiga_and_search"), ("fallen_birch","reach_deep_hollow"),
        ("abandoned_well","lower_line_into_well"), ("boundary_stone","clear_moss_around_base"),
        ("return_trail","walk_edge_of_trail")]
    monkeypatch.setattr(edge.random,"choices",lambda rows,weights:[rows[0]])
    for place,action in routes:
        before=state["edge"]
        state=await execute(client,h,state,place)
        assert state["edge"]["energy"]==before["energy"]-3
        assert receipts.KEY not in state["edge"]
        before=state["edge"]
        current_choice=next(c for c in before["event"]["choices"] if c["id"]==action)
        assert set(current_choice)=={"id","label","stamina_cost"}
        revision=state["revision"]
        # Two simultaneous copies of one command: both return the same
        # committed receipt and the drop is generated only once.
        a,b=await asyncio.gather(*[client.post("/v030/command",headers=h,json={"revision":revision,"action":action}) for _ in range(2)])
        assert a.status_code==b.status_code==200,(a.text,b.text)
        state=a.json(); result=state["edge"][receipts.KEY]
        assert b.json()["edge"][receipts.KEY]==result and state["revision"]==revision+1
        assert result["id"]==f"prologue_edge:{revision+1}"
        assert result["choice"]==current_choice["label"]
        assert result["text"]==state["edge"]["notice"]
        compare_observed(before,state["edge"],result)
        assert state["edge"]["energy"]==before["energy"]-current_choice["stamina_cost"]
        assert next(d for d in result["changes"] if d["kind"]=="stamina")["delta"]==-current_choice["stamina_cost"]
        # A reconnect may read it, but cannot re-roll or regrant it.
        h,_=await auth(client,uid,"Испытатель")
        assert (await getstate(client,h))["edge"][receipts.KEY]==result
    assert state["edge"]["exhausted"] and state["campaign171"]["goal"]["target"]=="home"
    assert state["edge"]["key"] and state["edge"]["visited"]==edge.places
    if memory_on:
        async with sessions() as db:
            char=await db.get(Character,hid)
            n=await db.scalar(text("SELECT count(*) FROM public.shron_memory196 WHERE user_id=:u AND scope='prologue_edge'"),{"u":char.user_id})
            assert n==5
            n=await db.scalar(text("SELECT sum(repeat_count) FROM public.shron_memory196 WHERE user_id=:u AND scope='prologue_edge'"),{"u":char.user_id})
            assert n==5
    # Inventory is truly granted on return, not by the display of a bag row.
    assert await items_by_code(sessions,hid)==before_bag
    pending=state["edge"]["bag"]
    returned=await execute(client,h,state,"home")
    replay=await execute(client,h,state,"home")
    assert returned["revision"]==replay["revision"] and returned["receipt"]==replay["receipt"]
    counts=await items_by_code(sessions,hid)
    for code,item in pending.items():assert counts[code]==before_bag[code]+item["qty"]
    assert counts["starosta_key"]==0


async def test_failed_search_empty_and_hp_floor(test_client,monkeypatch):
    client,sessions=test_client
    uid,h,me,state=await to_edge(client,monkeypatch)
    state=await execute(client,h,state,"depart")
    monkeypatch.setattr(edge.random,"choices",lambda rows,weights:[rows[0]])
    state=await execute(client,h,state,"fallen_birch")
    # Directed low-HP fixture and deliberately missed drop roll. Never grant
    # anything fake; the actual existing resolver computes the loss/loot.
    async with sessions() as db:
        hero=await db.get(Character,UUID(me["id"]));hero.hp=2;await db.commit()
    state=await getstate(client,h)
    monkeypatch.setattr(edge.random,"random",lambda: .999999)  # valid RNG miss for non-guaranteed deep-hollow table
    before=state["edge"]
    state=await execute(client,h,state,"reach_deep_hollow")
    result=state["edge"][receipts.KEY]
    assert state["edge"]["hp"]==1 and state["edge"]["bag"]=={}
    assert "ничего не удалось" in result["text"] and "ранения" in result["text"]
    assert next(d for d in result["changes"] if d["kind"]=="hp")["delta"]==-1
    compare_observed(before,state["edge"],result)
    state=await execute(client,h,state,"boundary_stone")
    before=state["edge"]
    state=await execute(client,h,state,"clear_moss_around_base")
    assert any(r["code"]=="starosta_key" and r["delta"]==1 for r in state["edge"][receipts.KEY]["changes"] if r["kind"]=="bag")
    compare_observed(before,state["edge"],state["edge"][receipts.KEY])


def test_catalog_complete_and_legacy_label_not_represented_as_result():
    ids={c["id"] for e in edge.events for c in e["choices"]}
    assert set(edge_result230.TEXT)==ids
    for e in edge.events:
        for c in e["choices"]:
            assert edge_result230.prose(c["id"],e["poi"],[])!=c["label"]
    old={"edge":{"visited":["fallen_birch"],"bag":{},"key":False,"notice":edge.events[1]["choices"][0]["label"]}}
    char=SimpleNamespace(narrative=old,hp=10,stamina=20)
    frozen=deepcopy(old)
    projected=edge.present(char)
    assert projected["notice"]!=old["edge"]["notice"] and receipts.KEY not in projected
    assert old==frozen


def test_general_receipt_refuses_choice_echo():
    before={"hp":8,"stamina":10,"gear":{},"inventory":{},"bag":{},"xp":{},"heat":None,"hazards":dict(sick=False,bleed=False,curse=False,fever=False),"wounds":0}
    data=receipts.create(1,{"title":"Колодец","choice":"Проверить дно"},before,{**before,"stamina":7},"Проверить дно")
    assert data["text"]=="На это ушли силы." and data["changes"][0]["delta"]==-3
