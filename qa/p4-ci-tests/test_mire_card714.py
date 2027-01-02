"""Only isolated, signed PG/API P2 proof. Old adventure arrival is a fixture;
all decisions and combat after this point are real commands; no seeded wins.
"""
import asyncio
import uuid
from copy import deepcopy
import pytest
from sqlalchemy import select
from app.core.config import settings
from app.core.game_data import game_data_manager
from app.domains.world import mire063 as story
from app.domains.combat import mire_card714 as p2, cards389 as e
from app.models.game import Character, Item, User, ItemRarity
from .test_mire063 import isolated, player,get,post,run
from .test_mire060 import items_by_code
from .test_package5_integration import test_client,_build_signed_init_data,fresh_hut_per_test

pytestmark=pytest.mark.asyncio

async def signed_fixture(c,sessions,mp,*,enabled=True,hp=100,weapon=True,successor=False):
    # Existing verified arrival, not a claim of natural new-character unlock.
    for prop,val in (
        ("enable_card714_mire_local",enabled),("enable_card714_mire_v2_local",successor),("enable_card702_retained",True),
        ("enable_card663_release",True),("enable_gear160",True),("enable_wear222",True),
        ("five_sparks153_enabled",True),("enable_fate201",successor),("bot_token","123456:P2_TEST_ONLY_TOKEN"),
    ):mp.setattr(settings,prop,val)
    cid,_ = await player(c,sessions,hp=hp)
    async with sessions() as db:
        ch=await db.get(Character,cid)
        tg=(await db.get(User,ch.user_id)).tg_id
        ch.customization_completed=True
        ch.appearance={"preset":"preset_m_wanderer_0","customized":True}
        row=await db.scalar(select(Item).where(Item.owner_char_id==cid, Item.template_code=="knotted_cudgel"))
        if weapon:
            cfg=game_data_manager.current
            row.rarity=ItemRarity.COMMON
            row.quality_score=cfg.balance.crafting.rarity_tiers["COMMON"].min_q
            row.genetics={"stats":dict(cfg.recipes_riddles.recipes["knotted_cudgel"].base_stats)}
            assert p2.gear631.quote(row) is not None
        else: await db.delete(row)
        await db.commit()
    auth=await c.post("/auth/telegram",json={"init_data":_build_signed_init_data(tg,"P2",settings.bot_token)})
    assert auth.status_code==200,auth.text
    return cid,{"Authorization": "Bearer "+auth.json()["access_token"]}

async def route(c,h):
    v=await get(c,h)
    for act in ("investigate","follow","read_tracks","inspect_patrol","approach_bolotnik","fight"):
        v=await run(c,h,v,act)
    return v

def play_id(card):
    return "card_mire_play_"+p2.ALPHABET[int(card["id"])]

@pytest.mark.parametrize("armed",[False,True])
async def test_real_route_pinned_off_sync_and_retreat(isolated,fresh_hut_per_test,monkeypatch,armed):
    c,sessions=isolated
    cid,h=await signed_fixture(c,sessions,monkeypatch,weapon=armed)
    v=await route(c,h)
    assert v["status"]=="combat",v
    card=v[p2.KEY]
    assert card["enemyName"]=="Болотник" and card["enemyMaxHealth"]==85
    assert card["rulesVersion"]=="702-retained-5x3-v1" and len(card["hand"])==5
    assert card["slotsRemaining"]==3 and card["intentCode"]=="brace"
    monkeypatch.setattr(settings,"enable_card714_mire_local",False)
    monkeypatch.setattr(settings,"enable_card714_mire_v2_local",True)
    current=await get(c,h)
    assert current[p2.KEY]==card
    # Classic commands cannot accidentally advance the card pin.
    assert (await post(c,h,v,"attack")).status_code==409
    # Identical network retry: only one response applied.
    pair=await asyncio.gather(post(c,h,v,"card_mire_end"),post(c,h,v,"card_mire_end"))
    assert [r.status_code for r in pair]==[200,200]
    a,b=[r.json() for r in pair]
    assert [a["commandApplied"],b["commandApplied"]].count(True)==1
    v=await get(c,h)
    assert v["revision"]==current["revision"]+1 and v[p2.KEY]["intentCode"]=="heavy"
    v=await run(c,h,v,"card_mire_retreat")
    assert v["status"]=="return" and p2.KEY not in v
    assert "bog_wraith" not in v["defeated"]
    v=await run(c,h,v,"home")
    assert v["atHut"] and (await items_by_code(sessions,cid))["bog_oak"]==0

