"""Directed native browser+PG proof, not physical Telegram or natural campaign."""
import json,os
from copy import deepcopy
from pathlib import Path
from urllib.parse import urlsplit
import pytest
from app.core.config import settings
from app.core.game_data import game_data_manager
from app.domains.world import expedition
from app.domains.combat import release560,road431,gear631,gear663,cards483,cards439
from app.models.game import Character,Item,ItemCategory,ItemRarity
from .test_package5_integration import test_client,fresh_hut_per_test
from .test_mire060 import make_hero,game_view,ok,command
from .test_buffy246_browser import open_browser,page_for,start_server,signed_fixture

def effect(row,label):
    return next((r.get('value',0) or 0 for r in row.get('preview',[]) if r['label']==label),0)

async def prepare(client,sessions,monkeypatch):
    for name,val in [('app_env','development'),('bot_token','123456:TEST_BOT_TOKEN'),('secret_key','synthetic-711-browser-signed-only-secret'),('enable_card560_ambient',True),('enable_card663_release',True),('enable_card702_retained',True),('enable_card711_spiked_club',True),('five_sparks153_enabled',True),('enable_fate201',True)]:
        monkeypatch.setattr(settings,name,val)
    cid,headers=await make_hero(client,sessions,roads=8,hp=65)
    signed=await signed_fixture(sessions,cid)
    async with sessions() as db:
        ch=await db.get(Character,cid)
        cfg=game_data_manager.current
        recipe=cfg.recipes_riddles.recipes['spiked_club']
        perk=cfg.get_perk('splinter_bite')
        # Exact already-crafted worn item contract, starting condition 1;
        # prior test proves real craft produces these canonical fields.
        # No fixture changes after admission.
        club=Item(owner_char_id=cid,hut_id=ch.hut_id,category=ItemCategory.WEAPON,template_code='spiked_club',equipped_slot='MAIN_HAND',rarity=ItemRarity.COMMON,quality_score=50,durability=1,max_durability=recipe.base_durability,quantity=1,genetics={'materials':['dry_branch','rawhide_strap','forged_spike'],'stats':dict(recipe.base_stats),'perks':[{'code':'splinter_bite','modifiers':dict(perk.modifiers)}]})
        wrap=Item(owner_char_id=cid,hut_id=ch.hut_id,category=ItemCategory.CONSUMABLE,template_code='field_wrap',quantity=1,genetics={'stats':{'heal':9}})
        db.add_all([club,wrap]);await db.flush();uid=club.id;wid=wrap.id
        assert gear631.quote(club,extension711=True)
        # Reproducible directed draw, no modification to any deck or combat state.
        # Find a first hand containing the requested two real roles: exact heal
        # and a one-cost short blunt attack; require the strike/brace opening.
        spec=release560.SPECS['REG_045_BLACKWOODS']
        seed=next(s for s in range(1,1000) if (
            (b:=cards483.start(ch,[club,wrap],s,size=24,retain=False,enemy=spec[0],enemy_hp=10,enemy_rules=spec[4],road=True,magic=False,hand_rules=cards439.HAND702))['intent'] in ('strike','brace') and {'band','c454_001'}<= {b['cards'][k] for k in b['hand']}) )
        await db.commit()
    monkeypatch.setattr(expedition.saga,'offer',lambda *a,**kw:[])
    monkeypatch.setattr(expedition.progression222,'trace_event',lambda *a,**kw:None)
    # Signed production-profile auth, isolated DB and secret only.
    monkeypatch.setattr(settings,'app_env','production')
    login=await client.post('/auth/telegram',json={'init_data':signed})
    assert login.status_code==200,login.text
    headers={'Authorization':'Bearer '+login.json()['access_token']}
    v=await ok(client,headers,await game_view(client,headers),'depart:road:0:0')
    # Directed pre-ambush stamina fixture: exactly pay heal2 and hit1.
    async with sessions() as db:
        ch=await db.get(Character,cid)
        ch.stamina=expedition.step_cost(ch.narrative['edge'],ch)+3
        await db.commit()
    monkeypatch.setattr(expedition.random,'random',lambda:0)
    monkeypatch.setattr(road431.secrets,'randbits',lambda n:seed)
    v=await ok(client,headers,await game_view(client,headers),'path:0')
    c=v['edge']['card431']
    assert len(c['hand'])==5 and c['stamina']==3
    assert c['nativeAdapterVersion']==gear663.VERSION711
    assert c['weaponCondition']==1
    assert next(x for x in c['hand'] if x['code']=='band')['enabled']
    assert next(x for x in c['hand'] if x['code']=='c454_001')['enabled']
    return cid,uid,wid,headers,signed,v,seed

