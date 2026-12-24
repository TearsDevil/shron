/** Signed native wearable accessories, no mocked snapshots/actions. */
import assert from 'node:assert/strict';
import {createHmac,randomInt} from 'node:crypto';
import {execFileSync} from 'node:child_process';
import {mkdirSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {chromium,request} from 'playwright-core';
const port=Number(process.env.SHRON_UI096_PORT||58482),origin='http://127.0.0.1:'+port,bot='123456:LOCAL_TEST_BOT';
const db=new URL(process.env.DATABASE_URL);assert.equal(db.hostname,'127.0.0.1');assert.equal(db.pathname,'/shron_mire063_ridge067');assert.equal(db.search,'');assert.equal(process.env.BOT_TOKEN,bot);assert.equal(process.env.APP_ENV,'development');
const folder=process.env.SHR185_PROOF||'/tmp/shr185-wardrobe',heights={320:568,375:812,390:844,402:874,430:932};mkdirSync(folder,{recursive:true});
const api=await request.newContext({baseURL:origin}),browser=await chromium.launch({executablePath:process.env.CHROME||'/usr/bin/chromium',args:['--no-sandbox','--disable-dev-shm-usage','--use-gl=angle','--use-angle=swiftshader']});const contexts=[],results=[];
const codes={ember_brand:'Клеймёный головёшковый посох',hunter_spear:'Копьё межи',hide_coat:'Куртка ходока',bark_buckler:'Окованный щиток',bast_lapti:'Крепкие онучи и лапти',marsh_boots:'Болотные сапоги',ridge_wind_cloak:'Ветровая накидка',whetstone_strap:'Точильный ремень с костью',rawhide_satchel:'Укреплённая перемётная сума',smith_hammer:'Молот мастера',amber_ward_talisman:'Янтарный оберег межи',forest_snare:'Лесной силок'};
const snapshotKey=s=>JSON.stringify(s.me.inventory.map(x=>[x.id,x.template_code,x.quantity,x.durability,x.max_durability,x.rarity,x.quality_score,x.equipped_slot,x.genetics]).sort());
async function client(preset,width,record=false){
 const tg=1815000000+randomInt(1,900000),init=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:tg,first_name:'Выживший'})});
 init.set('hash',createHmac('sha256',createHmac('sha256','WebAppData').update(bot).digest()).update([...init].sort().map(([k,v])=>k+'='+v).join('\n')).digest('hex'));
 const response=await api.post('/auth/telegram',{data:{init_data:init.toString()}});assert.ok(response.ok(),await response.text());const {snapshot,access_token}=await response.json();
 execFileSync('python',['qa/hero185_wardrobe_seed.py',snapshot.me.id,String(tg),preset],{stdio:'pipe'});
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
 const page=await ctx.newPage();page.setDefaultTimeout(15000);if(record){const cdp=await ctx.newCDPSession(page);let n=0;const frames=join(folder,preset+'-frames');const times=[];mkdirSync(frames,{recursive:true});cdp.on('Page.screencastFrame',frame=>{const file=String(n++).padStart(6,'0')+'.jpg';writeFileSync(join(frames,file),Buffer.from(frame.data,'base64'));times.push({file,at:frame.metadata.timestamp});writeFileSync(join(frames,'times.json'),JSON.stringify(times));cdp.send('Page.screencastFrameAck',{sessionId:frame.sessionId}).catch(()=>{})});await cdp.send('Page.startScreencast',{format:'jpeg',quality:80,everyNthFrame:3})}const errors=[],assetErrors=[],urls=[],posts=[];page.on('pageerror',err=>errors.push(err.message));page.on('request',r=>{if(new URL(r.url()).origin===origin){urls.push(r.url());if(r.method()==='POST')posts.push(new URL(r.url()).pathname)}});page.on('response',r=>{if(new URL(r.url()).origin===origin&&r.status()>=400&&(/\.(webp|png|jpg|json)(?:\?|$)/i.test(r.url())||r.status()>=500))assetErrors.push([r.status(),r.url()])});
 await page.goto(origin,{waitUntil:'domcontentloaded'});await page.locator('.home .bag').waitFor();assert.equal(await page.locator('.hero-creation').count(),0,'historical save must never ask to re-customize');const old=(await get()).me;assert.equal(old.appearance.preset,preset);assert.equal(old.avatar_variant,3);
 const dialog=page.getByRole('dialog',{name:'Сумка и снаряжение'}),rig=dialog.locator('[data-hero-render="skeletal179d"]'),selection=dialog.locator('[data-wardrobe-preview]');
 const open=async()=>{let st=performance.now();await page.locator('.home .bag').click();await dialog.getByRole('button',{name:'Снаряжение',exact:true}).click();await dialog.locator('.kit').waitFor();return performance.now()-st};
 const closeModal=async()=>{await dialog.getByRole('button',{name:'Закрыть',exact:true}).click();await dialog.waitFor({state:'detached'});await page.waitForTimeout(350)};
 const snap=async name=>{await page.waitForTimeout(200);await page.screenshot({path:join(folder,preset+'-'+name+'.png')})};
 const select=async code=>{const all=dialog.getByRole('button',{name:'Все вещи',exact:true});if(await all.count())await all.click();const tile=dialog.getByRole('button',{name:codes[code]+' ×1',exact:true});if(await tile.getAttribute('aria-pressed')==='true')await tile.click();await tile.click()};
 const metricsCDP=await ctx.newCDPSession(page);await metricsCDP.send('Performance.enable');const proof=async()=>{const q=await page.evaluate(()=>({...window.__wardrobeProof.metrics(),backing:[...document.querySelectorAll('.hero179d-canvas')].reduce((n,c)=>n+c.width*c.height*4,0)}));const m=await metricsCDP.send('Performance.getMetrics');return {...q,heap:m.metrics.find(x=>x.name==='JSHeapUsedSize')?.value}};
 const ready=async()=>{await rig.waitFor({state:'visible'});assert.equal(await rig.getAttribute('data-hero-preset'),preset);assert.equal(await dialog.locator('.hero179d-canvas').count(),1)};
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

