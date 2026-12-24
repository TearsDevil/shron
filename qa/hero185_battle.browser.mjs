/** 179D-R1 signed native mobile client acceptance using real loopback API, WebSocket,
 * 3 consecutive attempts by one survivor, two independent cooperative pairs.
 * Prior VII progression/ordinary equipment fixtures are explicit; no VIII
 * outcomes or reward injection. Chromium emulation, not physical iPhone. */
import assert from 'node:assert/strict';
import {createHmac,randomInt} from 'node:crypto';
import {execFileSync} from 'node:child_process';
import {mkdirSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {request,chromium} from 'playwright-core';
const origin='http://127.0.0.1:'+(process.env.SHRON_UI096_PORT||58482),bot='123456:LOCAL_TEST_BOT';
const db=new URL(process.env.DATABASE_URL);assert.equal(db.hostname,'127.0.0.1');assert.equal(db.pathname,'/shron_mire063_ridge067');assert.equal(db.search,'');assert.equal(process.env.APP_ENV,'development');assert.equal(process.env.BOT_TOKEN,bot);
const folder=process.env.SHR185B_PROOF||'/tmp/shr185-battle';mkdirSync(folder,{recursive:true});
const api=await request.newContext({baseURL:origin}),browser=await chromium.launch({executablePath:process.env.CHROME||'/usr/bin/chromium',args:['--no-sandbox','--disable-dev-shm-usage','--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader']});
const baseline=process.env.SHR179C_BASELINE==='1';const contexts=[],results=[];const wait=ms=>new Promise(r=>setTimeout(r,ms));
const authPath='/v179/leshy',counter={leshy_support:['flank','lure'],leshy_cleave:['dodge','flank'],leshy_sweep:['guard','dodge'],leshy_root_grab:['flank','dodge'],leshy_root_crush:['flank','heavy'],leshy_stomp:['cover','flank'],leshy_wood_shards:['cover','guard'],leshy_shatter:['flank','dodge'],leshy_ravage:['cover','guard'],rest:[]};
const heavy=new Set(['leshy_cleave','leshy_stomp','leshy_shatter','leshy_ravage']);
const python=(script,...args)=>execFileSync('python',[script,...args.map(String)],{stdio:'pipe'});
const mobileSizes={320:568,375:812,390:844,402:874,430:932};
async function create(width,gender,preset,mode='full'){const tg=1794000000+randomInt(1,8000000),init=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:tg,first_name:gender==='female'?'Ива':'Яромир'})});init.set('hash',createHmac('sha256',createHmac('sha256','WebAppData').update(bot).digest()).update([...init].sort().map(([k,v])=>k+'='+v).join('\n')).digest('hex'));const r=await api.post('/auth/telegram',{data:{init_data:init.toString()}});assert.ok(r.ok(),await r.text());const {snapshot,access_token}=await r.json();const id=snapshot.me.id;python('qa/shrine178_seed.py',id,tg,gender==='female'?320:390);python('qa/leshy179_seed.py',id);python('qa/leshy179d_seed.py','prepare',id);python('qa/hero185_battle_seed.py',id,preset,mode);return {id,width,preset,height:mobileSizes[width],gender,init:init.toString(),headers:{Authorization:'Bearer '+access_token}};}
async function get(a,path=authPath){const r=await api.get(path,{headers:a.headers});assert.ok(r.ok(),await r.text());return r.json();}
async function client(a){const ctx=await browser.newContext({viewport:{width:a.width,height:a.height},isMobile:true,hasTouch:true,deviceScaleFactor:1,reducedMotion:'no-preference'});contexts.push(ctx);await ctx.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.fulfill({body:''}));await ctx.addInitScript(data=>{
 const handlers=new Map(),sockets=[],incoming=[];const Native=window.WebSocket;
 window.WebSocket=class extends Native {constructor(...args){super(...args);if(!new URL(args[0],location.href).pathname.startsWith('/ws/hut/'))return;sockets.push(this);this.addEventListener('message',e=>{try{incoming.push(JSON.parse(e.data).type)}catch{}});}};
 const bridge={initData:data,platform:'ios',isActive:true,ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){},onEvent(n,f){if(!handlers.has(n))handlers.set(n,new Set());handlers.get(n).add(f)},offEvent(n,f){handlers.get(n)?.delete(f)}};
 Object.defineProperty(window,'Telegram',{configurable:true,get:()=>({WebApp:bridge}),set(){}});
 const clips=new Set(),heroPoses=new Set(),transitions=[],previousPose=new Map();window.addEventListener('DOMContentLoaded',()=>new MutationObserver(rows=>{for(const r of rows){const val=r.target.getAttribute?.('data-leshy-clip');if(val)clips.add(val);const pose=r.target.getAttribute?.('data-hero-pose'),preset=r.target.closest?.('[data-hero-preset]')?.getAttribute('data-hero-preset');if(pose&&preset){heroPoses.add(preset+':'+pose);if(previousPose.get(preset)!==pose){previousPose.set(preset,pose);transitions.push({preset,pose,at:performance.now()});}}}}).observe(document.documentElement,{subtree:true,attributes:true,attributeFilter:['data-leshy-clip','data-hero-pose']}));
 const clears=[],heroClears=[];const nativeClear=CanvasRenderingContext2D.prototype.clearRect;
 CanvasRenderingContext2D.prototype.clearRect=function(...args){const c=this.canvas;if(c instanceof HTMLCanvasElement&&(c.matches('[data-leshy179-atlas]')||c.closest('[data-coop157-canvas]'))){clears.push(performance.now());if(clears.length>3000)clears.splice(0,1000);}if(c instanceof HTMLCanvasElement&&c.matches('.hero179d-canvas')){heroClears.push([performance.now(),c.closest('[data-hero-preset]')?.getAttribute('data-hero-preset')]);if(heroClears.length>3000)heroClears.splice(0,1000);}return Reflect.apply(nativeClear,this,args);};
 window.__leshyProof={sockets,incoming,clips,clears,heroPoses,heroClears,transitions,emit(n){bridge.isActive=n!=='deactivated';for(const f of handlers.get(n)??[])f()},listeners:()=>[...handlers.values()].reduce((s,x)=>s+x.size,0)};
 window.addEventListener('DOMContentLoaded',()=>{let s=document.documentElement.style;s.setProperty('--tg-safe-area-inset-top','32px');s.setProperty('--tg-content-safe-area-inset-top','12px');s.setProperty('--tg-content-safe-area-inset-bottom','21px')});
},a.init);const page=await ctx.newPage();page.setDefaultTimeout(20000);a.ctx=ctx;a.page=page;a.errors=[];a.assets=[];a.requests=[];a.heroRequests=[];a.clips=new Set();a.heroPoses=new Set();a.timings=[];a.cdp=await ctx.newCDPSession(page);await a.cdp.send('Performance.enable');page.on('pageerror',e=>a.errors.push(e.message));page.on('response',r=>{if(new URL(r.url()).origin===origin&&r.status()>=400&&(/\.(webp|png|jpg|jpeg|json)(?:\?|$)/i.test(r.url())||r.status()>=500))a.assets.push([r.status(),r.url()])});page.on('request',r=>{if(r.url().includes('/assets/live179/')||r.url().includes('/live179/'))a.requests.push(r.url());if(r.url().includes('/hero179d/'))a.heroRequests.push(r.url())});const boot=performance.now();await page.goto(origin,{waitUntil:'domcontentloaded'});await page.locator('[data-campaign171-panel]').waitFor();a.timings.push({tag:'client-startup',ms:Math.round(performance.now()-boot)});return a;}
const actualKit=actor=>actor.before?.me.inventory.filter(x=>x.equipped_slot&&x.durability>0).map(x=>x.template_code)||[];
function checkAppearance(a,battle){const hero=battle.hero;if(hero){assert.equal(hero.model,a.gender);assert.equal(hero.preset,a.preset);}const art=battle.renderKit??battle.art;if(art){const codes=[art.weapon?.code,art.shield?.code,...(art.armor??[]).map(x=>x.code)].filter(Boolean);for(const code of codes)assert.ok(actualKit(a).includes(code),`Projected non-equipped ${code}`);}return{hero,art};}
const qty=(snapshot,code)=>snapshot.me.inventory.filter(x=>x.template_code===code).reduce((n,x)=>n+x.quantity,0);
async function verifyReward(a,before){const after=await get(a,'/hut/snapshot');assert.equal(qty(after,'ancient_heartwood'),qty(before,'ancient_heartwood')+2);assert.equal(qty(after,'rune_key'),qty(before,'rune_key'));assert.equal(after.rooms.find(r=>r.room_code==='sanctum_5').is_unlocked,before.rooms.find(r=>r.room_code==='sanctum_5').is_unlocked);return after;}
async function heroFacts(a){return a.page.evaluate(()=>[...document.querySelectorAll('[data-hero-identity],[data-hero-equipment],[data-grave173-hero],.duo157-figures figure')].map(e=>{const img=e instanceof HTMLImageElement?e:e.querySelector('img'),canvas=e.querySelector('canvas'),bounds=img?.getBoundingClientRect()??canvas?.getBoundingClientRect()??e.getBoundingClientRect();return{tag:e.tagName,preset:e.getAttribute('data-hero-preset'),identity:e.getAttribute('data-hero-identity'),render:e.getAttribute('data-hero-render'),equipment:e.getAttribute('data-hero-equipment'),hero:e.getAttribute('data-grave173-hero'),visible:!e.hidden&&bounds.width>0&&bounds.height>0,src:img?.src,decoded:img?.complete&&img?.naturalWidth>0,pose:canvas?.dataset.heroPose,canvas:canvas?[canvas.width,canvas.height]:null,bounds:{x:bounds.x,y:bounds.y,w:bounds.width,h:bounds.height},text:e.textContent?.trim().slice(0,100)}}));}
const propCodes=new Set(['ember_brand','iron_cleaver','bark_buckler','marsh_crusher','knotted_cudgel','spiked_club','hunter_spear','polearm_pike']);
async function verifyRig(a,preset,kit){
 const entry=a.page.locator('[data-hero-preset="'+preset+'"][data-hero-render="skeletal179d"]');
 await entry.waitFor({state:'visible',timeout:18000});const canvas=entry.locator('canvas[data-hero-pose]');await canvas.waitFor({timeout:15000});
 const expected=(kit??[]).filter(x=>propCodes.has(x)).sort();
 await a.page.waitForFunction(({preset,expected})=>{let e=document.querySelector('[data-hero-preset="'+preset+'"][data-hero-render="skeletal179d"]');const codes=e?.getAttribute('data-hero-equipment');return JSON.stringify(codes==='separate'?[]:codes?.split(',').sort())===JSON.stringify(expected)},{preset,expected},{timeout:15000});
 const painted=await canvas.evaluate(c=>{const a=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let n=0;for(let i=3;i<a.length;i+=4)if(a[i]>24)n++;return n>100;});assert.ok(painted,'hero canvas has no alpha pixels');
 assert.equal(await a.page.locator('.hero-body179[data-hero-preset="'+preset+'"] .hero-body179-neutral').count(),0,'neutral derivative should not mask rig');
 return await canvas.boundingBox();
}
async function renderedGeometry(a,duo=false){return a.page.evaluate(isDuo=>{
 const alpha=(canvas,rect)=>{const ctx=canvas.getContext('2d');if(!ctx)return null;const w=canvas.width,h=canvas.height,d=ctx.getImageData(0,0,w,h).data;let x0=w,y0=h,x1=-1,y1=-1;for(let y=0;y<h;y++)for(let x=0;x<w;x++){if(d[(y*w+x)*4+3]<25)continue;x0=Math.min(x0,x);y0=Math.min(y0,y);x1=Math.max(x1,x);y1=Math.max(y1,y);}if(x1<0)return null;return{x:rect.x+x0*rect.width/w,y:rect.y+y0*rect.height/h,w:(x1-x0+1)*rect.width/w,h:(y1-y0+1)*rect.height/h,bottom:rect.y+(y1+1)*rect.height/h};};
 const c=document.querySelector(isDuo?'[data-coop157-canvas] canvas':'canvas[data-leshy179-atlas=ready]'),boss=c?alpha(c,c.getBoundingClientRect()):null;
 const heroes=[...document.querySelectorAll('[data-hero-render="skeletal179d"] canvas')].map(c=>{const r=alpha(c,c.getBoundingClientRect());return {preset:c.closest('[data-hero-preset]')?.getAttribute('data-hero-preset'),render:'skeletal179d',pose:c.dataset.heroPose,props:c.closest('[data-hero-equipment]')?.dataset.heroEquipment,rect:r,expectedHeight:Number(c.closest('[data-hero-height]')?.dataset.heroHeight)||null,ratio:boss&&r?+(boss.h/r.h).toFixed(2):null,footDelta:boss&&r?+(boss.bottom-r.bottom).toFixed(1):null};});
 const stage=document.querySelector(isDuo?'.duo157-field':'.leshy179-fighters'),top=document.querySelector(isDuo?'.duo157-meters':'.battle098-top'),bottom=document.querySelector(isDuo?'.duo157-note':'.battle098-bottom');const rect=e=>{const b=e?.getBoundingClientRect();return b?{top:b.top,bottom:b.bottom,left:b.left,right:b.right,height:b.height}:null};const metadata={height:c?.getAttribute('data-leshy-height'),floor:c?.getAttribute('data-leshy-floor'),x:c?.getAttribute('data-leshy-x'),heroHeight:document.querySelector('[data-leshy-hero-height]')?.getAttribute('data-leshy-hero-height')};
 return{width:innerWidth,height:innerHeight,boss,heroes,stage:rect(stage),topHUD:rect(top),bottomHUD:rect(bottom),metadata,note:'alpha-pixel bounding boxes in rendered CSS coordinates; geometry is approximate when a canvas includes a rig or ambient effect.'};
 },duo);}