async def test_legacy_never_converts(isolated,fresh_hut_per_test,monkeypatch):
    c,sessions=isolated
    cid,h=await signed_fixture(c,sessions,monkeypatch,enabled=False)
    v=await route(c,h)
    assert p2.KEY not in v and v["combat"]["status"]=="active"
    monkeypatch.setattr(settings,"enable_card714_mire_local",True)
    assert p2.KEY not in await get(c,h)
    assert (await post(c,h,v,"card_mire_end")).status_code==409
    v=await run(c,h,v,"guard")
    assert v["combat"]["status"]=="active" and p2.KEY not in v

async def test_actual_route_tactical_try_no_fabricated_wins(isolated,fresh_hut_per_test,monkeypatch):
    c,sessions=isolated
    cid,h=await signed_fixture(c,sessions,monkeypatch)
    v=await route(c,h)
    assert p2.KEY in v
    trace=[]
    # No hidden draw/step inspection or hand injection. Only committed public
    # intent and cards. Attempt is allowed to retreat or lose.
    for _ in range(100):
        if p2.KEY not in v:break
        cap=v[p2.KEY];legal=[x for x in cap["hand"] if x["enabled"]]
        dodge=next((x for x in legal if x["code"]=="duck"),None)
        def value(card,key):return next((r.get("value",0) or 0 for r in card["preview"] if r["label"]==key),0)
        attacks=[x for x in legal if value(x,"Урон")>0]
        defense=[x for x in legal if value(x,"Защита")>0]
        if cap["intentCode"] in ("heavy","strike") and dodge and not any("уходит" in x for x in cap["conditions"]):
            chosen=dodge
        elif cap["intentCode"]!="brace" and not any("уходит" in x for x in cap["conditions"]) and defense and cap["health"]<65:
            chosen=max(defense,key=lambda x:value(x,"Защита"))
        elif attacks:chosen=max(attacks,key=lambda x:value(x,"Урон"))
        else:chosen=None
        action=play_id(chosen) if chosen else "card_mire_end"
        v=await run(c,h,v,action)
        trace.append(v[p2.RECEIPT])
        assert all(x["revision"]==trace[0]["revision"]+i for i,x in enumerate(trace))
        if p2.KEY in v:
            assert len(v[p2.KEY]["hand"])<=5 and 0<=v[p2.KEY]["slotsRemaining"]<=3
    if p2.KEY in v: v=await run(c,h,v,"card_mire_retreat")
    assert v["status"] in ("aftermath","return")
    if v["status"]=="aftermath":
        assert "bog_wraith" in v["defeated"]
        # Exact staged loot delivered by existing home transaction.
        before=(await items_by_code(sessions,cid))["bog_oak"]
        assert before==0
        terminal=deepcopy(v)
        v=await run(c,h,v,"home")
        assert (await items_by_code(sessions,cid))["bog_oak"]==1
        stale=await post(c,h,terminal,"home")
        assert stale.status_code==200 and stale.json()["commandApplied"] is False
        assert (await items_by_code(sessions,cid))["bog_oak"]==1
    else:
        assert "bog_wraith" not in v["defeated"]
    print({"outcome":v["status"],"defeated":v["defeated"],"trace":trace})

