"""179A authenticated native acceptance on disposable PostgreSQL only.

The preceding VII route is played through its real signed HTTP commands, and
all VIII choices, boss turns, awards and retreats use the real transport. The
prepared character's equipment/health is arranged before entering VIII, like
a returning survivor with actual catalogue recipes (never a synthetic winner).
"""
from __future__ import annotations

import asyncio
import json
import time

import pytest
from sqlalchemy import select, text

from app.core.config import settings
from app.core.game_data import game_data_manager
from app.domains.combat import leshy179 as rules
from app.domains.world import leshy179 as chapter, life153, shrine178, hunt087
from app.models.game import Character, Item, ItemCategory, ItemRarity
from app.ws.manager import ws_manager
from .test_floor172 import identity, read as shelter, command as world_command
from .test_shrine178 import fixture as shrine_fixture, arrive_hub, choose, step as shrine_step, house_facts
from .test_starosta177 import pg, state_and_items
from .test_package5_integration import test_client
from .test_coop156_integration import BackSocket

PATH = "/v179/leshy"


@pytest.fixture(autouse=True)
def candidate_defaults(monkeypatch):
    monkeypatch.setattr(settings, "bot_token", "123456:LOCAL_TEST_BOT")
    # Keep VIII dormant until the fixture finishes the old chapter.
    monkeypatch.setattr(settings, "enable_leshy179", False)
    monkeypatch.setattr(settings, "enable_leshy179_art_ready", False)


def enable(monkeypatch):
    monkeypatch.setattr(settings, "enable_leshy179", True)
    monkeypatch.setattr(settings, "enable_leshy179_art_ready", True)


async def get(c, h):
    r = await c.get(PATH, headers=h)
    assert r.status_code == 200, r.text
    return r.json()


async def act(c, h, s, action):
    return await c.post(PATH + "/command", headers=h,
                        json={"revision": s["revision"], "action": action})


async def step(c, h, s, action):
    r = await act(c, h, s, action)
    assert r.status_code == 200, (s["step"], action, r.text)
    return r.json()


async def complete_vii(c, ss, monkeypatch, *, ending="custodian",
                       ritual="sequence", prepared=True, low_hp=False):
    monkeypatch.setattr(settings, "enable_shrine178", True)
    hut, cid, h = await shrine_fixture(c, ss, ending={
        "custodian":"guard", "witness":"witness", "inquiry":"inquiry"
    }[ending], armed=False, with_keys=True)
    s = await arrive_hub(c, h)
    for _ in range(90):
        if s["complete"]:
            break
        a = ("ritual_" + ritual if s["step"] == "ritual"
             else choose(s, reverse=(ending=="witness"), desired=ending))
        s = await shrine_step(c, h, s, a)
    assert s["complete"], s
    raw, _ = await state_and_items(ss,cid)
    assert shrine178.complete(shrine178.saved(raw))
    assert shrine178.saved(raw)["ending"] == ending
    # Setup predates VIII. Existing workbench recipes, not fabricated stats.
    recipes=json.loads((settings.game_data_dir/"recipes_riddles.json").read_text())["recipes"]
    async with ss() as db:
        char=await db.get(Character,cid)
        char.hp=3 if low_hp else char.max_hp
        char.stamina=char.max_stamina
        char.has_chill=False
        char.narrative={**char.narrative,"rest":int(time.time()),"rest_s":0,"rest_h":0}
        if prepared:
            for code in ("iron_cleaver","hide_coat","bark_buckler","marsh_boots","field_wrap"):
                recipe=recipes[code]
                durability=recipe.get("base_durability",1)
                db.add(Item(hut_id=hut,owner_char_id=cid,template_code=code,
                            quantity=3 if code=="field_wrap" else 1,
                            category=ItemCategory(recipe["category"]),rarity=ItemRarity.COMMON,
                            quality_score=80,equipped_slot=recipe.get("equipped_slot"),
                            durability=durability,max_durability=durability,
                            genetics={"stats":recipe.get("base_stats",{})}))
        await db.commit()
    return hut,cid,h