function assertGeometry(g){if(g.stage&&g.topHUD&&g.bottomHUD){assert.ok(g.stage.top>=g.topHUD.bottom-1&&g.stage.bottom<=g.bottomHUD.top+1,JSON.stringify(g));}if(g.boss&&g.stage){assert.ok(g.boss.y>=g.stage.top-2&&g.boss.bottom<=g.stage.bottom+2,JSON.stringify(g));}for(const h of g.heroes){if(h.rect&&g.stage)assert.ok(h.rect.y>=g.stage.top-2&&h.rect.bottom<=g.stage.bottom+2,JSON.stringify(g));}}
async function verifyText(a){const faults=await a.page.evaluate(()=>{const faults=[];for(const btn of document.querySelectorAll('.battle098-action,.duo157-actions button')){const b=btn.getBoundingClientRect();if(!b.width||!b.height)continue;const walker=document.createTreeWalker(btn,NodeFilter.SHOW_TEXT);while(walker.nextNode()){const n=walker.currentNode;if(!n.textContent?.trim())continue;const r=new Range();r.selectNodeContents(n);for(const q of r.getClientRects())if(q.left<b.left-2||q.right>b.right+2||q.top<b.top-2||q.bottom>b.bottom+2)faults.push({text:n.textContent,b:[b.left,b.right,b.top,b.bottom],r:[q.left,q.right,q.top,q.bottom]});}}return faults;});assert.deepEqual(faults,[],'clipped combat action words');}
async function verifyReference(a,preset){const entry=a.page.locator('.hero-body179[data-hero-preset="'+preset+'"][data-hero-identity="reference"]');await entry.waitFor({state:'attached',timeout:15000});assert.equal(await entry.getAttribute('data-hero-render'),'reference');const picture=entry.locator('img');await picture.waitFor();await picture.evaluate(i=>i.decode());assert.ok((await picture.getAttribute('src')).includes(preset),'unsupported preset was substituted');}