@pytest.mark.parametrize("width,height,scale,successor",[(390,844,100,False),(320,320,200,False),(390,844,100,True),(320,320,200,True)])
async def test_signed_mobile_existing_story_entry(isolated,fresh_hut_per_test,monkeypatch,width,height,scale,successor):
    import os
    from pathlib import Path
    from .test_buffy246_browser import open_browser,page_for,start_server
    if not os.getenv("SHRON_P2_CHROME") or not os.getenv("SHRON_P2_OUT"):pytest.skip("Chromium explicitly required")
    from playwright.async_api import async_playwright
    c,sessions=isolated
    cid,h=await signed_fixture(c,sessions,monkeypatch,successor=successor)
    v=await route(c,h)
    assert v[p2.KEY]["version"]==(p2.VERSION2 if successor else p2.VERSION)
    monkeypatch.setattr(settings,"enable_card714_mire_local",False)
    monkeypatch.setattr(settings,"enable_card714_mire_v2_local",False)
    async with sessions() as db:
        tg=(await db.get(User,(await db.get(Character,cid)).user_id)).tg_id
    signed=_build_signed_init_data(tg,"P2",settings.bot_token)
    out=Path(os.environ["SHRON_P2_OUT"]);out.mkdir(parents=True,exist_ok=True)
    tag=f"v{2 if successor else 1}-{width}x{height}-{scale}"
    port=18893
    monkeypatch.setattr("app.api.ws_hut.AsyncSessionLocal",sessions)
    server,task=await start_server(port)
    try:
        async with async_playwright() as pw:
            browser=await open_browser(pw,os.environ["SHRON_P2_CHROME"])
            ctx,page=await page_for(browser,f"http://127.0.0.1:{port}",width,height,signed)
            errors=[];page.on("pageerror",lambda e: errors.append(str(e)))
            await page.goto(f"http://127.0.0.1:{port}",wait_until="domcontentloaded")
            await page.evaluate("(n)=>document.documentElement.style.setProperty('font-size',n+'%','important')",scale)
            shell=page.get_by_role("dialog",name="Схватка в пути")
            await shell.wait_for()
            assert await shell.locator(".card405-hand button").count()==5
            assert await shell.get_by_text("Болотник",exact=True).count()>0
            bounds=await page.evaluate("()=>({scroll:document.documentElement.scrollWidth,width:innerWidth})")
            assert bounds["scroll"]<=bounds["width"]+1,bounds
            await page.screenshot(path=str(out/f"{tag}-initial.png"))
            await shell.locator(".card405-hand button").first.click()
            assert await shell.get_by_role("button",name="Сыграть карту").count()==1
            await page.screenshot(path=str(out/f"{tag}-inspect.png"))
            end=shell.get_by_role("button",name="Конец хода")
            async with page.expect_response(lambda r:r.request.method=="POST" and r.request.post_data_json.get("action")=="card_mire_end") as pending:
                await end.click()
            response=await pending.value;assert response.ok,await response.text()
            after=await response.json();assert after["revision"]==v["revision"]+1
            assert after[p2.KEY]["intentCode"]=="heavy"
            sync=shell.get_by_role("button",name="Сверить бой")
            await sync.click()
            await page.wait_for_timeout(350)
            assert (await get(c,h))["revision"]==after["revision"]
            await page.screenshot(path=str(out/f"{tag}-after-sync.png"))
            if successor:
                await page.reload(wait_until="domcontentloaded")
                await shell.wait_for()
                persisted=await get(c,h)
                assert persisted["revision"]==after["revision"] and persisted[p2.KEY]==after[p2.KEY]
            retreat=shell.get_by_role("button",name="Отступить")
            async with page.expect_response(lambda r:r.request.method=="POST" and r.request.post_data_json.get("action")=="card_mire_retreat") as pending:
                await retreat.click()
            response=await pending.value;assert response.ok,await response.text()
            assert (await response.json())["status"]=="return"
            assert not errors,errors
            await ctx.close();await browser.close()
    finally:
        server.should_exit=True
        await task

def policy(p,legacy,tactical):
    b=p["battle"]
    choices=[]
    for i in b["hand"]:
        if p2.legal(p,legacy,i):
            clone=deepcopy(p); old=deepcopy(legacy)
            result=p2.card_play(clone,old,i)
            choices.append((i,result["damage"],clone["battle"]["block"]-b["block"],result["card"]=="duck",
                            result["cost"],clone["battle"]["power"]-b["power"]))
    if not choices: return None
    if tactical and b["intent"]=="heavy" and not p["dodged"]:
        duck=next((x for x in choices if x[3]),None)
        if duck:return duck[0]
    # At a lighter strike take cover or attack; never use the costly duck
    # automatically on every strike. Use support cards to cycle a bad hand.
    if tactical and b["intent"]!="brace" and not p["dodged"] and b["block"]<min(p2.raw_incoming(p),8):
        guards=[x for x in choices if x[2]>0 and not x[3]]
        if guards:return max(guards,key=lambda x:x[2])[0]
    hits=[x for x in choices if x[1]>0]
    if hits:return max(hits,key=lambda x:(x[1],-x[4]))[0]
    breathing=[x for x in choices if x[-1]>0]
    if breathing:return breathing[0][0]
    cycle=[x for x in choices if not x[3]]
    return max(cycle,key=lambda x:(x[2],-x[4]))[0] if cycle else None

