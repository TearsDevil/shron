"""Real stage8 event presentation, not an invented named NPC or mock response.

Prepared old-save checkpoint with completed previous chapter stages. Actual
signed client and normal server choices for all three canonical first-night
events. Can also run against exact baseline with SHRON_SCENE702_BEFORE=1.
"""
import os
from pathlib import Path
from copy import deepcopy
import pytest
from sqlalchemy import select
from app.core.config import settings
from app.models.game import Character,CharacterStatus,User
from .test_mire060 import make_hero,game_view
from .test_package5_integration import test_client,fresh_hut_per_test,_build_signed_init_data

@pytest.mark.asyncio
async def test_signed_native_first_night_scene(test_client,fresh_hut_per_test,monkeypatch):
    chrome=os.environ.get("SHRON246_CHROME")
    if not chrome:pytest.skip("Local Chromium not configured")
    from playwright.async_api import async_playwright
    from .test_buffy246_browser import open_browser,page_for,start_server
    from app.api.routers import shron_030_router as native
    client,dbs=test_client;before_mode=os.environ.get("SHRON_SCENE702_BEFORE")=="1"
    bot="123456:LOCAL_TEST_BOT"
    monkeypatch.setattr(settings,"app_env","development")
    monkeypatch.setattr(settings,"bot_token",bot)
    monkeypatch.setattr(settings,"enable_first_evening224",False)
    cid,h=await make_hero(client,dbs,first_night=False,roads=1,hp=85)
    async with dbs() as db:
        hero=await db.get(Character,cid);user=await db.get(User,hero.user_id)
        hero.onboarding_step=0;hero.customization_completed=True
        hero.appearance={"preset":"preset_m_wanderer_0","customized":True}
        hero.status=CharacterStatus.IDLE;hero.stamina=75
        raw=deepcopy(hero.narrative);raw.update(night_index=0,defense=0)
        flags={flag for i in range(1,8) for flag in native.engine.stages_by_id[i]["required_server_flags"]}
        raw["narrative"].update(active_stage=8,completed_stages=list(range(1,8)),chapter_completed=False,
                                current_dialogue_node=None,in_personal_prologue=True,
                                server_flags=sorted(flags|{"upstairs","onboarding142"}),
                                prologue_space={"stove_state":"BURNING","hatch_state":"UNLOCKED",
                                "door_state":"CLOSED","workbench_state":"COMPLETED","unlocked_floors":[1],
                                "equipped_weapon":"knotted_cudgel","tutorial_items":{}})
        hero.narrative=raw
        await db.commit()
        signed=_build_signed_init_data(user.tg_id,"QA Первая ночь",bot)
    starting=await game_view(client,h)
    assert starting["stage"]==8 and not starting["done"] and starting["dialogueId142"]=="fn_01_door_scratching"
    assert starting["nightPhase217"]=="night"
    monkeypatch.setattr(settings,"app_env","production")
    server,task=await start_server(18894)
    proof=Path(os.environ["SHRON246_UI_OUT"]);proof.mkdir(parents=True,exist_ok=True)
    errors=[];writes=[];v=starting
    try:
        async with async_playwright() as pw:
            browser=await open_browser(pw,chrome);ctx,page=await page_for(browser,"http://127.0.0.1:18894",390,844,signed)
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.on("request",lambda r:writes.append(r.post_data_json["action"]) if r.method=="POST" and r.url.endswith("/v030/command") else None)
            await page.goto("http://127.0.0.1:18894",wait_until="domcontentloaded")
            panel=page.locator("[data-goal-dialogue141][data-night-event]")
            await panel.wait_for()
            for index,event in enumerate(native.night_events):
                await panel.get_by_text(event["title"],exact=True).first.wait_for()
                # Native stage8 conveys an event title, not a portrait-bearing speaker.
                assert await panel.locator(".npc681-portrait,.speaker").count()==0
                assert event["description"] in await panel.inner_text()
                for choice in event["choices"]:
                    assert await panel.locator(f'[data-prologue-choice="{choice["id"]}"]').count()==1
                assert await panel.locator("[data-prologue-choice]").count()==len(event["choices"])
                assert await page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                await page.screenshot(path=str(proof/f"night-{index+1}-390.png"))
                if not before_mode:
                    assert await panel.get_attribute("data-scene-dialogue702")=="night"
                    # A short enlarged mobile view must still expose true original
                    # text and permit reaching every native choice, without clicks.
                    for w,height,font in ((320,430,200),(320,340,150),(320,200,200)):
                        await page.set_viewport_size({"width":w,"height":height})
                        await page.evaluate("(f)=>document.documentElement.style.fontSize=f+'%'",font)
                        for choice in event["choices"]:
                            ctl=panel.locator(f'[data-prologue-choice="{choice["id"]}"]')
                            await ctl.evaluate("e=>e.scrollIntoView({block:'center',inline:'nearest'})")
                            await ctl.click(trial=True,timeout=5000)
                            box=await ctl.bounding_box()
                            assert box and box["x"]>=-1 and box["x"]+box["width"]<=w+1
                            if box["height"]<=height-2:
                                assert box["y"]>=-1 and box["y"]+box["height"]<=height+1,(w,height,font,box)
                        assert await panel.evaluate("e=>e.scrollWidth<=e.clientWidth+1")
                        assert await page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                        if index==0 and height==200:await page.screenshot(path=str(proof/"night-1-320x200-200font.png"))
                    await page.set_viewport_size({"width":390,"height":844});await page.evaluate("document.documentElement.style.fontSize='100%'")
                # Standard-size actual choice uses unchanged server command once.
                action=event["choices"][0]["id"]
                ctl=panel.locator(f'[data-prologue-choice="{action}"]')
                async with page.expect_response(lambda r:r.request.method=="POST" and r.url.endswith("/v030/command") and r.request.post_data_json.get("action")==action) as accepted:
                    await ctl.click()
                response=await accepted.value;assert response.status==200,await response.text()
                new=await response.json()
                assert new["revision"]==v["revision"]+1
                assert any(x.get("label")==event["choices"][0]["chronicle_entry"] for x in new["journal"])
                if index<2:
                    assert new["dialogueId142"]==native.night_events[index+1]["id"]
                    await panel.get_by_text(native.night_events[index+1]["title"],exact=True).first.wait_for()
                    await page.reload(wait_until="domcontentloaded");await panel.wait_for()
                else:
                    assert "dialogue" not in new and new.get("action")=="first_night_survived"
                v=new
            assert writes==[event["choices"][0]["id"] for event in native.night_events]
            assert not errors,errors
            await ctx.close();await browser.close()
    finally:
        server.should_exit=True;await task
    async with dbs() as db:
        hero=await db.get(Character,cid);assert hero.narrative["night_index"]==3
        assert hero.stamina==79
        assert sum(1 for e in hero.biography_log if e.get("ts")=="night_1")==3