const main=a=>a.page.locator('main[data-leshy179-step]');const stage=a=>a.page.locator('[data-coop157-status]');
async function snap(a,name){const p=a.page;assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1),false,name);assert.deepEqual(await p.evaluate(()=>[...document.images].filter(i=>{let b=i.getBoundingClientRect();return b.width>0&&b.height>0&&b.top<innerHeight&&b.bottom>0&&i.complete&&!i.naturalWidth}).map(i=>i.src)),[],name);await p.screenshot({path:join(folder,name+'.png'),animations:'disabled'});}
async function metric(a,tag){await a.cdp.send('HeapProfiler.collectGarbage');const perf=(await a.cdp.send('Performance.getMetrics')).metrics,d=await a.cdp.send('Memory.getDOMCounters');return {tag,...d,heapBytes:perf.find(x=>x.name==='JSHeapUsedSize')?.value,canvases:await a.page.locator('canvas').count(),heroCanvases:await a.page.locator('.hero179d-canvas').count(),heroBackstoreBytes:await a.page.locator('.hero179d-canvas').evaluateAll(cs=>cs.reduce((n,c)=>n+c.width*c.height*4,0)),heroDraws:await a.page.evaluate(()=>window.__leshyProof.heroClears.length),bridgeListeners:await a.page.evaluate(()=>window.__leshyProof.listeners()),openSocketCount:await a.page.evaluate(()=>window.__leshyProof.sockets.filter(s=>s.readyState===1).length)};}
async function cadence(a,tag){const samples=await a.page.evaluate(()=>new Promise(resolve=>{const deltas=[];const begin=performance.now();let first,last;const on=t=>{first??=t;if(last!==undefined)deltas.push(t-last);last=t;if(t-first<950)requestAnimationFrame(on);else resolve({deltas,clears:window.__leshyProof.clears.filter(x=>x>=begin),heroClears:window.__leshyProof.heroClears.filter(x=>x[0]>=begin)});};requestAnimationFrame(on)}));const summary=values=>{const sorted=[...values].sort((a,b)=>a-b);return {count:values.length,medianMs:Math.round(sorted[Math.floor(sorted.length/2)]||0),maxMs:Math.round(Math.max(...values,0)),p95Ms:Math.round(sorted[Math.floor(sorted.length*.95)]||0)}};return{tag,raf:summary(samples.deltas),actualCanvasClears:samples.clears.length,heroCanvasClears:samples.heroClears.length,heroCadence:Object.fromEntries([...new Set(samples.heroClears.map(x=>x[1]))].map(p=>{let v=samples.heroClears.filter(x=>x[1]===p).map(x=>x[0]);return [p,summary(v.slice(1).map((t,i)=>t-v[i]))]})),clearCadence:summary(samples.clears.slice(1).map((t,i)=>t-samples.clears[i])),note:'Chromium requestAnimationFrame and target 2D clearRect observation, not physical iPhone GPU or exact sprite FPS'};}
async function openChapter(a){const goal=(await get(a,'/v030/snapshot')).campaign171.goal;assert.equal(goal.kind,'leshy179');const btn=a.page.locator('[data-goal141="'+goal.id+'"]');await btn.click();if(goal.mapId!=='shelter')await a.page.locator('[data-map-action="open-leshy179"]').click();await main(a).waitFor();}
async function click(a,action,battle=false){const prev=await get(a);const loc=main(a).locator(battle?'[data-battle-action="'+action+'"]':'[data-leshy179-action="'+action+'"]');const rsp=a.page.waitForResponse(r=>r.request().method()==='POST'&&new URL(r.url()).pathname===authPath+'/command'&&r.request().postDataJSON().action===action);await loc.click();const res=await rsp;assert.ok(res.ok(),await res.text());const next=await res.json();assert.ok(next.revision>prev.revision);return next;}
async function arrive(a){await openChapter(a);for(const action of ['protect','depart_leshy','track_trees'])await click(a,action);assert.deepEqual(a.requests,[],'Leshy art loaded before eligible final scene');await click(a,'speak_border');assert.equal((await get(a)).step,'challenge');}
const soloArt=a=>a.page.locator('canvas[data-leshy179-atlas="ready"]');
async function canvasReady(a,duo=false){const canvas=duo?a.page.locator('[data-coop157-canvas] canvas'):soloArt(a);if(duo)await a.page.waitForFunction(()=>Number(document.querySelector('[data-coop157-art]')?.getAttribute('data-coop157-art'))&1);await canvas.waitFor({timeout:20000});const painted=await canvas.evaluate(c=>{const ctx=c.getContext('2d');if(!ctx)return c.toDataURL().length>1000;let d=ctx.getImageData(0,0,c.width,c.height).data;let n=0;for(let i=3;i<d.length;i+=4)if(d[i])n++;return n>100;});assert.ok(painted,'boss canvas has visible pixels');await a.page.locator('[data-foe-loading]').waitFor({state:'hidden'});const buttons=duo?a.page.locator('.duo157-actions button'):a.page.locator('.battle098-actions button');for(const b of await buttons.all()){const box=await b.boundingBox();if(!box)continue;const view=a.page.viewportSize();assert.ok(box.width>=36&&box.height>=36&&box.x>=-1&&box.x+box.width<=view.width+1&&box.y>=0&&box.y+box.height<=view.height+1,JSON.stringify(box));}return canvas;}
async function freeze(a,canvas){const p=a.page;await p.evaluate(()=>window.__leshyProof.emit('deactivated'));await p.waitForFunction(()=>document.documentElement.hasAttribute('data-shron-background'));const before=await canvas.evaluate(c=>c.toDataURL());const heroHash=await p.locator('.hero179d-canvas').evaluateAll(cs=>cs.map(c=>c.toDataURL()));await p.waitForTimeout(500);assert.deepEqual(await p.locator('.hero179d-canvas').evaluateAll(cs=>cs.map(c=>c.toDataURL())),heroHash,'hidden hero canvas kept painting');assert.equal(await canvas.evaluate(c=>c.toDataURL()),before,'background kept painting');await p.evaluate(()=>window.__leshyProof.emit('activated'));await p.waitForFunction(()=>!document.documentElement.hasAttribute('data-shron-background'));await p.waitForFunction(({before,duo})=>{let c=document.querySelector(duo?'[data-coop157-canvas] canvas':'canvas[data-leshy179-atlas=ready]');return c&&c.toDataURL()!==before;},{before,duo:await canvas.evaluate(c=>!!c.closest('[data-coop157-canvas]'))},{timeout:5000});}
async function observe(a){for(const clip of await a.page.evaluate(()=>[...window.__leshyProof.clips]))a.clips.add(clip);for(const pose of await a.page.evaluate(()=>[...window.__leshyProof.heroPoses]))a.heroPoses.add(pose);}
function soloChoice(b){const legal=b.actions.filter(a=>a.enabled!==false).map(a=>a.id),i=b.enemy.intent.id;let want;
 if(b.player.rooted)want=['flank','heavy','guard'];else if(i==='rest'&&b.player.hp<55&&legal.includes('field_wrap'))want=['field_wrap','guard'];else if(i==='rest'||b.opening&&!heavy.has(i)&&i!=='leshy_root_grab')want=['heavy','attack','guard'];else want=['guard','cover','flank','dodge','lure'].filter(x=>counter[i]?.includes(x)).concat('guard');
 return want.find(x=>legal.includes(x))||legal.find(x=>x!=='retreat');}