def simulate_card(ch,rows,legacy0,seed,tactical,variant="v1"):
    legacy=deepcopy(legacy0)
    b=p2.make_state(ch,rows,seed,legacy,successor=variant=="v2_runtime")
    assert b is not None
    if variant in ("body_parry","body_parry_native_recovery"):
        # Simulation-only composition change, determined by deck slot, NEVER
        # hand contents or RNG. Restore the actual 440 body mix duck/parry
        # that 454 collapsed to duck. Same seeded shuffled card indices.
        body=[i for i,role in enumerate(b["six439"]["roles"]) if role=="body" and b["cards"][i]=="duck"]
        for i in body[1::2]: b["cards"][i]="parry"
    p={"version":p2.VERSION2 if variant=="v2_runtime" else p2.VERSION,"attempt":1,"enemy":p2.ENEMY,"battle":b,
       "hp":b["hp"],"stamina":legacy["stamina"],"opening":False,"dodged":False,
       "turnStartEnemy":b["enemy"],"revision":1,"weaponUUID":str(rows[0].id) if rows else None}
    if variant=="v2_runtime":p["guarded"]=False
    assert p2.valid(p)
    stats=dict(turns=0,noAttack=0,noGuard=0,noEvade=0,noPlayable=0,staminaStarved=0,
               evades=0,openings=0,usedOpenings=0,plays=0,retreatAvailable=0,nativeRecoveryGained=0)
    wear=b["weaponWear"]
    while not b["result"]:
        stats["turns"]+=1
        stats["retreatAvailable"]+=1  # valid pin, no resource requirement
        legal=[i for i in b["hand"] if p2.legal(p,legacy,i)]
        rows0=[]
        for i in legal:
            clone=deepcopy(p); old=deepcopy(legacy)
            result=p2.card_play(clone,old,i)
            rows0.append((result["damage"],clone["battle"]["block"]-b["block"],result["card"]))
        stats["noPlayable"]+=int(not legal)
        stats["noAttack"]+=int(not any(r[0]>0 for r in rows0))
        stats["noGuard"]+=int(not any(r[1]>0 for r in rows0))
        if b["intent"]!="brace":stats["noEvade"]+=int(not any(r[2]=="duck" for r in rows0))
        stats["staminaStarved"]+=int(not legal and any(e.legal(b,i) for i in b["hand"]))
        actual_guard=False
        for _ in range(3):
            idx=policy(p,legacy,tactical)
            if idx is None:break
            opened=p["opening"]
            played=p2.card_play(p,legacy,idx);stats["plays"]+=1
            actual_guard |= played["card"]=="parry"
            stats["usedOpenings"]+=int(opened and not p["opening"])
            assert p2.valid(p)
            if b["result"]:break
        if b["result"]:break
        # Do not deliberately throw away the character if the next disclosed
        # blow is lethal after the chosen defense; retreat costs no Spark.
        if tactical and not p["dodged"] and p2.raw_incoming(p)-b["block"]>=b["hp"]:
            p2.six.retreat(b);break
        end=p2.card_end(p,legacy)
        stats["nativeRecoveryGained"]+=end.get("staminaRecovered",0)
        if variant=="body_parry_native_recovery" and not b["result"]:
            # Candidate modeling ONLY. Native sandbox after surviving the
            # committed turn restores 5, or 18 on actual guard (line 470).
            cap=legacy["loadout"]["stamina"]
            after=min(cap,p["stamina"]+(18 if actual_guard else 5))
            stats["nativeRecoveryGained"]+=after-p["stamina"]
            p["stamina"]=after
        stats["evades"]+=int(end["evaded"]>0);stats["openings"]+=int(end["opening"])
        legacy=p2.mirror(p,legacy)
        assert p2.valid(p)
    return {**stats,"seed":seed,"policy":"tactical" if tactical else "greedy",
            "variant":variant,"result":b["result"],"hp":b["hp"],"stamina":p["stamina"],"enemy":b["enemy"],
            "wear":wear-b["weaponWear"]}