@pytest.mark.asyncio
@pytest.mark.parametrize('width,height,scale',[(320,420,200),(390,844,100)])
async def test_club_zero_stamina_break_and_heal_ui(test_client,fresh_hut_per_test,monkeypatch,width,height,scale):
    if not os.getenv('SHRON711_CHROME') or not os.getenv('SHRON711_UI_OUT'):
        pytest.skip('isolated signed Chromium required')
    assert urlsplit(os.environ['SHRON_TEST_DATABASE_URL']).hostname=='127.0.0.1'
    from playwright.async_api import async_playwright
    client,sessions=test_client
    cid,uid,wid,headers,signed,v,seed=await prepare(client,sessions,monkeypatch)
    c=v['edge']['card431']
    proof={'seed':seed,'physicalTelegram':False,'initial':c,'steps':[]}
    out=Path(os.environ['SHRON711_UI_OUT']);out.mkdir(parents=True,exist_ok=True)
    tag=f'{width}x{height}-{scale}'
    port=18873
    server,run=await start_server(port)
    try:
        async with async_playwright() as pw:
            browser=await open_browser(pw,os.environ['SHRON711_CHROME'])
            ctx,page=await page_for(browser,f'http://127.0.0.1:{port}',width,height,signed)
            errors=[];writes=[]
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.on('request',lambda r:writes.append(r.post_data_json) if r.method=='POST' and urlsplit(r.url).path=='/v030/command' else None)
            await page.goto(f'http://127.0.0.1:{port}',wait_until='domcontentloaded')
            await page.evaluate("(n)=>document.documentElement.style.setProperty('font-size',n+'%','important')",scale)
            shell=page.get_by_role('dialog',name='Схватка в пути');await shell.wait_for()
            async def geometry():
                assert await page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
                for name in ('Конец хода','Отступить','Сверить бой'):
                    button=shell.get_by_role('button',name=name)
                    rect=await button.bounding_box()
                    assert rect and rect['x']>=-1 and rect['x']+rect['width']<=width+1 and rect['y']>=0 and rect['y']+rect['height']<=height+1,rect
                    assert await button.is_enabled()
            async def capture(label):
                await geometry();await page.screenshot(path=str(out/f'{tag}-{label}.png'))
            async def select_card(row):
                button=shell.locator('.card405-hand button').nth(next(i for i,r in enumerate(c['hand']) if r['id']==row['id']))
                await button.scroll_into_view_if_needed();await button.click()
                button=shell.get_by_role('button',name='Сыграть карту')
                await button.wait_for();assert await button.is_enabled()
                return button
            async def clicked(button,action):
                nonlocal v,c
                old=v
                async with page.expect_response(lambda r:r.request.method=='POST' and urlsplit(r.url).path=='/v030/command' and r.request.post_data_json['action']==action) as pending:
                    await button.click()
                response=await pending.value;assert response.ok,await response.text()
                v=await response.json();assert v['revision']==old['revision']+1
                c=(v.get('edge') or {}).get('card431')
                proof['steps'].append({'action':action,'revision':v['revision'],'battle':c})
            await capture('initial')
            # Exact existing item sprite and approved attack category, no
            # plain-cudgel action art on a different physical source.
            short_index=next(i for i,row in enumerate(c['hand']) if row['code']=='c454_001')
            short_card=shell.locator('.card405-hand button').nth(short_index)
            item=short_card.locator('img[src*="/041/spiked_club.webp"]')
            await item.scroll_into_view_if_needed();await item.wait_for()
            for _ in range(20):
                if await item.evaluate('img=>img.complete&&img.naturalWidth===128'): break
                await page.wait_for_timeout(50)
            assert await item.evaluate('img=>img.complete&&img.naturalWidth===128')
            assert await short_card.locator('.card497-noart').count()==0
            symbol=short_card.locator('[data-category711=attack] img')
            await symbol.scroll_into_view_if_needed()
            await symbol.wait_for()
            for _ in range(20):
                if await symbol.evaluate('img=>img.complete&&img.naturalWidth>0'): break
                await page.wait_for_timeout(50)
            assert await symbol.evaluate('img=>img.complete&&img.naturalWidth>0')
            assert not await short_card.locator('img[src*="/card097/c454_001.webp"]').count()
            proof['clubArt']='existing exact 041 spiked_club item sprite + approved ART709 attack category; no wrong cudgel image'
            supply=next(x for x in c['hand'] if x['code']=='band')
            oldhp=c['health'];oldrev=v['revision']
            # Deliberately lose the committed treatment response, then sync.
            # DB row and revision prove exactly one treatment, not merely UI.
            await page.route('**/v030/command',_lost)
            await (await select_card(supply)).click()
            await page.wait_for_timeout(850)
            await page.unroute('**/v030/command')
            v=await game_view(client,headers)
            c=v['edge']['card431']
            assert v['revision']==oldrev+1 and c['health']==oldhp+9 and c['stamina']==1 and c['slotsRemaining']==2
            async with sessions() as db:
                ch=await db.get(Character,cid);receipt=deepcopy(ch.narrative['card456Receipt'])
                assert await db.get(Item,wid) is None and receipt['sourceUUID']==str(wid) and receipt['debits']['wraps']==1
                proof['healReceipt']=receipt
            await page.reload(wait_until='domcontentloaded');await shell.wait_for()
            await page.evaluate("(n)=>document.documentElement.style.setProperty('font-size',n+'%','important')",scale)
            await page.wait_for_timeout(350)
            assert not await page.locator('[data-card-feedback708],[data-heal687],[data-card-play708]').count()
            assert (await game_view(client,headers))['revision']==v['revision']
            await capture('heal-recovered')
            short=next(x for x in c['hand'] if x['code']=='c454_001')
            dmg=effect(short,'Урон')
            oldenemy=c['enemyHealth']
            assert 0<dmg<oldenemy,(dmg,oldenemy,c)
            await clicked(await select_card(short),'card431:play:'+short['id'])
            assert c and c['enemyHealth']==oldenemy-dmg and c['stamina']==0 and c['weaponCondition']==0 and c['slotsRemaining']==1
            async with sessions() as db:
                ch=await db.get(Character,cid);receipt=deepcopy(ch.narrative['card456Receipt'])
                club=await db.get(Item,uid)
                assert club and club.durability==0 and club.equipped_slot=='MAIN_HAND'
                assert receipt['sourceUUID']==str(uid) and receipt['debits']['weaponWear']==1
                pin=ch.narrative['edge'][road431.KEY]
                assert release560.valid(pin)
                # All former weapon role cards now bare-hand, never armed.
                battle=pin['battle'];a=battle['six439']
                assert all(code=='jab' for code,role in zip(battle['cards'],a['roles']) if role=='weapon')
                proof['breakReceipt']=receipt
            await capture('broken-zero')
            await clicked(shell.get_by_role('button',name='Конец хода'),'card431:end')
            assert c and c['stamina']==0 and c['weaponCondition']==0
            await capture('zero-end')
            await clicked(shell.get_by_role('button',name='Отступить'),'card431:retreat')
            assert not c
            await page.wait_for_timeout(350)
            async with sessions() as db:
                club=await db.get(Item,uid);assert club and club.durability==0
                assert await db.get(Item,wid) is None
            assert len(writes)==4,writes
            assert not errors,errors
            proof['writes']=writes;proof['errors']=errors
            (out/f'{tag}.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2))
            await ctx.close();await browser.close()
    finally:
        server.should_exit=True;await run
        from app.core.database import engine
        await engine.dispose()

async def _lost(route):
    await route.fetch();await route.abort()