async def challenge(c,h,*,opening="protect",track="track_trees"):
    s=await get(c,h)
    assert s["step"]=="intro" and not s["away"]
    for a in (opening,"depart_leshy",track,"show_record"):
        s=await step(c,h,s,a)
    assert s["step"]=="challenge" and s["away"]
    return s


async def material_qty(ss,cid,code):
    async with ss() as db:
        rows=(await db.scalars(select(Item).where(
            Item.owner_char_id==cid,Item.template_code==code))).all()
        return sum(i.quantity for i in rows)


def fight_action(b):
    actions={a["id"] for a in b["actions"] if a.get("enabled")}
    intent=b["enemy"]["intent"]["id"]
    counters=rules.INTENTS[intent][3]
    if b["player"].get("rooted"):
        desired=("flank","heavy","guard")
    elif intent=="rest" and b["player"]["hp"]<55 and "field_wrap" in actions:
        desired=("field_wrap","guard")
    elif intent=="rest" or (b.get("opening") and intent not in rules.HEAVY_TELLS
                             and intent!="leshy_root_grab"):
        desired=("heavy","attack","guard")
    else:
        desired=tuple(a for a in ("guard","cover","flank","dodge","lure") if a in counters)+("guard",)
    return next(a for a in desired if a in actions)


@pytest.mark.asyncio
@pytest.mark.parametrize("old_ending,ritual,flag",[
    ("custodian","sequence","CORRECT"),("witness","partial","PARTIAL"),
    ("inquiry","bypass","BYPASS"),("inquiry","break","BROKEN"),
])
async def test_personal_admission_and_inherited_observations(pg,monkeypatch,old_ending,ritual,flag):
    c,ss=pg
    hut,cid,h=await complete_vii(c,ss,monkeypatch,ending=old_ending,ritual=ritual)
    before=await house_facts(ss,hut,cid)
    raw,items=await state_and_items(ss,cid)
    assert chapter.KEY not in raw
    assert (await c.get(PATH)).status_code in (401,403)
    assert (await c.get(PATH,headers=h)).status_code==404
    assert "leshyStory" not in await shelter(c,h)
    monkeypatch.setattr(settings,"enable_leshy179",True)
    assert (await c.get(PATH,headers=h)).status_code==404
    # Owner-approved 0.8.29: both gates are still independently mandatory
    # in production. Exercise the real signed read against disposable DB.
    monkeypatch.setattr(settings,"app_env","production")
    assert not chapter.enabled() and (await c.get(PATH,headers=h)).status_code==404
    assert "leshyStory" not in await shelter(c,h)
    monkeypatch.setattr(settings,"enable_leshy179",False)
    monkeypatch.setattr(settings,"enable_leshy179_art_ready",True)
    assert not chapter.enabled() and (await c.get(PATH,headers=h)).status_code==404
    enable(monkeypatch)
    assert chapter.enabled()
    production=await get(c,h)
    assert production["step"]=="intro" and production["revision"]==0 and not production["away"]
    assert "leshyStory" in await shelter(c,h)
    assert await state_and_items(ss,cid)==(raw,items)
    monkeypatch.setattr(settings,"app_env","development")
    s=await get(c,h)
    assert s["step"]=="intro" and s["revision"]==0 and not s["away"]
    assert s["campaign171"]["chapter"]["number"]==8
    assert {row["id"] for row in s["clues"]}==rules.CLUES
    init=chapter.initial(raw)
    assert {"FLAG_179_PRIOR_"+old_ending.upper(),"FLAG_179_RITUAL_"+flag}<=set(init["flags"])
    # The user-visible initial read must remain read-only.
    assert await state_and_items(ss,cid)==(raw,items)
    assert (await act(c,h,s,"fight_leshy")).status_code==409
    peer_id,peer=await identity(c)
    async with ss() as db:
        hero=await db.get(Character,peer_id)
        hero.hut_id=hut;hero.onboarding_step=5;hero.customization_completed=True
        hero.room_location="izba"
        # Same house and every old permission except own verified VII report.
        hero.narrative={k:v for k,v in raw.items() if k!=shrine178.KEY}
        await db.commit()
    assert (await c.get(PATH,headers=peer)).status_code==409
    assert "leshyStory" not in await shelter(c,peer)
    assert await house_facts(ss,hut,cid)==before
    legacy=game_data_manager.current.monsters_bosses.raid_bosses[rules.ID]
    assert (legacy.hp,legacy.attack,legacy.armor,legacy.min_players)==(780,46,14,3)
    assert rules.ID not in hunt087.REGIONS
    # Previous endings and rituals change the *available* native choices,
    # not merely the introduction text or a bookkeeping bit.
    enabled_ids=lambda state:{c["id"] for c in state["choices"] if c.get("enabled",True)}
    intent="remember_"+old_ending
    assert {key for key in enabled_ids(s) if key.startswith("remember_")}=={intent}
    s=await step(c,h,s,intent)
    s=await step(c,h,s,"depart_leshy")
    inherited="track_ritual_"+flag.lower()
    assert {key for key in enabled_ids(s) if key.startswith("track_ritual_")}=={inherited}
    s=await step(c,h,s,inherited)
    assert s["step"]=="encounter"