def simulate_classic(s,tactical):
    b=deepcopy(s)
    for i in range(40):
        if b["status"]!="active":break
        intent=b["intent"]
        act=("heavy" if b.get("opening") or intent=="brace" else "dodge" if intent=="heavy" else "attack") if tactical else "heavy"
        if p2.classic.reason(b,act):act="guard"
        # This is only the paired model's ordinary existing reducer, not a
        # player operation or a real outcome receipt.
        b=p2.classic.advance(b,act)
    return {"policy":"tactical" if tactical else "greedy","status":b["status"],
            "hp":b["hp"],"stamina":b["stamina"],"enemy":b["enemyHp"],
            "turns":b["round"],"wear":s.get(p2.wear222.KEY,0)-b.get(p2.wear222.KEY,0)}

async def test_small_paired_seed_diagnostics(isolated,fresh_hut_per_test,monkeypatch):
    import json,os
    from pathlib import Path
    c,sessions=isolated
    cid,h=await signed_fixture(c,sessions,monkeypatch)
    v=await route(c,h);assert p2.KEY in v
    async with sessions() as db:
        ch=await db.get(Character,cid)
        legacy=deepcopy(ch.narrative[story.KEY]["battle"])
        rows=(await db.scalars(select(Item).where(Item.owner_char_id==cid,Item.equipped_slot=="MAIN_HAND"))).all()
        # Same actual canonical fixture UUID/loadout, no rewards and no writes;
        # 24 paired seeds (48 card fights) versus deterministic classic 2 policies.
        data=[simulate_card(ch,rows,legacy,seed,tactic) for seed in range(1,25) for tactic in (False,True)]
        alternatives=[simulate_card(ch,rows,legacy,seed,tactic,variant)
                      for seed in range(1,25)
                      for variant,tactic in (("body_parry",True),("body_parry_native_recovery",True),("body_parry_native_recovery",False))]
        classic=[simulate_classic(legacy,tactic) for tactic in (False,True)]
    result={"fixture":"same signed PG character, snapshot after real approach/fight; initial arrival fixture",
            "card":data,"alternatives_model_only":alternatives,"classical":classic}
    if os.getenv("SHRON_P2_OUT"):
        out=Path(os.environ["SHRON_P2_OUT"]);out.mkdir(parents=True,exist_ok=True)
        (out/"paired.json").write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print(json.dumps(result,ensure_ascii=False))
    assert len(data)==48 and len(alternatives)==72

@pytest.mark.parametrize("successor",[False,True])
async def test_directed_native_loss_receipt_once(isolated,fresh_hut_per_test,monkeypatch,successor):
    # Low-health initial fixture explicitly; no forced roll or final status.
    c,sessions=isolated
    cid,h=await signed_fixture(c,sessions,monkeypatch,hp=2,successor=successor)
    v=await route(c,h)
    assert p2.KEY in v
    v=await run(c,h,v,"card_mire_end") # brace
    old=v
    before=old["sparks153"]["sparks"]
    v=await run(c,h,v,"card_mire_end") # unguarded heavy
    assert v["status"]=="return" and v[p2.RECEIPT]["result"]=="loss"
    if successor: assert v[p2.RECEIPT]["staminaRecovered"]==0
    life=v["lifeOutcome153"]
    assert life["enemyId"]=="bog_wraith"
    assert v["sparks153"]["sparks"]==before-int(life["lost_spark"])
    repeat=await post(c,h,old,"card_mire_end")
    assert repeat.status_code==200 and repeat.json()["commandApplied"] is False
    assert repeat.json()["lifeOutcome153"]==life
    assert repeat.json()["sparks153"]==v["sparks153"]
    assert (await items_by_code(sessions,cid))["bog_oak"]==0
    print("DIRECTED defeat",life)

