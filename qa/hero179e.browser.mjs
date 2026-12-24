/** Signed native fitting room: no mocked snapshot/actions, no battle. */
import assert from 'node:assert/strict';
import {createHmac,randomInt} from 'node:crypto';
import {execFileSync} from 'node:child_process';
import {mkdirSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {chromium,request} from 'playwright-core';
const port=Number(process.env.SHRON_UI096_PORT||58482),origin='http://127.0.0.1:'+port,bot='123456:LOCAL_TEST_BOT';
const db=new URL(process.env.DATABASE_URL);assert.equal(db.hostname,'127.0.0.1');assert.equal(db.pathname,'/shron_mire063_ridge067');assert.equal(db.search,'');assert.equal(process.env.BOT_TOKEN,bot);assert.equal(process.env.APP_ENV,'development');
const folder=process.env.SHR179E_PROOF||'/tmp/shr179e-proof',heights={320:568,375:812,390:844,402:874,430:932};mkdirSync(folder,{recursive:true});
const api=await request.newContext({baseURL:origin}),browser=await chromium.launch({executablePath:process.env.CHROME||'/usr/bin/chromium',args:['--no-sandbox','--disable-dev-shm-usage','--use-gl=angle','--use-angle=swiftshader']});const contexts=[],results=[];
const codes={knotted_cudgel:'Суковатая дубина',hunter_spear:'Копьё межи',hide_coat:'Куртка ходока',bark_buckler:'Окованный щиток',bast_lapti:'Крепкие онучи и лапти',marsh_boots:'Болотные сапоги',ridge_wind_cloak:'Ветровая накидка',whetstone_strap:'Точильный ремень с костью',rawhide_satchel:'Укреплённая перемётная сума'};
const snapshotKey=s=>JSON.stringify(s.me.inventory.map(x=>[x.id,x.template_code,x.quantity,x.durability,x.max_durability,x.rarity,x.quality_score,x.equipped_slot,x.genetics]).sort());
async function client(preset,width,record=false){
 const tg=1795000000+randomInt(1,900000),init=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:tg,first_name:'Выживший'})});
 init.set('hash',createHmac('sha256',createHmac('sha256','WebAppData').update(bot).digest()).update([...init].sort().map(([k,v])=>k+'='+v).join('\n')).digest('hex'));
 const response=await api.post('/auth/telegram',{data:{init_data:init.toString()}});assert.ok(response.ok(),await response.text());const {snapshot,access_token}=await response.json();
 execFileSync('python',['qa/hero179e_seed.py',snapshot.me.id,String(tg),preset],{stdio:'pipe'});
 const headers={Authorization:'Bearer '+access_token},get=async()=>{const r=await api.get('/hut/snapshot',{headers});assert.ok(r.ok(),await r.text());return r.json()};
 const ctx=await browser.newContext({viewport:{width,height:heights[width]},isMobile:true,hasTouch:true,deviceScaleFactor:1,reducedMotion:'no-preference'});contexts.push(ctx);
 await ctx.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.fulfill({body:''}));
 await ctx.addInitScript(data=>{
  const handlers=new Map(),sockets=[];const Native=window.WebSocket;
  window.WebSocket=class extends Native{constructor(...args){super(...args);if(new URL(args[0],location.href).pathname.startsWith('/ws/hut/'))sockets.push(this)}};
  const bridge={initData:data,platform:'ios',isActive:true,ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){},onEvent(n,f){if(!handlers.has(n))handlers.set(n,new Set());handlers.get(n).add(f)},offEvent(n,f){handlers.get(n)?.delete(f)}};
  Object.defineProperty(window,'Telegram',{configurable:true,get:()=>({WebApp:bridge}),set(){}});
  let clears=0,created=0,closed=0;const nativeClear=CanvasRenderingContext2D.prototype.clearRect,create=window.createImageBitmap,close=ImageBitmap.prototype.close;
  CanvasRenderingContext2D.prototype.clearRect=function(...args){if(this.canvas.matches?.('.hero179d-canvas'))clears++;return Reflect.apply(nativeClear,this,args)};
  window.createImageBitmap=async(...args)=>{const b=await create(...args);created++;return b};ImageBitmap.prototype.close=function(){closed++;return close.call(this)};
  window.__wardrobeProof={emit(n){bridge.isActive=n!=='deactivated';for(const f of handlers.get(n)??[])f()},metrics:()=>({clears,created,closed,listeners:[...handlers.values()].reduce((s,x)=>s+x.size,0),sockets:sockets.filter(x=>x.readyState===1).length,canvas:document.querySelectorAll('.hero179d-canvas').length})};
  window.addEventListener('DOMContentLoaded',()=>{let s=document.documentElement.style;s.setProperty('--tg-safe-area-inset-top','32px');s.setProperty('--tg-content-safe-area-inset-top','12px');s.setProperty('--tg-content-safe-area-inset-bottom','21px')});
 },init.toString());
 const page=await ctx.newPage();page.setDefaultTimeout(15000);if(record){const cdp=await ctx.newCDPSession(page);let n=0;const frames=join(folder,'frames');mkdirSync(frames,{recursive:true});cdp.on('Page.screencastFrame',frame=>{writeFileSync(join(frames,String(n++).padStart(6,'0')+'.jpg'),Buffer.from(frame.data,'base64'));cdp.send('Page.screencastFrameAck',{sessionId:frame.sessionId}).catch(()=>{})});await cdp.send('Page.startScreencast',{format:'jpeg',quality:80,everyNthFrame:3})}const errors=[],assetErrors=[],urls=[],posts=[];page.on('pageerror',err=>errors.push(err.message));page.on('request',r=>{if(new URL(r.url()).origin===origin){urls.push(r.url());if(r.method()==='POST')posts.push(new URL(r.url()).pathname)}});page.on('response',r=>{if(new URL(r.url()).origin===origin&&r.status()>=400&&(/\.(webp|png|jpg|json)(?:\?|$)/i.test(r.url())||r.status()>=500))assetErrors.push([r.status(),r.url()])});
 await page.goto(origin,{waitUntil:'domcontentloaded'});await page.locator('.home .bag').waitFor();
 const dialog=page.getByRole('dialog',{name:'Сумка и снаряжение'}),rig=dialog.locator('[data-hero-render="skeletal179d"]'),selection=dialog.locator('[data-wardrobe-preview]');
 const open=async()=>{let st=performance.now();await page.locator('.home .bag').click();await dialog.getByRole('button',{name:'Снаряжение',exact:true}).click();await dialog.locator('.kit').waitFor();return performance.now()-st};
 const closeModal=async()=>{await dialog.getByRole('button',{name:'Закрыть',exact:true}).click();await dialog.waitFor({state:'detached'})};
 const snap=async name=>{await page.waitForTimeout(200);await page.screenshot({path:join(folder,preset+'-'+name+'.png')})};
 const select=async code=>{const all=dialog.getByRole('button',{name:'Все вещи',exact:true});if(await all.count())await all.click();const tile=dialog.getByRole('button',{name:codes[code]+' ×1',exact:true});if(await tile.getAttribute('aria-pressed')==='true')await tile.click();await tile.click()};
 const metricsCDP=await ctx.newCDPSession(page);await metricsCDP.send('Performance.enable');const proof=async()=>{const q=await page.evaluate(()=>({...window.__wardrobeProof.metrics(),backing:[...document.querySelectorAll('.hero179d-canvas')].reduce((n,c)=>n+c.width*c.height*4,0)}));const m=await metricsCDP.send('Performance.getMetrics');return {...q,heap:m.metrics.find(x=>x.name==='JSHeapUsedSize')?.value}};
 const ready=async()=>{await rig.waitFor({state:'visible'});assert.equal(await rig.getAttribute('data-hero-preset'),preset);assert.equal(await page.locator('.hero179d-canvas').count(),1)};
 const assertUnchanged=async before=>assert.equal(snapshotKey(await get()),before);
 return{ctx,page,dialog,rig,selection,get,open,closeModal,snap,select,ready,proof,assertUnchanged,errors,assetErrors,urls,posts,preset,width};
}
async function equipped(a,code){return (await a.get()).me.inventory.find(i=>i.template_code===code)?.equipped_slot}
async function equip(a,code,attr,value){
 const before=snapshotKey(await a.get()),writes=a.posts.length;
 await a.select(code);await a.selection.waitFor();await a.page.waitForFunction(([attr,v])=>document.querySelector('[data-hero-render="skeletal179d"]')?.getAttribute(attr)?.split(',').includes(v),[attr,value]);
 await a.assertUnchanged(before);assert.equal(a.posts.length,writes,'preview posted to server');
 await a.dialog.locator('[data-wardrobe-equip]').click();await a.page.waitForTimeout(400);assert.ok(await equipped(a,code),'real equip failed '+code);
 await a.page.waitForFunction(([attr,v])=>document.querySelector('[data-hero-render="skeletal179d"]')?.getAttribute(attr)?.split(',').includes(v),[attr,value]);
}
try{
 for(const [preset,width] of [['preset_m_wanderer_0',390],['preset_f_scout_0',320],['preset_f_herbalist_0',375],['preset_f_craftsman_0',402]]){
  if(process.env.SHR179E_PRESET&&process.env.SHR179E_PRESET!==preset)continue;const supported=preset==='preset_m_wanderer_0'||preset==='preset_f_scout_0'||preset==='preset_f_herbalist_0',a=await client(preset,width,width===390&&process.env.SHR179E_RECORD==='1');
  const openStarted=performance.now(),first=await a.open();
  if(process.env.SHR179E_QUICK==='1'){await a.ready();const firstRig=Math.round(performance.now()-openStarted);await a.closeModal();const loops=[];for(let i=0;i<3;i++){const st=performance.now();await a.open();await a.ready();loops.push(Math.round(performance.now()-st));await a.closeModal()}const before=snapshotKey(await a.get());await a.page.locator('.home .bag').click();await a.dialog.getByRole('button',{name:'Сумка',exact:true}).click();await a.select('hide_coat');await a.selection.waitFor();await a.ready();await a.page.waitForFunction(()=>document.querySelector('[data-hero-coat="hide_coat"]'));await a.assertUnchanged(before);await a.snap('bag-preview');await a.dialog.locator('[data-wardrobe-cancel]').click();await a.closeModal();results.push({preset,width,first,firstRig,loops,proof:await a.proof()});await a.ctx.close();continue;}
  if(process.env.SHR179E_BASELINE==='1'){await a.snap('before');await a.closeModal();await a.ctx.close();continue;}
  if(!supported){await a.dialog.locator('.kit-hero097 img').waitFor();const src=await a.dialog.locator('.kit-hero097 img').getAttribute('src');assert.ok(src?.includes(preset==='preset_f_craftsman_0'?'portrait_f_craftsman':'portrait_f_herbalist'));assert.equal(await a.rig.count(),0);await a.snap('fallback');results.push({preset,width,first,fallback:src});await a.closeModal();await a.ctx.close();continue}
  await a.ready();const firstRig=Math.round(performance.now()-openStarted);await a.snap('base');const initial=snapshotKey(await a.get());
  await a.select('hide_coat');await a.selection.waitFor();await a.rig.waitFor();
  await a.page.waitForFunction(()=>document.querySelector('[data-hero-coat="hide_coat"]'));await a.snap('preview-coat');await a.assertUnchanged(initial);
  await a.dialog.locator('[data-wardrobe-cancel]').click();await a.selection.waitFor({state:'detached'});await a.page.waitForFunction(()=>!document.querySelector('[data-hero-coat="hide_coat"]'));await a.assertUnchanged(initial);
  await equip(a,'hide_coat','data-hero-coat','hide_coat');await equip(a,'bast_lapti','data-hero-shoes','bast_lapti');await a.snap('partial');
  // A second shoe must replace the first locally; cancellation restores the original.
  let before=snapshotKey(await a.get());await a.select('marsh_boots');await a.page.waitForFunction(()=>document.querySelector('[data-hero-shoes="marsh_boots"]'));await a.assertUnchanged(before);
  await a.dialog.locator('[data-wardrobe-cancel]').click();await a.page.waitForFunction(()=>document.querySelector('[data-hero-shoes="bast_lapti"]'));await a.assertUnchanged(before);
  await a.select('hunter_spear');await a.selection.waitFor();await a.select('marsh_boots');await a.page.waitForFunction(()=>document.querySelector('[data-hero-shoes="marsh_boots"]'));await a.assertUnchanged(before);await a.dialog.locator('[data-wardrobe-cancel]').click();await equip(a,'marsh_boots','data-hero-shoes','marsh_boots');assert.equal(await equipped(a,'bast_lapti'),null);
  await equip(a,'knotted_cudgel','data-hero-equipment','knotted_cudgel');await equip(a,'bark_buckler','data-hero-equipment','bark_buckler');
  await equip(a,'ridge_wind_cloak','data-hero-accessories','ridge_wind_cloak');await equip(a,'whetstone_strap','data-hero-accessories','whetstone_strap');await equip(a,'rawhide_satchel','data-hero-accessories','rawhide_satchel');await a.snap('full');
  before=snapshotKey(await a.get());await a.select('hunter_spear');await a.page.waitForFunction(()=>document.querySelector('[data-hero-equipment*="hunter_spear"]'));await a.assertUnchanged(before);
  await a.dialog.getByRole('button',{name:'Свернуть описание'}).click();await a.page.waitForFunction(()=>document.querySelector('[data-hero-equipment*="knotted_cudgel"]'));await a.assertUnchanged(before);
  await a.dialog.locator('[data-wardrobe-zoom]').click();await a.snap('zoom');assert.equal(await a.page.locator('.hero179d-canvas').count(),1);await a.page.locator('[data-wardrobe-zoom-close]').click();
  let sizes=[];for(const w of Object.keys(heights).map(Number)){await a.page.setViewportSize({width:w,height:heights[w]});await a.page.waitForTimeout(100);await a.snap('full-'+w);const boxes=await a.dialog.locator('.kit button[data-slot]').evaluateAll(es=>es.map(el=>{let r=el.getBoundingClientRect();return [r.width,r.height]}));assert.equal(boxes.length,9);assert.ok(boxes.every(([w,h])=>w>=40&&h>=40),JSON.stringify(boxes));sizes.push(w);}
  let start=await a.proof();await a.page.evaluate(()=>window.__wardrobeProof.emit('deactivated'));await a.page.waitForTimeout(250);const hidden=await a.proof();assert.ok(hidden.clears-start.clears<=1);await a.page.evaluate(()=>window.__wardrobeProof.emit('activated'));await a.page.waitForTimeout(250);assert.ok((await a.proof()).clears>hidden.clears);
  await a.page.emulateMedia({reducedMotion:'reduce'});await a.page.waitForTimeout(250);start=await a.proof();await a.page.waitForTimeout(250);assert.equal((await a.proof()).clears,start.clears);await a.snap('reduced');
  await a.select('rawhide_satchel');await a.dialog.getByRole('button',{name:'Снять',exact:true}).click();await a.page.waitForFunction(()=>!document.querySelector('[data-hero-accessories*="rawhide_satchel"]'));assert.equal(await equipped(a,'rawhide_satchel'),null);
  await a.closeModal();assert.equal((await a.proof()).canvas,0);const base=await a.proof(),loops=[];
  for(let i=0;i<(width===390?10:2);i++){const st=performance.now(),t=await a.open();await a.ready();const rigReady=Math.round(performance.now()-st);await a.closeModal();const m=await a.proof();assert.equal(m.canvas,0);assert.equal(m.backing,0);assert.equal(m.created,m.closed,'decoded bitmap leak');assert.equal(m.listeners,base.listeners);assert.equal(m.sockets,base.sockets);loops.push({t,rigReady,...m});}
  const bagBefore=snapshotKey(await a.get());await a.page.locator('.home .bag').click();await a.dialog.getByRole('button',{name:'Сумка',exact:true}).click();assert.equal(await a.page.locator('.hero179d-canvas').count(),0);await a.select('rawhide_satchel');await a.selection.waitFor();await a.ready();await a.page.waitForFunction(()=>document.querySelector('[data-hero-accessories*="rawhide_satchel"]'));await a.assertUnchanged(bagBefore);await a.snap('bag-preview');await a.dialog.locator('[data-wardrobe-cancel]').click();await a.closeModal();assert.equal((await a.proof()).canvas,0);
  assert.deepEqual(a.errors,[]);assert.deepEqual(a.assetErrors,[]);assert.ok(!a.urls.some(u=>u.includes('/assets/live179/')),'enemy atlas loaded');
  const wrong=preset.startsWith('preset_f')?'male':'female';assert.ok(!a.urls.some(u=>/hero179d\//.test(u)&&u.includes('/'+wrong+'.')),'other hero atlas loaded');
  results.push({preset,width,first,firstRig,sizes,loops,errors:a.errors,assetErrors:a.assetErrors,posts:a.posts,proof:await a.proof()});await a.ctx.close();
 }
 writeFileSync(join(folder,'report.json'),JSON.stringify(results,null,2));
}finally{for(const c of contexts)await c.close().catch(()=>{});await browser.close();await api.dispose();}
