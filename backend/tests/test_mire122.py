from copy import deepcopy
from types import SimpleNamespace

import pytest

from app.api import mire_063
from app.domains.world import mire063 as story, mire060
from app.models.game import CharacterGender, CharacterStatus, Item, ItemCategory
from .test_mire063 import isolated, get, player, post, run
from .test_package5_integration import test_client


def state(episode="backwater", **kw):
    return {**story.initial(), "status": "investigation", "episode": episode, "atHut": False, **kw}


def test_prepared_leech_bypass_never_grants_boss_progress_or_loot():
    s = state()
    assert "skirt_leech" not in story.allowed(s)
    assert "skirt_leech" in story.allowed(s, torch=True)
    assert "skirt_leech" not in story.allowed(s, torch=True, draining=True)
    assert "skirt_leech" in story.allowed(state(optional=["silt_path"]))
    story.change(s, "skirt_leech")
    assert s["optional"] == ["silt_path"]
    assert s["defeated"] == [] and s.get("loot", {}) == {}
    assert s["clues"] == [mire060.CLUE_ID] and not story.may_discover(s)
    assert set(story.allowed(s, torch=True)).isdisjoint({"probe_silt", "skirt_leech"})
    assert {"approach_bolotnik", "home"} <= set(story.allowed(s))
    assert "skirt_leech" not in story.allowed(state(defeated=[story.LEECH]), torch=True)


def test_partial_saved_order_and_unknown_sluice_can_resume_without_skipping():
    saved = state("sluice", atHut=True, discovered=False)
    s = deepcopy(saved)
    story.change(s, "resume")
    assert s["episode"] == "tracks" and "read_tracks" in story.allowed(s)
    assert saved["atHut"] and saved["episode"] == "sluice"
    incomplete = state("order", clues=[mire060.CLUE_ID, "patrol_track"])
    assert "discover" not in story.allowed(incomplete)
    assert "retrace_order" in story.allowed(incomplete)
    story.change(incomplete, "retrace_order")
    assert incomplete["episode"] == "backwater" and "approach_bolotnik" in story.allowed(incomplete)
    ready = state("order", clues=list(story.REQUIRED), defeated=["bog_wraith"])
    assert "discover" in story.allowed(ready)
    story.change(ready, "discover")
    assert ready["episode"] == "sluice" and ready["discovered"]


def test_keeper_discovery_reveals_only_observed_evidence_and_does_not_change_choices():
    char = SimpleNamespace(id="fixture", narrative={}, gender=CharacterGender.FEMALE, hp=80,
                           max_hp=100, stamina=70, max_stamina=100)
    s = state("sluice", discovered=True, optional=["hidden_order"])
    v = mire_063.display(char, s, [], draining=False)
    assert "discovery" not in v
    assert story.KEEPER_GUARD not in {e["id"] for e in v["evidence"]}
    assert "trace_keeper" in story.allowed(s) and "prepare_boss" in story.allowed(s)
    story.change(s, "trace_keeper")
    v = mire_063.display(char, s, [], draining=False)
    assert "быстрый укол" in v["discovery"]
    assert story.KEEPER_GUARD in {e["id"] for e in v["evidence"]}
    assert "trace_keeper" not in story.allowed(s) and "prepare_boss" in story.allowed(s)
    s.update(status="decision")
    assert story.allowed(s) == story.DECISIONS
    other = state("sluice", discovered=True, optional=["ferryman_name"])
    assert "hail_keeper" in story.allowed(other)
    story.change(other, "hail_keeper")
    other["choicesLog"] = []
    assert "hail_keeper" not in story.allowed(other)
    assert "три удара" in story.keeper_discovery122(other)


@pytest.mark.asyncio
async def test_torch_bypass_debits_exactly_once_and_cannot_reopen_encounter(isolated):
    c, ss = isolated
    hero, auth = await player(c, ss)
    async with ss() as db:
        from app.models.game import Character
        ch = await db.get(Character, hero)
        ch.status = CharacterStatus.EXPEDITION
        ch.narrative = {**ch.narrative, story.KEY: state()}
        torch = Item(owner_char_id=hero, hut_id=ch.hut_id, category=ItemCategory.TOOL,
                     template_code="hearth_torch", quantity=1, durability=2, max_durability=2)
        db.add(torch)
        await db.commit()
        torch_id = torch.id
    before = await get(c, auth)
    assert next(ch["label"] for ch in before["choices"] if ch["id"] == "skirt_leech") == "Обойти Пиявочника по корням"
    after = await run(c, auth, before, "skirt_leech")
    assert "silt_path" in after["optional"] and "pilot_leech" not in after["defeated"]
    duplicate = await post(c, auth, before, "skirt_leech")
    assert duplicate.status_code == 200 and duplicate.json()["revision"] == after["revision"]
    assert (await post(c, auth, after, "probe_silt")).status_code == 409
    async with ss() as db:
        assert (await db.get(Item, torch_id)).durability == 1