async def test_directed_victory_settlement_fixture_not_natural(isolated,fresh_hut_per_test,monkeypatch):
    # Deliberately directed 1 HP foe fixture, NOT natural victory, solely
    # to prove the native result bridge and its idempotent staged loot.
    c,sessions=isolated
    cid,h=await signed_fixture(c,sessions,monkeypatch)
    monkeypatch.setattr(p2.secrets,"randbits",lambda _:1)
    v=await route(c,h)
    assert p2.KEY in v
    async with sessions() as db:
        ch=await db.get(Character,cid)
        raw=deepcopy(ch.narrative);s=raw[story.KEY];p=s[p2.KEY]
        # If seed 1 did not draw a legal attack, use a fixed alternative
        # seed explicitly in this fixture, not a manipulated player draw.
        rows=(await db.scalars(select(Item).where(Item.owner_char_id==cid,Item.equipped_slot=="MAIN_HAND"))).all()
        for seed in range(1,25):
            b=p2.make_state(ch,rows,seed,s["battle"]);p["battle"]=b
            if any(p2.legal(p,s["battle"],i) and p2.e.C[p2.e.code(b,i)][0] in
                   ("Короткий тычок","Разгон сучком") for i in b["hand"]):break
        else: pytest.fail("No attack in directed fixture seeds")
        p["battle"]["enemy"]=1;p["turnStartEnemy"]=1;s["battle"]["enemyHp"]=1
        assert p2.valid(p)
        ch.narrative=raw
        await db.commit()
    v=await get(c,h)
    attack=next(x for x in v[p2.KEY]["hand"] if x["enabled"] and
                any(r["label"]=="Урон" and r.get("value",0)>0 for r in x["preview"]))
    old=v
    pair=await asyncio.gather(post(c,h,v,play_id(attack)),post(c,h,v,play_id(attack)))
    assert all(x.status_code==200 for x in pair)
    applied=[x.json() for x in pair if x.json()["commandApplied"]]
    assert len(applied)==1
    v=await get(c,h);assert v["status"]=="aftermath" and v["defeated"].count("bog_wraith")==1
    assert v[p2.RECEIPT]["result"]=="win" and p2.KEY not in v
    async with sessions() as db:
        ch=await db.get(Character,cid)
        assert ch.bestiary084["bog_wraith"]=={"encounters":1,"wins":1}
        assert ch.narrative[story.KEY]["loot"]["bog_wraith"]=="bog_oak"
    before=(await items_by_code(sessions,cid))["bog_oak"];assert before==0
    old=v
    v=await run(c,h,v,"home")
    assert (await items_by_code(sessions,cid))["bog_oak"]==1
    assert (await post(c,h,old,"home")).status_code==200
    assert (await items_by_code(sessions,cid))["bog_oak"]==1
    print("DIRECTED victory bridge", v[p2.RECEIPT])

def public_tactics(v):
    card=v[p2.KEY];legal=[x for x in card["hand"] if x["enabled"]]
    def val(c,key):return next((r.get("value",0) or 0 for r in c["preview"] if r["label"]==key),0)
    dodged=any("уходит" in x for x in card["conditions"])
    if card["intentCode"]=="heavy" and not dodged:
        duck=next((x for x in legal if x["code"]=="duck"),None)
        if duck:return play_id(duck)
    if card["intentCode"]!="brace" and not dodged and card["block"]<8:
        guards=[x for x in legal if x["code"]!="duck" and val(x,"Защита")>0]
        if guards:return play_id(max(guards,key=lambda x:val(x,"Защита")))
    attacks=[x for x in legal if val(x,"Урон")>0]
    if attacks:return play_id(max(attacks,key=lambda x:(val(x,"Урон"),-x.get("staminaCost",0))))
    breathe=[x for x in legal if x["code"]=="c454_101"]
    if breathe:return play_id(breathe[0])
    cycle=[x for x in legal if x["code"]!="duck"]
    if cycle:return play_id(max(cycle,key=lambda x:(val(x,"Защита"),-x.get("staminaCost",0))))
    # Observable telegraph and exact current health/guard/evade. Model's
    # conservative brink retreat, no seed inspection, no hidden hand.
    if not dodged and card["intentCode"]!="brace" and (
        (32 if card["intentCode"]=="heavy" else 16)-card["block"]>=card["health"]
    ):return "card_mire_retreat"
    return "card_mire_end"

