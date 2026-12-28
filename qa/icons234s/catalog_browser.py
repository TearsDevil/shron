"""Isolated render audit of the *actual* Goods and GameItemTile components.
No server, user save, external network, or pretend gameplay. Fixture HTML/JSX is
written only to a temporary untracked filename in frontend and removed.
Usage: python qa/icons234s/catalog_browser.py <chromium> <output-directory>
"""
import json,os,subprocess,sys,time,urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2];FRONTEND=ROOT/'frontend';OUT=Path(sys.argv[2]);OUT.mkdir(parents=True,exist_ok=True)
def data(name):return json.loads((ROOT/'game_data'/f'{name}.json').read_text())
rows={}
def row(code,name=None,category=None,variant=None):rows[code]={'code':code,'name':name or code,'category':category,'variant':variant}
for code,r in data('materials_genes')['materials'].items():row(code,r['name'],'RESOURCE')
for code,r in data('recipes_riddles')['recipes'].items():row(code,r['name'],r['category'])
for code,r in data('recipes_riddles')['riddles'].items():row(code,r['title'],'RIDDLE')
for e in data('equipment160')['items']:row(e['id'],e['name'],rows[e['base']]['category'],e['id'])
for f in ('drops','monsters_bosses'):
 def visit(v):
  if isinstance(v,dict):
   code=v.get('template_code');
   if code and code not in rows:row(code,v.get('name'),v.get('category'))
   for x in v.values():visit(x)
  elif isinstance(v,list):
   for x in v:visit(x)
 visit(data(f))