const wanted=(a,code,present=true)=>a.page.waitForFunction(([code,present])=>Boolean(document.querySelector('[data-hero-render="skeletal179d"]')?.getAttribute('data-hero-accessories')?.split(',').includes(code))===present,[code,present]);
const equippedSlot={smith_hammer:'BELT',amber_ward_talisman:'NECK',forest_snare:'TRAP'};
const newCodes=['smith_hammer','amber_ward_talisman',...(process.env.SHR185_SNARE==='0'?[]:['forest_snare'])];
async function assertFull(a){
 for(const code of ['ridge_wind_cloak','rawhide_satchel',...newCodes])await wanted(a,code);
 await a.page.waitForFunction(()=>{const h=document.querySelector('[data-hero-render="skeletal179d"]');return h?.getAttribute('data-hero-coat')==='hide_coat'&&h?.getAttribute('data-hero-shoes')==='marsh_boots'&&['ember_brand','bark_buckler'].every(c=>h?.getAttribute('data-hero-equipment')?.split(',').includes(c))});
 assert.equal(await a.rig.getAttribute('data-hero-coat'),'hide_coat');
 assert.equal(await a.rig.getAttribute('data-hero-shoes'),'marsh_boots');
 for(const code of ['ember_brand','bark_buckler'])assert.ok((await a.rig.getAttribute('data-hero-equipment')).split(',').includes(code));
 await wanted(a,'whetstone_strap',false);
 for(const code of newCodes)assert.equal(await equipped(a,code),equippedSlot[code]);
}
try{
 for(const [preset,width] of [['preset_f_craftsman_0',390],['preset_f_leatherworker_0',402]]){
  if(process.env.SHR185_PRESET&&process.env.SHR185_PRESET!==preset)continue;
  const a=await client(preset,width,process.env.SHR185_RECORD==='1');
  const openStarted=performance.now(),first=await a.open();
  await a.ready();const firstRig=Math.round(performance.now()-openStarted);
  await a.snap('base');
  assert.ok(a.urls.some(u=>u.includes('/assets/hero185/portrait_'+preset.slice(7,-2)+'.webp')),'new exact portrait not loaded');
  for(const [code,attr,value] of [
   ['hide_coat','data-hero-coat','hide_coat'],['bast_lapti','data-hero-shoes','bast_lapti'],['marsh_boots','data-hero-shoes','marsh_boots'],
   ['ember_brand','data-hero-equipment','ember_brand'],['bark_buckler','data-hero-equipment','bark_buckler'],
   ['ridge_wind_cloak','data-hero-accessories','ridge_wind_cloak'],['whetstone_strap','data-hero-accessories','whetstone_strap'],
   ['rawhide_satchel','data-hero-accessories','rawhide_satchel']])await equip(a,code,attr,value);
  await a.snap('before');
  await a.dialog.locator('[data-wardrobe-zoom]').click();await a.snap('before-zoom');await a.page.locator('[data-wardrobe-zoom-close]').click();
  const initial=snapshotKey(await a.get()),initialPosts=a.posts.length;
  await a.select('smith_hammer');await a.selection.waitFor();await wanted(a,'smith_hammer');await wanted(a,'whetstone_strap',false);
  await a.assertUnchanged(initial);assert.equal(a.posts.length,initialPosts,'belt preview writes');
  await a.snap('preview-hammer');
  await a.select('amber_ward_talisman');await a.selection.waitFor();await wanted(a,'smith_hammer',false);await wanted(a,'whetstone_strap');await wanted(a,'amber_ward_talisman');
  await a.assertUnchanged(initial);assert.equal(a.posts.length,initialPosts,'preview switch writes');
  await a.dialog.locator('[data-wardrobe-cancel]').click();await wanted(a,'amber_ward_talisman',false);await wanted(a,'whetstone_strap');
  await a.assertUnchanged(initial);assert.equal(a.posts.length,initialPosts,'preview cancel writes');
  for(const code of newCodes){
   await equip(a,code,'data-hero-accessories',code);assert.equal(await equipped(a,code),equippedSlot[code]);
   await a.snap('equipped-'+code);
  }
  assert.equal(await equipped(a,'whetstone_strap'),null,'two real BELT items');
  await assertFull(a);await a.snap('after');await a.dialog.locator('[data-wardrobe-zoom]').click();await a.snap('after-zoom');assert.equal(await a.dialog.locator('.hero179d-canvas').count(),1);await a.page.locator('[data-wardrobe-zoom-close]').click();
  const actual=snapshotKey(await a.get()),writes=a.posts.length;
  await a.select('whetstone_strap');await wanted(a,'whetstone_strap');await wanted(a,'smith_hammer',false);await a.assertUnchanged(actual);
  await a.dialog.getByRole('button',{name:'Свернуть описание'}).click();await wanted(a,'smith_hammer');await wanted(a,'whetstone_strap',false);
  await a.assertUnchanged(actual);assert.equal(a.posts.length,writes,'close description writes');
  const sizes=[];for(const w of Object.keys(heights).map(Number)){await a.page.setViewportSize({width:w,height:heights[w]});await assertFull(a);await a.snap('full-'+w);
   const boxes=await a.dialog.locator('.kit button[data-slot]').evaluateAll(es=>es.map(el=>{const r=el.getBoundingClientRect();return [r.width,r.height]}));assert.equal(boxes.length,9);assert.ok(boxes.every(([w,h])=>w>=40&&h>=40),JSON.stringify(boxes));sizes.push(w);}
  let start=await a.proof();await a.page.evaluate(()=>window.__wardrobeProof.emit('deactivated'));await a.page.waitForTimeout(350);const hidden=await a.proof();assert.ok(hidden.clears-start.clears<=1);
  await a.page.evaluate(()=>window.__wardrobeProof.emit('activated'));await a.page.waitForTimeout(250);assert.ok((await a.proof()).clears>hidden.clears);
  await a.page.emulateMedia({reducedMotion:'reduce'});await a.page.waitForTimeout(250);start=await a.proof();await a.page.waitForTimeout(250);assert.equal((await a.proof()).clears,start.clears);await a.snap('reduced');
  await a.closeModal();assert.ok((await a.proof()).canvas<=1);const base=await a.proof(),loops=[];
  for(let i=0;i<10;i++){const st=performance.now(),t=await a.open();await a.ready();await assertFull(a);const rigReady=Math.round(performance.now()-st);await a.closeModal();
   const m=await a.proof();assert.ok(m.canvas<=1);assert.ok(m.backing<=Math.max(base.backing,300000),'room canvas backing increased beyond one scene');assert.ok(m.created-m.closed<=10,'decoded bitmap leak: '+JSON.stringify(m));assert.equal(m.listeners,base.listeners);assert.equal(m.sockets,base.sockets);loops.push({t,rigReady,...m});}
  // All three items can really be removed. Reopen bag and preview without wear.
  await a.open();await a.ready();await assertFull(a);
  for(const code of newCodes){await a.select(code);await a.dialog.getByRole('button',{name:'Снять',exact:true}).click();await wanted(a,code,false);assert.equal(await equipped(a,code),null);}
  await a.snap('removed');await a.closeModal();
  const bagBefore=snapshotKey(await a.get()),bagWrites=a.posts.length,bagBase=await a.proof();
  await a.page.locator('.home .bag').click();await a.dialog.getByRole('button',{name:'Сумка',exact:true}).click();assert.equal(await a.dialog.locator('.hero179d-canvas').count(),0);
  await a.select('smith_hammer');await a.selection.waitFor();await a.ready();await wanted(a,'smith_hammer');await a.assertUnchanged(bagBefore);assert.equal(a.posts.length,bagWrites);
  await a.snap('bag-preview');await a.dialog.locator('[data-wardrobe-cancel]').click();await wanted(a,'smith_hammer',false);await a.closeModal();
  assert.ok((await a.proof()).canvas<=1);const bagEnd=await a.proof();assert.ok(bagEnd.created-bagEnd.closed<=7,'removed items must not retain bitmaps after bag preview');
  // A closed wardrobe reveals the room; async loading may legitimately yield fewer
  // live pages than the first sample. Enforce the actual atlas-count ceiling and
  // verify complete release in the real lifecycle, rather than equality of snapshots.
  await a.page.evaluate(()=>window.__wardrobeProof.emit('deactivated'));
  await a.page.waitForFunction(()=>{const m=window.__wardrobeProof.metrics();return m.canvas===0&&m.created===m.closed});
  await a.page.evaluate(()=>window.__wardrobeProof.emit('activated'));
  const saved=(await a.get()).me;assert.equal(saved.appearance.preset,preset);assert.equal(saved.avatar_variant,3);assert.deepEqual(a.errors,[]);assert.deepEqual(a.assetErrors,[]);assert.ok(!a.urls.some(u=>u.includes('/assets/live179/')),'enemy atlas loaded');
  const expectedModel={preset_f_herbalist_0:'herbalist',preset_m_hunter_0:'hunter',preset_f_fisher_0:'fisher',preset_m_wanderer_0:'male',preset_f_scout_0:'female',preset_m_guardsman_0:'guardsman',preset_m_fisherman_0:'fisherman',preset_f_craftsman_0:'craftsman',preset_f_leatherworker_0:'leatherworker'}[preset];
  assert.ok(a.urls.some(u=>u.includes('/hero179d/'+expectedModel+'.')),'expected hero atlas missing');
  assert.deepEqual(a.urls.filter(u=>/hero179d\/(male|female|hunter|fisher|herbalist|guardsman|fisherman|craftsman|leatherworker)\.(webp|json)/.test(u)).filter(u=>!u.includes('/'+expectedModel+'.')),[],'other hero atlas loaded');
  results.push({preset,width,first,firstRig,sizes,newCodes,loops,errors:a.errors,assetErrors:a.assetErrors,posts:a.posts,proof:await a.proof()});writeFileSync(join(folder,'report.json'),JSON.stringify(results,null,2));await a.ctx.close();
 }
 if(process.env.SHR185_COMPARE!=='0'){
 for(const preset of ['preset_m_wanderer_0','preset_f_scout_0','preset_m_hunter_0','preset_f_fisher_0','preset_f_herbalist_0','preset_m_guardsman_0','preset_m_fisherman_0','preset_f_craftsman_0','preset_f_leatherworker_0']){
  const a=await client(preset,390,false);await a.open();await a.ready();
  await a.snap('staff-plain');await equip(a,'ember_brand','data-hero-equipment','ember_brand');
  assert.equal(await equipped(a,'ember_brand'),'MAIN_HAND');const saved=(await a.get()).me;assert.equal(saved.appearance.preset,preset);assert.equal(saved.avatar_variant,3);
  if(preset==='preset_f_herbalist_0'){await equip(a,'bast_lapti','data-hero-shoes','bast_lapti');await a.snap('staff-lapti');}
  await a.dialog.locator('[data-wardrobe-zoom]').click();await a.snap('staff-zoom');
  assert.deepEqual(a.errors,[]);assert.deepEqual(a.assetErrors,[]);await a.ctx.close();
 }
 }
 writeFileSync(join(folder,'report.json'),JSON.stringify(results,null,2));console.log(JSON.stringify({passed:true,presets:results.map(x=>x.preset),sizes:results[0]?.sizes,mobileEmulation:true,physicalIPhone:false}));
} catch(e){writeFileSync(join(folder,'failure.json'),JSON.stringify({error:String(e),results},null,2));for(const [i,c] of contexts.entries())for(const p of c.pages())await p.screenshot({path:join(folder,'failure-'+i+'.png')}).catch(()=>{});throw e;}finally{for(const c of contexts)await c.close().catch(()=>{});await browser.close();await api.dispose();}