async def test_v2_natural_signed_two_attempts_and_native_continuation(isolated,fresh_hut_per_test,monkeypatch):
    import json,os
    from pathlib import Path
    from sqlalchemy import text
    c,sessions=isolated
    results=[]
    for n in range(2):
        cid,h=await signed_fixture(c,sessions,monkeypatch,successor=True)
        v=await route(c,h)
        assert v[p2.KEY]["version"]==p2.VERSION2
        # Both release gates OFF after the start: pinned V2 must still drain.
        monkeypatch.setattr(settings,"enable_card714_mire_local",False)
        monkeypatch.setattr(settings,"enable_card714_mire_v2_local",False)
        old_reconnect=await get(c,h)
        assert old_reconnect[p2.KEY]==v[p2.KEY]
        initial_sparks=v["sparks153"]["sparks"]
        guarded=False;trace=[]
        for _ in range(120):
            if p2.KEY not in v:break
            old=v; act=public_tactics(v)
            v=await run(c,h,v,act);r=v[p2.RECEIPT]
            assert r["version"]==p2.VERSION2
            trace.append(r)
            if r.get("card")=="parry":
                guarded=True
                assert r["cost"]==0 and r["staminaAfter"]==r["staminaBefore"]
            if act=="card_mire_end":
                if r["result"]:assert r["staminaRecovered"]==0
                else:
                    cap=60
                    # Fixture plain cudgel, normal actor; cap matches actual
                    # legacy initial stamina recorded by first accepted fight.
                    # Native endurance supplement is 0..2 only on incoming.
                    max_native=20 if guarded and old[p2.KEY]["intentCode"]!="brace" else 18 if guarded else 5
                    assert 0<=r["staminaRecovered"]<=max_native
                    assert r["staminaAfter"]-r["staminaBefore"]==r["staminaRecovered"]
                    assert r["staminaAfter"]<=old[p2.KEY]["maxStamina"]
                    if old[p2.KEY]["stamina"]<old_reconnect[p2.KEY]["stamina"]-20 and guarded:
                        assert r["staminaRecovered"]>=18
                guarded=False
            if len(trace)==1:
                duplicate=await post(c,h,old,act)
                assert duplicate.status_code==200 and duplicate.json()["commandApplied"] is False
                assert duplicate.json()[p2.RECEIPT]==r
        if p2.KEY in v:
            v=await run(c,h,v,"card_mire_retreat");trace.append(v[p2.RECEIPT])
        end=v[p2.RECEIPT]["result"]
        assert v["status"] in ("aftermath","return")
        if end=="win":
            assert v["defeated"].count("bog_wraith")==1
            assert v["sparks153"]["sparks"]==initial_sparks
            async with sessions() as db:
                ch=await db.get(Character,cid)
                assert ch.bestiary084["bog_wraith"]=={"encounters":1,"wins":1}
                pay=(await db.execute(text("SELECT grant_key,amount FROM public.shron_fate201_grant WHERE character_id=:c AND (grant_key='203:enemy:bog_wraith' OR grant_key LIKE '203:repeat:enemy:%')"),{"c":cid})).all()
                assert len(pay)==2 and sum(x[1] for x in pay)==26,pay
                assert ch.narrative[story.KEY]["loot"]["bog_wraith"]=="bog_oak"
            assert (await items_by_code(sessions,cid))["bog_oak"]==0
            v=await run(c,h,v,"proceed")
            v=await run(c,h,v,"read_marks")
            assert "sluice_marks" in v["clues"]
            old=v;v=await run(c,h,v,"home")
            assert (await items_by_code(sessions,cid))["bog_oak"]==1
            retry=await post(c,h,old,"home")
            assert retry.status_code==200 and not retry.json()["commandApplied"]
            assert (await items_by_code(sessions,cid))["bog_oak"]==1
            async with sessions() as db:
                after=(await db.execute(text("SELECT grant_key,amount FROM public.shron_fate201_grant WHERE character_id=:c AND (grant_key='203:enemy:bog_wraith' OR grant_key LIKE '203:repeat:enemy:%')"),{"c":cid})).all()
                assert sorted(after)==sorted(pay)
        else:
            assert "bog_wraith" not in v["defeated"]
            assert (await items_by_code(sessions,cid))["bog_oak"]==0
        results.append({"attempt":n+1,"result":end,"trace":trace,"sparksAfter":v["sparks153"]["sparks"],"actualNaturalCombat":True})
    if os.getenv("SHRON_P2_OUT"):
        out=Path(os.environ["SHRON_P2_OUT"]);out.mkdir(parents=True,exist_ok=True)
        (out/"v2-natural.json").write_text(json.dumps(results,ensure_ascii=False,indent=2))
    print("V2 REAL",[(r["result"],len(r["trace"]),r["sparksAfter"]) for r in results])
    # Deliberately do not force a favorable seed or assert a predetermined win.
    assert len(results)==2