async function replay(a,revision,action,expected){const r=await api.post(authPath+'/command',{headers:a.headers,data:{revision,action}});assert.ok(r.ok(),await r.text());assert.equal((await r.json()).revision,expected);}
async function record(a,name){const cd=a.cdp,dir=join(folder,name+'-frames'),frames=[];mkdirSync(dir,{recursive:true});const listener=f=>{const filename='frame-'+String(frames.length).padStart(6,'0')+'.jpg';writeFileSync(join(dir,filename),Buffer.from(f.data,'base64'));frames.push({file:filename,at:f.metadata.timestamp});void cd.send('Page.screencastFrameAck',{sessionId:f.sessionId}).catch(()=>{})};cd.on('Page.screencastFrame',listener);await cd.send('Page.startScreencast',{format:'jpeg',quality:84,everyNthFrame:2});return async()=>{await cd.send('Page.stopScreencast');cd.off('Page.screencastFrame',listener);writeFileSync(join(dir,'timestamps.json'),JSON.stringify(frames));};}

const newItems=['smith_hammer','amber_ward_talisman','forest_snare'];
const expected=['ridge_wind_cloak','rawhide_satchel',...newItems].sort();
async function accessories(a,state){
 const kit=state.battle?.renderKit;assert.ok(kit,'actual battle renderKit missing');
 const worn=kit.visualAccessories;
 assert.deepEqual(worn.map(x=>x.code).sort(),expected,'server visual accessories');
 for(const x of worn)if(newItems.includes(x.code))assert.equal(x.slot,{smith_hammer:'BELT',amber_ward_talisman:'NECK',forest_snare:'TRAP'}[x.code]);
 await a.page.waitForFunction(({preset,expected})=>{const owner=document.querySelector('[data-hero-preset="'+preset+'"][data-hero-render="skeletal179d"]');return JSON.stringify(owner?.getAttribute('data-hero-accessories')?.split(',').sort())===JSON.stringify(expected)},{preset:a.preset,expected});
}
async function attempt(width,gender,preset,mode='full'){
 const a=await client(await create(width,gender,preset,mode));
 await arrive(a);a.before=await get(a,'/hut/snapshot');assert.equal(a.before.me.appearance.preset,preset);assert.equal(a.before.me.avatar_variant,3);
 for(const code of newItems)assert.ok(actualKit(a).includes(code),'seed canonical equipped item missing');
 let state=await click(a,'fight_leshy');assert.equal(state.step,'battle');
 await canvasReady(a);await verifyRig(a,preset,actualKit(a));await accessories(a,state);
 let stop=process.env.SHR185_RECORD==='1'?await record(a,preset+'-'+mode):null;
 await snap(a,preset+'-'+mode+'-start');const memory=[await metric(a,preset+'-start')],turns=[];
 for(let n=0;n<(mode==='fall'?16:4)&&state.step==='battle';n++){
  const actions=state.battle.actions.filter(x=>x.enabled!==false).map(x=>x.id);const choice=(mode==='fall'?['attack','guard']:n===0?['heavy','attack','guard']:n===1?['dodge','flank','guard']:n===2?['guard','defend','attack']:['attack','heavy','guard']).find(x=>actions.includes(x));assert.ok(choice);
  state=await click(a,choice,true);turns.push({choice,step:state.step,hp:state.battle?.player?.hp});
  if(state.step==='battle'){await accessories(a,state);await a.page.waitForTimeout(900);await snap(a,preset+'-'+choice+'-'+n);await observe(a);}
 }
 if(mode==='fall'){
  assert.equal(state.step,'paused');assert.equal(state.sparks153.sparks,4);assert.ok(state.lifeOutcome153?.lost_spark);
  await a.page.locator('.hero179d-canvas[data-hero-pose=death]').waitFor({timeout:2500});await observe(a);await snap(a,preset+'-fall');
 }else{
  if(state.step==='battle'){state=await click(a,'retreat',true);assert.equal(state.step,'paused');}
  assert.equal(state.sparks153.sparks,5,'real movement checks must not lose spark in ordinary gear');
  await observe(a);
 }
 await soloArt(a).waitFor({state:'detached'});await a.page.locator('.hero179d-canvas').waitFor({state:'detached'});memory.push(await metric(a,preset+'-closed'));if(stop)await stop();
 assert.deepEqual(a.errors,[]);assert.deepEqual(a.assets,[]);
 const observed=[...a.heroPoses];assert.ok(observed.some(x=>/:(attack|heavy|side|guard|shieldGuard|dodge|hurt|death)$/.test(x)),JSON.stringify(observed));
 assert.equal(memory[1].heroBackstoreBytes,0);assert.equal(memory[1].heroCanvases,0);
 results.push({preset,width,mode,turns,poses:observed,serverProjection:expected,memory,errors:a.errors,assetErrors:a.assets});writeFileSync(join(folder,'report.json'),JSON.stringify(results,null,2));await a.ctx.close();
}
const ds=async a=>(await get(a,'/coop157')).session;
async function duoSend(a,action){
 const btn=stage(a).locator('[data-coop157-action="'+action+'"]');
 if(action==='retreat')await btn.click();
 const pending=a.page.waitForResponse(r=>r.request().method()==='POST'&&new URL(r.url()).pathname==='/coop157/command'&&r.request().postDataJSON().action===action);
 await btn.click();const res=await pending;assert.ok(res.ok(),await res.text());return (await res.json()).session;
}
async function duoReady(viewer,actors){
 const field=viewer.page.locator('.duo157-field');await field.waitFor();
 // Native Pixi and approved Leshy postcard are both valid. Text-only and
 // failed canvas are not accepted; software Chromium may select light.
 const type=await viewer.page.waitForFunction(()=>{
  const f=document.querySelector('.duo157-field');if(!f)return false;
  if(Number(f.dataset.coop157Art)&1){const canvas=f.querySelector('[data-coop157-canvas] canvas');if(canvas&&canvas.width>0&&canvas.height>0)return 'native'}
  const p=f.querySelector('canvas[data-leshy179-atlas="ready"]');if(p&&p.width>0&&p.height>0&&!p.hidden)return 'postcard';
  return false;
 });
 await field.locator('[data-foe-loading]').waitFor({state:'hidden'});
 for(const a of actors){await verifyRig(viewer,a.preset,actualKit(a));const kit=field.locator('[data-hero-preset="'+a.preset+'"][data-hero-render="skeletal179d"]');await kit.evaluate(async e=>{let till=performance.now()+14000;while(performance.now()<till){let d=e.dataset;let codes=(d.heroAccessories||"").split(",").sort().join(",");if(codes==="amber_ward_talisman,forest_snare,rawhide_satchel,ridge_wind_cloak,smith_hammer"&&d.heroCoat==="hide_coat"&&d.heroShoes==="marsh_boots")return;await new Promise(r=>setTimeout(r,100))}throw Error("Incomplete duo projection: "+JSON.stringify(e.dataset))});}
 await verifyText(viewer);return await type.jsonValue();
}
async function duo(){
 const actors=[await create(320,'female','preset_f_craftsman_0'),await create(390,'female','preset_f_leatherworker_0')];
 python('qa/leshy179d_seed.py','team',...actors.map(a=>a.id));
 const [A,B]=await Promise.all(actors.map(client));
 for(const a of actors){await arrive(a);a.before=await get(a,'/hut/snapshot')}
 await Promise.all(actors.map(a=>a.page.waitForFunction(()=>window.__leshyProof.sockets.some(s=>s.readyState===1))));
 await A.page.locator('[data-coop157-invite-open]').click();
 const req=A.page.waitForResponse(r=>r.request().method()==='POST'&&new URL(r.url()).pathname==='/coop157/invite');await A.page.locator('[data-coop157-invite="'+B.id+'"]').click();assert.ok((await req).ok());
 await stage(B).locator('[data-coop157-action="accept"]').waitFor();await duoSend(B,'accept');await Promise.all(actors.map(a=>a.page.locator('[data-coop157-status="active"]').waitFor()));
 const rendering=await Promise.all(actors.map(a=>duoReady(a,actors)));const init=await ds(A);
 for(const a of actors){const h=init.heroes.find(x=>x.id===a.id);assert.equal(h.art.preset,a.preset);assert.equal(h.art.model,'female');assert.equal(h.renderKit.weapon.code,'ember_brand');assert.equal(h.renderKit.shield.code,'bark_buckler');assert.deepEqual(h.renderKit.visualAccessories.map(x=>x.code).sort(),expected);await snap(a,'duo-start-'+a.width)}
 let stop=process.env.SHR185_RECORD==='1'?await record(B,'duo184'):null;
 const round=init.round,hp=init.enemyHp;
 await B.page.reload({waitUntil:'domcontentloaded'});await stage(B).locator('[data-coop157-action]').first().waitFor();await duoReady(B,actors);const reload=await ds(B);assert.equal(reload.id,init.id);assert.equal(reload.round,round);assert.equal(reload.enemyHp,hp);await snap(B,'duo-reconnected');
 const turns=[];for(let i=0;i<2;i++){
  const view=await ds(A),a=actors[i],b=actors[1-i];
  await Promise.all([duoSend(a,'attack'),duoSend(b,'distract')]);const next=await ds(A);assert.ok(next.round>view.round);assert.ok(next.enemyHp<view.enemyHp,JSON.stringify({before:view.enemyHp,after:next.enemyHp}));turns.push({actor:a.preset,round:next.round,before:view.enemyHp,after:next.enemyHp});await wait(850);await snap(B,'duo-attack-'+i);
 }
 await Promise.all(actors.map(a=>duoSend(a,'retreat')));const final=await ds(A);assert.equal(final.status,'retreated');
 for(const a of actors){await snap(a,'duo-retreat-'+a.width);await stage(a).locator('[data-coop157-continue]').click();await stage(a).waitFor({state:'hidden'});await a.page.locator('.hero179d-canvas').first().waitFor({state:'detached'});assert.equal((await get(a)).step,'paused');assert.deepEqual(a.errors,[]);assert.deepEqual(a.assets,[])}
 if(stop)await stop();const report={kind:'duo',presets:actors.map(x=>x.preset),widths:actors.map(x=>x.width),rendering,reconnected:{round,enemyHp:hp},turns,status:final.status,physicalIPhone:false};results.push(report);writeFileSync(join(folder,'report.json'),JSON.stringify(results,null,2));await Promise.all(actors.map(x=>x.ctx.close()));
}