@pytest.mark.asyncio
async def test_native_solo_victory_all_phases_reward_once_and_reconnect(pg,monkeypatch):
    c,ss=pg
    hut,cid,h=await complete_vii(c,ss,monkeypatch)
    enable(monkeypatch)
    before=await house_facts(ss,hut,cid)
    prior_raw,_=await state_and_items(ss,cid)
    loot=await material_qty(ss,cid,"ancient_heartwood")
    s=await challenge(c,h)
    assert (await shelter(c,h))["leshyStory"]["mustResume"]
    assert (await world_command(c,h,await shelter(c,h),"walk",goal=[185,765])).status_code==409
    assert (await act(c,h,s,"report_protect")).status_code==409
    s=await step(c,h,s,"fight_leshy")
    assert s["step"]=="battle" and s["battle"]["enemy"]["id"]==rules.ID
    phases=set()
    for _ in range(50):
        if s["step"]!="battle":break
        b=s["battle"]
        phases.add(b["enemy"]["phase"]["number"])
        assert b["enemy"]["intent"]["tip"]
        # Reconnect reloads exact authoritative battle, not a second encounter.
        recovered=await get(c,h)
        assert recovered["revision"]==s["revision"] and recovered["battle"]==b
        action=fight_action(b)
        prev=s
        s=await step(c,h,s,action)
        replay=await act(c,h,prev,action)
        assert replay.status_code==200 and replay.json()["revision"]==s["revision"]
    assert phases=={1,2,3}, phases
    assert s["step"]=="aftermath" and s["away"],s
    assert s["sparks153"]["sparks"]==5
    assert await material_qty(ss,cid,"ancient_heartwood")==loot
    raw,_=await state_and_items(ss,cid)
    assert not chapter.saved(raw).get("runeInquiryRight")
    assert chapter.saved(raw)["guardianVictory"] and chapter.saved(raw)["encounterResolved"]
    s=await step(c,h,s,"preserve")
    assert s["step"]=="report" and not s["away"]
    a,b=await asyncio.gather(act(c,h,s,"report_protect"),act(c,h,s,"report_protect"))
    assert a.status_code==b.status_code==200,(a.text,b.text)
    assert a.json()["complete"] and b.json()["revision"]==a.json()["revision"]
    assert await material_qty(ss,cid,"ancient_heartwood")==loot+2
    assert (await act(c,h,a.json(),"report_protect")).status_code==409
    raw,_=await state_and_items(ss,cid)
    assert chapter.complete(chapter.saved(raw)) and chapter.saved(raw)["runeInquiryRight"]
    assert raw[shrine178.KEY]==prior_raw[shrine178.KEY]
    assert await house_facts(ss,hut,cid)==before
    # Actual bestiary observes the same canonical ID; not a new hunt.
    best=(await c.get("/v084/bestiary",headers=h)).json()
    entry=next(x for x in best["entries"] if x.get("id")==rules.ID)
    assert entry["wins"]==1 and entry["encounters"]==1 and not entry["repeatable"]
    async with ss() as db:
        char=await db.get(Character,cid)
        assert sum(row["ts"]==chapter.KEY+":complete" for row in char.biography_log)==1
        if settings.enable_chronicle158:
            count=await db.scalar(text(
                "SELECT count(*) FROM public.shron_chronicle_entry158 WHERE hut_id=:hut AND source_key=:key"),
                {"hut":hut,"key":f"{chapter.KEY}:complete:{cid}"})
            assert count==1