for code,name,cat in [
 ('mire_gatekeeper_sign','Знак смотрителя гати','QUEST'),('ridge_cracked_clapper','Расколотое било','QUEST'),
 ('ridge_slate','Сланцевая пластина','RESOURCE'),('ridge_watch_felt','Войлок дозорных','RESOURCE'),('ridge_bell_bronze','Звонарная бронза','RESOURCE'),
 ('ridge_wind_cloak','Ветровая накидка','ARMOR'),('ridge_signal_mallet','Сигнальный молоточек','TOOL'),('ridge_trail_marker','Путевая метка','TOOL'),
 ('209_last_bank_oar','Весло последнего берега','WEAPON'),('213_scribe_quill','Перо вычеркнутых имён','QUEST'),
 *[(f'hunt_trophy_{code}',name,'HUNT_TROPHY') for code,name in [('wolf_pelt','Шкура крутового волка'),('leech_gland','Железа Пиявочника'),('bell_raven_feather','Перо колокольного ворона'),('hunter_bone_hook','Костяной крюк ловчего'),('mavka_wreath','Увядший венок Мавки'),('guard_shard','Осколок межевого сторожа'),('marsh_light','Болотный огонёк'),('frost_heart','Ледяное сердце'),('watch_badge','Сломанный знак дозора')]]
]:row(code,name,cat)
# Source fixture is synthetic client component only. Every DTO has explicit art_code=template_code.
jsx=FRONTEND/'qa-icons234s-fixture.tsx';html=FRONTEND/'qa-icons234s-fixture.html';assert not jsx.exists() and not html.exists()
jsx.write_text('''import React,{useState} from 'react';import {createRoot} from 'react-dom/client';
import {Goods} from './src/ui/Artwork';import {HuntTrophyMark} from './src/ui/HuntTrophy088';import {GameItemTile} from './src/ui/GameUi096';import './src/styles/living.css';import './src/styles/survival.css';import './src/styles/physical.css';import './src/ui/rarity160.css';
const items='''+json.dumps(list(rows.values()),ensure_ascii=False)+''';
const variantFixtures='''+json.dumps([r for r in data('equipment160')['items'] if r['id'].startswith('160_night_')],ensure_ascii=False)+''';
function Audit(){const [selected,setSelected]=useState('');return <main className="tma-shell"><div className="oak-modal"><div className="pack-grid" style={{maxHeight:'none',overflow:'visible'}}>{items.map(it=><GameItemTile key={it.code} className="pack-tile" art={<Goods {...it} artCode={it.code} rarity="COMMON"/>} count={1} aria-label={it.name} onClick={()=>setSelected(it.name)}/>)}</div><p data-selected-name>{selected}</p><section data-variant-fixtures>{variantFixtures.map(v=><article key={v.id} data-proof-variant={v.id}><Goods code={v.base} artCode={v.base} variant={v.id} name={v.name} rarity="RARE"/></article>)}</section><article data-proof-trophy><HuntTrophyMark code="hunt_trophy_marsh_light" name="Болотный огонёк"/></article></div></main>}createRoot(document.getElementById('root')!).render(<Audit/>);''')
html.write_text('<!doctype html><html lang="ru"><meta name="viewport" content="width=device-width,initial-scale=1"><div id="root"></div><script type="module" src="/qa-icons234s-fixture.tsx"></script></html>')
port=18453;url=f'http://127.0.0.1:{port}';env={**os.environ,'VITE_SHRON217_PRIVATE_ART':'1','VITE_SHRON_HUNT088_ART':'1','VITE_RIDGE078_PRIVATE_ICONS':'1'}
with (OUT/'catalog-vite.log').open('w') as log:
 server=subprocess.Popen([str(FRONTEND/'node_modules/.bin/vite'),'--host','127.0.0.1','--port',str(port),'--strictPort'],cwd=FRONTEND,env=env,stdout=log,stderr=log)
 try:
  for _ in range(100):
   if server.poll() is not None:raise RuntimeError('Vite exited')
   try:
    if urllib.request.urlopen(url+'/qa-icons234s-fixture.html',timeout=.5).status==200:break
   except OSError:time.sleep(.2)
  else:raise RuntimeError('Vite not ready')
  with sync_playwright() as pw:
   b=pw.chromium.launch(executable_path=sys.argv[1],args=['--no-sandbox','--disable-dev-shm-usage','--enable-unsafe-swiftshader','--use-angle=swiftshader','--disable-gpu-sandbox']);ctx=b.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True);ctx.route('**/*',lambda r:r.continue_() if r.request.url.startswith(url+'/') else r.abort())
   page=ctx.new_page();errors=[];bad=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('response',lambda r:bad.append([r.status,r.url]) if r.status>=400 else None);page.goto(url+'/qa-icons234s-fixture.html');tiles=page.locator('.pack-grid [data-goods-code]');tiles.first.wait_for();assert tiles.count()==len(rows)
   for im in page.locator('.goods .socket img').all():im.evaluate('i=>i.decode()')
   report=tiles.evaluate_all('els=>els.map(e=>({code:e.dataset.goodsCode,title:e.title,kind:e.dataset.goodsArt,src:e.querySelector(".socket img").currentSrc.replace(location.origin,""),loaded:e.querySelector(".socket img").naturalWidth>0}))')
   assert all(r['loaded'] for r in report);assert not bad and not errors,(bad,errors)
   missing=[r['code'] for r in report if r['kind']=="category"];assert missing==['213_scribe_quill'],missing
   extra={};
   if env.get('VITE_SHRON234T_PRIVATE_ART')=='1':
    manifest=json.loads((ROOT/'qa/night234t/manifest.json').read_text());exact={x['id'] for x in manifest['files']}
    seen={r['code'] for r in report if '/assets/night234t/' in r['src']}
    assert seen==exact and all(r['src'].endswith('/assets/night234t/'+r['code']+'.webp') for r in report if r['code'] in exact),(seen,exact)
    # Actual instance DTO carries ordinary template + separate variant ID.
    extra['baseVariantPaths']=page.locator('[data-proof-variant]').evaluate_all('els=>Object.fromEntries(els.map(e=>[e.dataset.proofVariant,e.querySelector(".goods .socket img").currentSrc.replace(location.origin,"")]))')
    assert len(extra['baseVariantPaths'])==6 and all(src.endswith('/assets/night234t/'+id+'.webp') for id,src in extra['baseVariantPaths'].items())
    trophy=page.locator('[data-proof-trophy] .hunt088-trophy-mark img').first
    trophy.scroll_into_view_if_needed();trophy.evaluate('i=>i.decode()')
    extra['trophyPath']=trophy.evaluate('i=>i.currentSrc.replace(location.origin,"")')
    assert extra['trophyPath'].endswith('/assets/night234t/hunt_trophy_marsh_light.webp')


   pin=page.locator('button:has([data-goods-code="watch_black_pin"])');pin.click();assert page.locator('[data-selected-name]').inner_text()=='Чёрная закалённая шпилька'
   (OUT/'catalog-audit.json').write_text(json.dumps({'mode':'isolated components, synthetic DTOs, not a gameplay session','checked':len(report),'categoryOnly':missing,'errors':errors,'badResponses':bad,'assets':report,**extra},ensure_ascii=False,indent=2))
   print(len(report),'configured article icons rendered; only disabled experimental quill uses category contour')
   b.close()
 finally:
  server.terminate();server.wait(timeout=5);jsx.unlink();html.unlink()
