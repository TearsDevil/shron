"""One authoritative receipt per accepted action, no replay of gameplay."""
import pytest
from app.core.config import settings
from app.domains.world import decision_receipt163 as receipts
from .test_mire060 import make_hero, game_view, ok, command, items_by_code
from .test_package5_integration import test_client

@pytest.mark.asyncio
@pytest.mark.parametrize("arm,hp",[(True,85),(False,85),(False,1)])
async def test_mire_receipt_observed_and_idempotent(test_client,monkeypatch,arm,hp):
    client,sessions=test_client
    monkeypatch.setattr(settings,"app_env","development")
    hero,headers=await make_hero(client,sessions,arm=arm,hp=hp)
    state=await game_view(client,headers)
    state=await ok(client,headers,state,"mire:brief:daring" if arm else "mire:brief:cautious")
    state=await ok(client,headers,state,"depart:mire")
    state=await ok(client,headers,state,"mire:approach")
    before=state["edge"]
    state=await ok(client,headers,state,"mire:force")
    scope=state["edge"] or state["returnSummary"]
    result=scope[receipts.KEY]
    assert result["id"]=="road:"+str(state["revision"])
    assert result["title"]==before["event"]["title"]
    assert result["choice"] and result["text"]
    assert "Рана −" not in result["text"]
    if not arm:
        hp_row=next(row for row in result["changes"] if row["kind"]=="hp")
        assert hp_row["before"]==before["hp"]
        assert hp_row["after"]==(state["edge"]["hp"] if state["edge"] else 0)
    else:
        assert any(row["kind"]=="bag" and row["delta"]>0 for row in result["changes"])
    stock=await items_by_code(sessions,hero)
    replay=await command(client,headers,state["revision"]-1,"mire:force")
    assert replay.status_code==200,replay.text
    result2=(replay.json()["edge"] or replay.json()["returnSummary"])[receipts.KEY]
    assert result2==result
    loaded=await game_view(client,headers)
    assert (loaded["edge"] or loaded["returnSummary"])[receipts.KEY]==result
    assert (await items_by_code(sessions,hero))==stock
    if state["edge"]:
        returned=await ok(client,headers,state,"mire:return")
        assert not returned["edge"] and receipts.KEY not in returned["returnSummary"]

def test_text_preserves_prose_and_removes_only_legacy_numbers():
    before={"hp":85,"stamina":100,"inventory":{},"bag":{"bast":("Лыко",3)},"gear":{},"xp":{},"hazards":dict(sick=False,bleed=False,curse=False,fever=False),"wounds":0}
    after={**before,"hp":74,"stamina":97,"bag":{"bast":("Лыко",2)}}
    context=dict(title="Сцена",choice="Выбрать")
    long="Тихая заводь.\n\n"+("Склонилась ветка. "*60)
    data=receipts.create(1,context,before,after,long)
    assert data["text"]==long.strip()
    data=receipts.create(1,context,before,after,"Отступление · Потеряно сырья · 1 · Рана −11 · Силы −3")
    assert data["text"].startswith("Ты оставил опасное место позади.") and "добычи потеряна" in data["text"] and "−11" not in data["text"]
    legacy=receipts.create(1,context,before,after,"Отступление · потеряно сырья 1")
    assert legacy["text"].startswith("Ты оставил опасное место позади.") and "сырья 1" not in legacy["text"]
    assert legacy["changes"]==data["changes"]
    assert {(d["kind"],d["delta"]) for d in data["changes"]}=={("hp",-11),("stamina",-3),("bag",-1)}
@pytest.mark.asyncio
async def test_side_event_receipt_survives_reload_then_clears(test_client,monkeypatch):
    from app.models.game import Character
    from app.domains.world import survival
    from copy import deepcopy
    client,sessions=test_client
    monkeypatch.setattr(settings,"app_env","development")
    hero,headers=await make_hero(client,sessions)
    state=await game_view(client,headers)
    state=await ok(client,headers,state,"depart:overgrown_edge")
    # Seed only the server-selected encounter, then execute real accepted commands.
    event=next(e for e in survival.catalog.values() if e["id"]=="PROP_042_EVT_OE_01")
    async with sessions() as db:
        char=await db.get(Character,hero)
        raw=deepcopy(char.narrative)
        raw["edge"].update(event=event["id"],visited=[event["id"]])
        char.narrative=raw
        await db.commit()
    state=await game_view(client,headers)
    before=state["edge"]
    state=await ok(client,headers,state,"c3")
    result=state["edge"][receipts.KEY]
    assert result["title"]==event["title"]
    assert any(d["kind"]=="bag" and d["code"]=="dry_branch" and d["delta"]==1 for d in result["changes"])
    assert {d["code"]:d["delta"] for d in result["changes"] if d["kind"]=="bag"}== {
        code:row["qty"]-before["bag"].get(code,{}).get("qty",0)
        for code,row in state["edge"]["bag"].items() if row["qty"]!=before["bag"].get(code,{}).get("qty",0)}
    assert next(d for d in result["changes"] if d["kind"]=="stamina")["before"]==before["energy"]
    assert (await game_view(client,headers))["edge"][receipts.KEY]==result
    returned=await ok(client,headers,state,"home")
    assert receipts.KEY not in returned["returnSummary"]