@pytest.mark.asyncio
async def test_native_retreat_real_boss_death_and_flag_evacuate(pg,monkeypatch):
    c,ss=pg
    hut,cid,h=await complete_vii(c,ss,monkeypatch,prepared=False,low_hp=True)
    enable(monkeypatch)
    before=await house_facts(ss,hut,cid)
    s=await challenge(c,h,track="track_bypass")
    s=await step(c,h,s,"fight_leshy")
    s=await step(c,h,s,"retreat")
    assert s["step"]=="paused" and not s["away"] and s["sparks153"]["sparks"]==5
    s=await step(c,h,await get(c,h),"resume")
    assert s["step"]=="challenge" and s["away"]
    s=await step(c,h,s,"fight_leshy")
    for _ in range(16):
        if s["step"]!="battle":break
        before_move=s
        available={a["id"] for a in s["battle"]["actions"] if a.get("enabled")}
        action="attack" if "attack" in available else "guard"
        s=await step(c,h,s,action)
    assert s["step"]=="paused" and not s["away"],s
    assert s["lifeOutcome153"]["lost_spark"] and s["sparks153"]["sparks"]==4
    replay=await act(c,h,before_move,action)
    assert replay.status_code==200 and replay.json()["sparks153"]["sparks"]==4
    assert (await get(c,h))["sparks153"]["sparks"]==4
    assert (await act(c,h,s,"resume")).status_code==409
    # Only elapsed recovery, not an administrative victory, heal or item.
    async with ss() as db:
        char=await db.get(Character,cid)
        char.narrative={**char.narrative,"recover_until":int(time.time())-1}
        await db.commit()
    s=await step(c,h,await get(c,h),"resume")
    assert s["step"]=="challenge" and s["away"]
    monkeypatch.setattr(settings,"enable_leshy179_art_ready",False)
    async with ss() as db:
        assert await chapter.evacuate_all(db)>=1
    assert "leshyStory" not in await shelter(c,h)
    raw,_=await state_and_items(ss,cid)
    assert chapter.saved(raw)["step"]=="paused" and life153.public(raw)["sparks"]==4
    assert not chapter.saved(raw).get("runeInquiryRight")
    assert await house_facts(ss,hut,cid)==before