try{
 if(process.env.SHR185_DUO_ONLY!=='1'){
 for(const [width,gender,preset] of [[320,'male','preset_m_wanderer_0'],[375,'female','preset_f_scout_0'],[390,'male','preset_m_hunter_0'],[402,'female','preset_f_fisher_0'],[390,'female','preset_f_herbalist_0'],[430,'male','preset_m_guardsman_0'],[390,'male','preset_m_fisherman_0'],[375,'female','preset_f_craftsman_0'],[402,'female','preset_f_leatherworker_0']]){
  if(process.env.SHR185_PRESET&&!process.env.SHR185_PRESET.split(',').includes(preset))continue;
  await attempt(width,gender,preset);
 }
 if(process.env.SHR185_FALL==='1')await attempt(390,'female','preset_f_leatherworker_0','fall');}
 if(process.env.SHR185_DUO!=='0')await duo();
 console.log(JSON.stringify({passed:true,results:results.map(x=>x.kind==='duo'?x:({preset:x.preset,mode:x.mode,poses:x.poses})),physicalIPhone:false}));
}catch(e){writeFileSync(join(folder,'failure.json'),JSON.stringify({error:String(e),results},null,2));for(const [i,c] of contexts.entries())for(const p of c.pages())await p.screenshot({path:join(folder,'failure-'+i+'.png')}).catch(()=>{});throw e;}
finally{for(const c of contexts)await c.close().catch(()=>{});await browser.close();await api.dispose();}