@pytest.mark.asyncio
async def test_signed_known_borislav_portrait_and_full_prose_regression(test_client,fresh_hut_per_test,monkeypatch):
    chrome=os.environ.get("SHRON246_CHROME")
    if not chrome:pytest.skip("Local Chromium not configured")
    from playwright.async_api import async_playwright
    from .test_buffy246_browser import open_browser,page_for,start_server
    client,dbs=test_client
    bot="123456:LOCAL_TEST_BOT"
    monkeypatch.setattr(settings,"app_env","development");monkeypatch.setattr(settings,"bot_token",bot)
    monkeypatch.setattr(settings,"enable_first_evening224",False)
    cid,h=await make_hero(client,dbs,first_night=False,roads=0,hp=85)
    async with dbs() as db:
        hero=await db.get(Character,cid);user=await db.get(User,hero.user_id)
        hero.customization_completed=True;hero.onboarding_step=0
        hero.appearance={"preset":"preset_m_wanderer_0","customized":True}
        raw=deepcopy(hero.narrative);raw["narrative"].update(active_stage=1,completed_stages=[],chapter_completed=False,
             current_dialogue_node="prologue_wake",in_personal_prologue=True,server_flags=["first_approach142"])
        hero.narrative=raw;await db.commit();signed=_build_signed_init_data(user.tg_id,"QA Борислав",bot)
    original=await game_view(client,h);assert original["dialogue"]["speaker"]=="Борислав"
    monkeypatch.setattr(settings,"app_env","production");server,task=await start_server(18894)
    try:
        async with async_playwright() as pw:
            browser=await open_browser(pw,chrome);ctx,page=await page_for(browser,"http://127.0.0.1:18894",390,844,signed)
            await page.goto("http://127.0.0.1:18894",wait_until="domcontentloaded")
            panel=page.locator("[data-goal-dialogue141][data-npc681=true]");await panel.wait_for()
            assert await panel.get_attribute("data-scene-dialogue702") is None
            await panel.locator(".npc681-portrait").evaluate("e=>e.decode()")
            read=panel.get_by_role("button",name="Читать полностью",exact=True)
            await read.click();assert await panel.locator(".story220-reader").get_attribute("data-unfold702")=="true"
            assert await panel.locator(".story702-prose-source").inner_text()==original["dialogue"]["text"]
            ctl=panel.locator('[data-prologue-choice="where_am_i"]')
            async with page.expect_response(lambda r:r.request.method=="POST" and r.url.endswith("/v030/command") and r.request.post_data_json.get("action")=="where_am_i") as accepted:
                await ctl.click()
            response=await accepted.value;assert response.status==200
            result=await response.json();assert result["dialogueId142"]=="node_where_am_i" and result["revision"]==original["revision"]+1
            await ctx.close();await browser.close()
    finally:
        server.should_exit=True;await task