@pytest.mark.asyncio
async def test_two_signed_heroes_at_challenge_reservation_and_retreat(pg,monkeypatch):
    c,ss=pg
    async with ss() as db:
        if not await db.scalar(text("select to_regclass('public.shron_coop_battle157') IS NOT NULL")):
            pytest.skip("requires the isolated 157 schema in dedicated 179 CI")
    hut,a,ha=await complete_vii(c,ss,monkeypatch)
    _,b,hb=await complete_vii(c,ss,monkeypatch,ending="witness",ritual="partial")
    # Existing verified old saves move to the same test hut before VIII.
    async with ss() as db:
        hero=await db.get(Character,b); hero.hut_id=hut
        for item in (await db.scalars(select(Item).where(Item.owner_char_id==b))).all():
            item.hut_id=hut
        await db.commit()
    enable(monkeypatch)
    await challenge(c,ha); await challenge(c,hb,opening="witness")
    monkeypatch.setattr(settings,"enable_coop157",True)
    sockets=[]
    before=[await house_facts(ss,hut,cid) for cid in (a,b)]
    for cid in (a,b):
        sock=BackSocket();sid=await ws_manager.connect(hut,cid,sock);sockets.append((cid,sid))
    async def coop(h):
        r=await c.get("/coop157",headers=h)
        assert r.status_code==200,r.text
        return r.json()
    async def command(h,sid,round_no,action):
        r=await c.post("/coop157/command",headers=h,json={
            "sessionId":sid,"round":round_no,"action":action})
        assert r.status_code==200,(action,r.text)
        return r.json()["session"]
    try:
        assert str(b) in {x["id"] for x in (await coop(ha))["peers"]}
        r=await c.post("/coop157/invite",json={"targetId":str(b)},headers=ha)
        assert r.status_code==200,r.text
        sid=r.json()["session"]["id"]
        active=await command(hb,sid,0,"accept")
        assert active["status"]=="active" and active["foe"]==rules.ID
        # Native personal fight cannot run simultaneously with the reserved duo.
        # Read current revisions rather than stale snapshots (which intentionally replay).
        assert (await act(c,ha,await get(c,ha),"fight_leshy")).status_code==409
        assert (await act(c,hb,await get(c,hb),"fight_leshy")).status_code==409
        round_no=active["round"]
        await asyncio.gather(command(ha,sid,round_no,"defend"),command(hb,sid,round_no,"defend"))
        view=(await coop(ha))["session"]
        assert view["round"]==round_no+1
        replay=await command(ha,sid,round_no,"defend")
        assert replay["round"]==view["round"]
        # Both genuine authenticated players return with no death or chapter credit.
        end=await asyncio.gather(command(ha,sid,view["round"],"retreat"),
                                 command(hb,sid,view["round"],"retreat"))
        assert (await coop(ha))["session"]["status"]=="retreated",end
        for i,(cid,h) in enumerate(((a,ha),(b,hb))):
            p=await get(c,h)
            raw,_=await state_and_items(ss,cid)
            assert p["step"]=="paused" and p["sparks153"]["sparks"]==5 and not p["away"], (p["step"], p["away"], p["revision"],raw.get("_coopBattle157"),chapter.saved(raw))
            assert not raw.get("_coopBattle157") and not chapter.saved(raw).get("runeInquiryRight")
            assert await house_facts(ss,hut,cid)==before[i]
    finally:
        for cid,sid in sockets:
            await ws_manager.close_session(hut,cid,sid)


@pytest.mark.asyncio
async def test_signed_leshy_visual_accessories_challenge_and_current_battle(pg,monkeypatch):
    from app.domains.combat.appearance_120 import VISUAL_ACCESSORIES179D
    c,ss=pg
    hut,cid,h=await complete_vii(c,ss,monkeypatch)
    async with ss() as db:
        for slot,(code,name) in VISUAL_ACCESSORIES179D.items():
            db.add(Item(owner_char_id=cid,hut_id=hut,template_code=code,category=ItemCategory.ARMOR,
                        equipped_slot=slot,quantity=1,durability=80,max_durability=100,
                        quality_score=80,genetics={"custom_name":name}))
        # A second cloak carried in the bag is neither fitted nor a duplicate.
        code,name=VISUAL_ACCESSORIES179D["CLOAK"]
        db.add(Item(owner_char_id=cid,hut_id=hut,template_code=code,category=ItemCategory.ARMOR,
                    quantity=1,durability=100,max_durability=100,quality_score=80,
                    genetics={"custom_name":name,"ridgeCraft":True}))
        await db.commit()
    enable(monkeypatch)
    s=await challenge(c,h)
    expected=[{"code":code,"name":name,"slot":slot,"condition":80}
              for slot,(code,name) in VISUAL_ACCESSORIES179D.items()]
    assert s["visualAccessories"]==expected
    s=await step(c,h,s,"fight_leshy")
    assert s["battle"]["renderKit"]["visualAccessories"]==expected
    assert "ridge_wind_cloak" not in [p["code"] for p in s["battle"]["renderKit"]["armor"]]
    async def exact_rows():
        async with ss() as db:
            rows=(await db.scalars(select(Item).where(Item.owner_char_id==cid))).all()
            return {str(i.id):(i.template_code,i.quantity,i.equipped_slot,i.durability,i.max_durability,i.genetics)
                    for i in rows}
    before_raw,before_items=await state_and_items(ss,cid)
    before_exact=await exact_rows()
    reread=await get(c,h)
    after_raw,after_items=await state_and_items(ss,cid)
    assert reread["battle"]==s["battle"] and reread["revision"]==s["revision"]
    assert before_raw==after_raw and before_items==after_items and before_exact==await exact_rows()
    s=await step(c,h,s,"retreat")
    assert s["step"]=="paused"