async def test_v2_runtime_paired_seed_diagnostics(isolated,fresh_hut_per_test,monkeypatch):
    import json,os
    from pathlib import Path
    c,sessions=isolated
    cid,h=await signed_fixture(c,sessions,monkeypatch,successor=True)
    v=await route(c,h);assert v[p2.KEY]["version"]==p2.VERSION2
    async with sessions() as db:
        ch=await db.get(Character,cid);legacy=deepcopy(ch.narrative[story.KEY]["battle"])
        rows=(await db.scalars(select(Item).where(Item.owner_char_id==cid,Item.equipped_slot=="MAIN_HAND"))).all()
        data=[simulate_card(ch,rows,legacy,seed,tactic,"v2_runtime") for seed in range(1,25) for tactic in (False,True)]
        # V2 fixed slot transform happens before RNG; show equal initial draw
        # indices to V1 without replacing a card in the dealt hand.
        for seed in (1,5,24):
            a=p2.make_state(ch,rows,seed,legacy)
            b=p2.make_state(ch,rows,seed,legacy,successor=True)
            assert a["hand"]==b["hand"] and a["draw"]==b["draw"] and a["discard"]==b["discard"]
    if os.getenv("SHRON_P2_OUT"):
        out=Path(os.environ["SHRON_P2_OUT"]);out.mkdir(parents=True,exist_ok=True)
        (out/"v2-runtime-paired.json").write_text(json.dumps(data,ensure_ascii=False,indent=2))
    print("V2 PAIRED",json.dumps(data,ensure_ascii=False))
    assert len(data)==48

async def test_v2_directed_zero_stamina_read_only_then_recovery(isolated,fresh_hut_per_test,monkeypatch):
    # Explicit fixture of exhausted actor, not a purported natural trip.
    c,sessions=isolated
    cid,h=await signed_fixture(c,sessions,monkeypatch,successor=True)
    v=await route(c,h);assert v[p2.KEY]["version"]==p2.VERSION2
    async with sessions() as db:
        ch=await db.get(Character,cid);raw=deepcopy(ch.narrative);s=raw[story.KEY]
        ch.stamina=0;s[p2.KEY]["stamina"]=0;s["battle"]["stamina"]=0
        ch.narrative=raw;await db.commit()
    v=await get(c,h)
    assert v[p2.KEY]["stamina"]==0 and v[p2.KEY]["canEnd"] and v[p2.KEY]["canRetreat"]
    assert v==await get(c,h)  # pure synchronization
    v=await run(c,h,v,"card_mire_end") # brace no damage
    assert v[p2.RECEIPT]["staminaRecovered"]==5 and v[p2.KEY]["stamina"]==5
    v=await run(c,h,v,"card_mire_retreat")
    assert v["status"]=="return"

async def test_v2_selected_supply_stays_classic(isolated,fresh_hut_per_test,monkeypatch):
    # V2 intentionally does not approximate Mire field_wrap's actual
    # native healing+covered effect by ambient healing. Selected supply
    # remains a real classic choice until its exact card contract passes.
    from app.models.game import ItemCategory
    c,sessions=isolated
    cid,h=await signed_fixture(c,sessions,monkeypatch,successor=True)
    async with sessions() as db:
        ch=await db.get(Character,cid)
        row=Item(owner_char_id=cid,hut_id=ch.hut_id,template_code="field_wrap",category=ItemCategory.CONSUMABLE,quantity=1)
        db.add(row);await db.flush();uid=str(row.id);await db.commit()
    v=await get(c,h)
    for act in ("investigate","follow","read_tracks","inspect_patrol","approach_bolotnik"):
        v=await run(c,h,v,act)
    v=await run(c,h,v,"fight",itemIds=[uid])
    assert p2.KEY not in v and v["combat"]["status"]=="active"
    assert any(x["id"]==uid and x["selected"]==1 for x in v["combat"]["supplies"])
