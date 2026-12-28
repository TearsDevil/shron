"""QA065 signed mobile map UI against disposable local PostgreSQL.
Directed already-trained synthetic residents; travel and choices are native.
No production connection, no forced random roll, no seeded active story.
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlencode, urlsplit
import asyncio,base64,hashlib,hmac,json,os,sys,time

from httpx import AsyncClient
from playwright.sync_api import sync_playwright
from sqlalchemy import select
from app.core.database import AsyncSessionLocal, engine
from app.core.game_data import game_data_manager
from app.models.game import Character,User,CharacterStatus
from app.domains.world import progression222 as progression
from tests.test_mire060 import make_hero

url,out,chrome,sizes=sys.argv[1:5]
baseline="--before" in sys.argv[5:]
out=Path(out);out.mkdir(parents=True,exist_ok=True)
assert urlsplit(url).hostname=="127.0.0.1" and engine.url.host=="127.0.0.1"
assert os.environ["APP_ENV"]=="development" and os.environ["BOT_TOKEN"]=="123456:LOCAL_TEST_BOT"
def sign(tg):
    q={'auth_date':str(int(time.time())),'user':json.dumps({'id':tg,'first_name':'Ива'},ensure_ascii=False,separators=(',',':'))}
    k=hmac.new(b'WebAppData',os.environ['BOT_TOKEN'].encode(),hashlib.sha256).digest()
    q['hash']=hmac.new(k,'\n'.join(f'{s}={v}' for s,v in sorted(q.items())).encode(),hashlib.sha256).hexdigest()
    return urlencode(q)
async def fixture(wide=False):
    await game_data_manager.reload(trigger='qa065')
    assert progression.configured()
    async with AsyncClient(base_url=url,trust_env=False) as api:
        hero,_=await make_hero(api,AsyncSessionLocal,roads=20 if wide else 1,arm=True,hp=100)
        async with AsyncSessionLocal() as db:
            char=await db.get(Character,hero)
            char.customization_completed=True
            char.status=CharacterStatus.IDLE;char.name='Ива'
            char.appearance={'preset':'preset_m_wanderer_0','customized':True}
            char.narrative={**char.narrative,**progression.new_narrative(),'firstEvening224':{'introSeen':True,'outingReturned':True}}
            if wide:char.narrative={**char.narrative,progression.KEY:{'v':1,'explored':[], 'admitted':list(progression.ORDER[:4])}}
            tg=await db.scalar(select(User.tg_id).join(Character).where(Character.id==hero))
            await db.commit()
    await engine.dispose()
    return sign(tg)
args=['--no-sandbox','--disable-dev-shm-usage','--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader','--ignore-gpu-blocklist','--disable-gpu-sandbox','--in-process-gpu','--disable-site-isolation-trials']
results=[]
with sync_playwright() as pw:
 cases=[(size,None) for size in sizes.split(',')]
 if not baseline:cases.extend([('390x844',mode) for mode in (1,3,2)])
 for i,(size,wide_mode) in enumerate(cases):
    w,h=map(int,size.split('x'));folder=out/(size if wide_mode is None else f'advanced-mode-{wide_mode}');folder.mkdir(exist_ok=True)
    with ThreadPoolExecutor(max_workers=1) as ex:init=ex.submit(lambda:asyncio.run(fixture(wide_mode is not None))).result()
    b=pw.chromium.launch(executable_path=chrome,args=args)
    ctx=b.new_context(viewport={'width':w,'height':h},is_mobile=True,has_touch=True,device_scale_factor=1)
    ctx.add_init_script('window.Telegram={WebApp:{initData:'+json.dumps(init)+',platform:"ios",isActive:true,ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){},onEvent(){},offEvent(){}}};')
    page=ctx.new_page();page.set_default_timeout(22000)
    net=ctx.new_cdp_session(page);net.send('Network.enable');net.send('Network.setBlockedURLs',{'urls':['https://*']})
    errors=[];assets=[];posts=[];frames=[];cdp=None;details={}
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.on('response',lambda r:assets.append([r.status,urlsplit(r.url).path]) if '/assets/' in r.url and r.status>=400 else None)
    page.on('response',lambda r:posts.append({'action':r.request.post_data_json.get('action'),'status':r.status})
            if r.request.method=='POST' and urlsplit(r.url).path=='/v030/command' else None)
    def shot(name):
        page.wait_for_timeout(180);page.screenshot(path=str(folder/(name+'.png')))
    def current():
        r=ctx.request.get(url+'/v030/snapshot',headers=headers)
        assert r.ok,r.text();return r.json()
    def native(loc,action,accepted=True):
        with page.expect_response(lambda r:r.request.method=='POST' and urlsplit(r.url).path=='/v030/command' and r.request.post_data_json.get('action')==action) as rr:
            loc.scroll_into_view_if_needed();loc.click()
        r=rr.value
        if accepted:assert r.ok,(action,r.status,r.text())
        else:assert r.ok or r.status==409,(action,r.status,r.text())
        return r
    def ui(action):
        choice=page.locator('button[data-travel094-action='+json.dumps(action)+']:visible:not([disabled])')
        obj=page.locator('button[data-explore225]:visible')
        choice.or_(obj).first.wait_for()
        if not choice.count() and obj.count():obj.first.click()
        return native(choice.first,action).json()
    def open_map():
        if page.locator('.return-dialog:visible').count():page.locator('.return-dialog').get_by_role('button',name='Закрыть',exact=True).click()
        page.locator('.home .map').first.click()
        m=page.locator('.world079:not([hidden])');m.wait_for()
        m.locator('[data-area="REG_045_BLACKWOODS"]').click()
        card=m.locator('[data-area-sheet="REG_045_BLACKWOODS"]');card.wait_for()
        return m,card
    def geometry(card):
        return card.evaluate("""e=>{
          const r=n=>n?.getBoundingClientRect();const c=r(e.querySelector('.world079__sheet-close')),t=r(e.querySelector('h3')),
          b=e.querySelector('.world093__brief'),br=r(b),foot=r(e.querySelector('.world093__sheet-actions')),head=r(e.querySelector('.world093__sheet-header'));
          const intersects=(a,b)=>a&&b&&a.x<b.right&&a.right>b.x&&a.y<b.bottom&&a.bottom>b.y;
          return {overlapCloseBody:!!intersects(c,br),overlapCloseTitle:!!intersects(c,t),overlapBodyFooter:!!intersects(br,foot),cardHeight:r(e).height,
          titleY:t.y,bodyY:br.y,headerBottom:head?.bottom??null,bodyHeight:br.height,bodyScroll:b.scrollHeight,
          screenHeight:innerHeight,overflow:document.documentElement.scrollWidth>innerWidth,
          actions:[...e.querySelectorAll('.world093__sheet-actions button,.world065__settings button')].map(n=>({name:n.innerText,rect:{x:r(n).x,y:r(n).y,right:r(n).right,bottom:r(n).bottom,h:r(n).height,w:r(n).width}})),
          artNaturalWidth:e.querySelector('.world079__sheet-art')?.naturalWidth??0}
        }""")
    try:
        login=ctx.request.post(url+'/auth/telegram',data={'init_data':init,'campaign_protocol':228});assert login.ok,login.text()
        headers={'Authorization':'Bearer '+login.json()['access_token']}
        page.goto(url,wait_until='domcontentloaded');page.locator('.home .map').wait_for()
        state=current();assert state['initialRoute224']==(wide_mode is None) and not state.get('edge')
        m,card=open_map()
        locations=m.locator('[data-world-location]').evaluate_all("es=>es.map(e=>e.dataset.worldLocation)")
        if wide_mode is None:assert sorted(locations)==['REG_045_BLACKWOODS','shelter']
        else:assert 'REG_045_ROTTEN_MIRE' in locations and 'REG_045_BLACKWOODS' in locations
        page.wait_for_function("document.querySelector('.world079__sheet-art')?.naturalWidth>0")
        if baseline:
            shot('01-before-default')
            card.locator('[data-map-action=details]').click()
            card.locator('.world093__brief').evaluate("e=>e.scrollTop=e.scrollHeight")
            shot('02-before-expanded');details['geometry']=geometry(card)
            assert 'Сюжетная экспедиция' in card.inner_text()
            continue
        if w==390 and wide_mode is None:
            cdp=ctx.new_cdp_session(page);f=folder/'frames';f.mkdir(exist_ok=True)
            def frame(q):
                (f/f'{len(frames):06}.jpg').write_bytes(base64.b64decode(q['data']));frames.append(q['metadata'].get('timestamp',0))
                try:cdp.send('Page.screencastFrameAck',{'sessionId':q['sessionId']})
                except Exception:pass
            cdp.on('Page.screencastFrame',frame);cdp.send('Page.startScreencast',{'format':'jpeg','quality':82,'maxWidth':390,'maxHeight':844,'everyNthFrame':3})
        text=card.inner_text()
        assert not any(x in text for x in ('Сюжетная экспедиция','решений','Средний поход','Длительный поход'))
        assert card.locator('[data-map-action=depart-road]').inner_text()=='Отправиться в путь'
        assert card.locator('[data-map-action=depart-gather224]').inner_text()=='Собрать припасы'
        assert card.locator('[data-road-duration065]').count()==0
        details['default']=geometry(card);shot('01-after-default')
        # Scrolling details no longer brings the close control over the copy.
        card.locator('[data-map-action=details]').click();card.locator('.world093__brief').evaluate("e=>e.scrollTop=e.scrollHeight");shot('02-after-expanded');details['expanded']=geometry(card)
        card.locator('[data-map-action=details]').click()
        card.locator('[data-map-action=duration065]').click();shot('03-duration');details['duration']=geometry(card)
        assert card.locator('[data-road-duration065]').evaluate_all("es=>es.map(e=>Number(e.dataset.roadDuration065))")==[0,1,3,2]
        assert len(posts)==0,'duration/options must not issue any command'
        for g in details.values():
            assert not (g['overflow'] or g['overlapCloseBody'] or g['overlapCloseTitle'] or g['overlapBodyFooter']),g
            assert g['artNaturalWidth']>0
            assert all(a['rect']['h']>=44 and a['rect']['x']>=0 and a['rect']['right']<=w+1 and a['rect']['bottom']<=h+1 for a in g['actions']),g
        mode=wide_mode if wide_mode is not None else {320:0,390:1,402:3,430:2}[w]
        if mode:
            card.locator(f'[data-road-duration065="{mode}"]').click()
            assert card.locator('[data-road-duration065]').count()==0
        else:card.locator('[data-map-action=duration065]').click()
        old=current();response=native(card.locator('[data-map-action=depart-road]'),f'depart:road:0:{mode}',accepted=False)
        details['selectedMode']=mode;details['admission']=response.status
        if wide_mode is not None:assert response.ok,response.text()
        if not response.ok:
            # Capacity is the existing server's rule; never bypass it or mint
            # an adventure. A nearer trip must remain selectable.
            v=current();assert v['revision']==old['revision'] and not v.get('edge'),v
            assert 'Мало открытых троп' in response.text(),response.text()
            notice=card.locator('[data-road-rejected065]')
            notice.wait_for();assert 'Мало открытых троп' in notice.inner_text()
            shot('03b-capacity-notice')
            details['rejectedText']=notice.inner_text()
            card.locator('[data-map-action=duration065]').click()
            card.locator('[data-road-duration065="0"]').click()
            response=native(card.locator('[data-map-action=depart-road]'),'depart:road:0:0')
        v=response.json();assert v['edge']['regionId']=='REG_045_BLACKWOODS' and not v['edge'].get('adventure164') and not v['edge'].get('adventureOffer164')
        page.locator('[data-travel094-action="path:0"]:visible').wait_for()
        if w==390:shot('04-native-road')
        # Re-entry persists existing admitted route, not a fabricated selected story.
        page.reload(wait_until='domcontentloaded');page.locator('[data-travel094-action="path:0"]:visible').wait_for()
        assert current()['revision']==v['revision']
        if wide_mode==1:
            # The progression system, not a format label, surfaces the mandatory
            # local tale after a real ordinary encounter in the chosen region.
            for _ in range(15):
                e=v['edge']
                if e.get('adventureOffer164'):break
                if e.get('enemy',0):v=ui('strike')
                elif e.get('event'):
                    options=[c for c in e['event']['choices'] if not c.get('unavailable') and c.get('stamina_cost',0)<=e.get('energy',100) and all(e.get('stock',{}).get(k,0)>=qty for k,qty in c.get('supplies',{}).items())]
                    assert options,e
                    v=ui(min(options,key=lambda c:c.get('stamina_cost',0))['id'])
                else:v=ui(e['paths'][0]['id'])
            offer=v['edge']['adventureOffer164'];assert offer['id'] in ('side164:open:ADV_164_05_LAST_FIRE','side164:open:ADV_164_11_AXE'),offer
            details['mandatoryOffer']=offer['id'];shot('05-mandatory-local-story')
        ui('home');page.locator('.home .map').wait_for()
        if wide_mode is not None:
            details['acceptedAdvancedRoute']=True
            assert not errors and not assets,(errors,assets)
            continue
        m,card=open_map()
        assert 'Ближняя тропа' in card.locator('[data-map-action=duration065]').inner_text()
        v=native(card.locator('[data-map-action=depart-gather224]'),'depart:overgrown_edge').json()
        assert not v['edge'].get('adventureOffer164') and not v['edge'].get('adventure164')
        if w==390:
            # Native short-resource decision before natural story cues.
            for n in range(5):
                e=v.get('edge') or {}
                if e.get('adventureOffer164'):break
                if e.get('event'):
                    options=[c for c in e['event']['choices'] if not c.get('unavailable') and all(e.get('stock',{}).get(k,0)>=qty for k,qty in c.get('supplies',{}).items())]
                    assert options
                    v=ui(min(options,key=lambda c:c.get('stamina_cost',0))['id'])
                    receipt=v['edge']['decisionResult163'];assert receipt['text'] and receipt['text']!=receipt.get('choice')
                else:v=ui('explore')
            offer=v['edge']['adventureOffer164'];details['naturalOffer']=offer['id'];shot('05-natural-offer')
            v=ui(offer['id']);assert v['edge']['adventure164']
            offered=v['edge']['adventure164'];shot('06-discovered-story')
            page.reload(wait_until='domcontentloaded');page.locator('[data-adventure164-stage]').wait_for();assert current()['edge']['adventure164']==offered
            details['naturalResumeStage']=offered['stage']
            page.wait_for_timeout(1000)
        else:
            page.locator('[data-travel094-action="explore"]:visible').wait_for();shot('04-native-gather');ui('home')
        assert not errors and not assets,(errors,assets)
    except BaseException as exc:
        (folder/'error.txt').write_text(str(exc)+'\n'+page.locator('body').inner_text()[:4000]);page.screenshot(path=str(folder/'last.png'));raise
    finally:
        if cdp:
            try:cdp.send('Page.stopScreencast')
            except Exception:pass
        results.append(dict(size=size,baseline=baseline,advancedMode=wide_mode,checks=details,commands=posts,jsErrors=errors,assetErrors=assets,frames=frames))
        (out/'results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2));b.close()
    if not baseline:print(size,details['selectedMode'],details['admission'],details.get('naturalOffer'),flush=True)
