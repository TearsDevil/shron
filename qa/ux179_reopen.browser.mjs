/** Signed Chromium relative measurements only, no physical iPhone claim. */
import assert from 'node:assert/strict';
import {createHmac,randomInt} from 'node:crypto';
import {mkdirSync,writeFileSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import {join} from 'node:path';
import {request,chromium} from 'playwright-core';
const db=new URL(process.env.DATABASE_URL),bot='123456:LOCAL_TEST_BOT';assert.equal(db.hostname,'127.0.0.1');assert.equal(db.pathname,'/shron_mire063_ridge067');assert.equal(db.search,'');assert.equal(process.env.APP_ENV,'development');assert.equal(process.env.BOT_TOKEN,bot);
const base='http://127.0.0.1:'+Number(process.env.SHR179UX_PORT||58482),folder=process.env.SHR179UX_PROOF||'/tmp/shr179ux-reopen';mkdirSync(folder,{recursive:true});
const browser=await chromium.launch({executablePath:process.env.CHROME,args:['--no-sandbox','--disable-dev-shm-usage','--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader']});const api=await request.newContext({baseURL:base});
try{
 const tg=1793000000+randomInt(1,8000000),init=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:tg,first_name:'Ива'})});init.set('hash',createHmac('sha256',createHmac('sha256','WebAppData').update(bot).digest()).update([...init].sort().map(([k,v])=>k+'='+v).join('\n')).digest('hex'));
 const auth=await api.post('/auth/telegram',{data:{init_data:init.toString()}});assert.ok(auth.ok(),await auth.text());const {snapshot}=await auth.json();execFileSync('python',['qa/ux179_seed.py',snapshot.me.id,String(tg),'390','home'],{stdio:'pipe'});
 const ctx=await browser.newContext({viewport:{width:390,height:844},isMobile:true,hasTouch:true,deviceScaleFactor:1,reducedMotion:'reduce'});await ctx.route('**/*',r=>new URL(r.request().url()).origin===base?r.continue():r.fulfill({body:''}));await ctx.addInitScript(data=>{Object.defineProperty(window,'Telegram',{configurable:true,get:()=>({WebApp:{initData:data,platform:'ios',ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}}}),set(){}});},init.toString());
 const page=await ctx.newPage(),errors=[],assetErrors=[],samples=[],times=[];page.setDefaultTimeout(16000);page.on('pageerror',e=>errors.push(e.message));page.on('response',r=>{if(new URL(r.url()).origin===base&&r.status()>=400&&(/\.(webp|png|jpg|jpeg)(?:\?|$)/i.test(r.url())||r.status()>=500))assetErrors.push([r.status(),r.url()]);});
 const cdp=await ctx.newCDPSession(page);await cdp.send('Performance.enable');const start=performance.now();await page.goto(base,{waitUntil:'domcontentloaded'});await page.locator('.home .bag').waitFor();await page.locator('.hearth-scene .layer').evaluate(i=>i.decode());const startupMs=Math.round(performance.now()-start);
 async function sample(name){await cdp.send('HeapProfiler.collectGarbage');const perf=(await cdp.send('Performance.getMetrics')).metrics,dom=await cdp.send('Memory.getDOMCounters');samples.push({name,heapBytes:perf.find(x=>x.name==='JSHeapUsedSize')?.value,...dom,modalCount:await page.locator('dialog:modal').count()});}
 async function measured(name,trigger,content,close){const t=performance.now();await trigger.click();await content.waitFor();const ms=Math.round(performance.now()-t);await close.click();await content.waitFor({state:'hidden'});times.push({name,ms});}
 await sample('startup');
 const bag=page.getByRole('dialog',{name:'Сумка и снаряжение'}),map=page.getByRole('dialog',{name:'Живая карта долины'}),elder=page.getByRole('button',{name:'Борислав',exact:true});
 for(let k=1;k<=5;k++){
   await measured('bag-'+k,page.locator('.home .bag'),bag,bag.getByRole('button',{name:'Закрыть',exact:true}));
   await measured('map-'+k,page.locator('.home .map'),map,map.getByRole('button',{name:'Закрыть карту',exact:true}));
   await elder.click();const voice=page.locator('[data-voice-scene="meet_borislav"]');if(!await voice.isVisible()){const special=page.getByRole('button',{name:'Поговорить о старой гати',exact:true});if(await special.isVisible())await special.click();}const parent=voice.locator('xpath=ancestor::dialog[1]');await parent.waitFor();await voice.click();const dialog=page.getByRole('dialog',{name:'Знакомство в избе',exact:true});await dialog.waitFor();await dialog.getByRole('button',{name:'Закрыть',exact:true}).click();await dialog.waitFor({state:'hidden'});await parent.waitFor();const parentClose=parent.getByRole('button',{name:'Закрыть',exact:true});if(await parentClose.isVisible())await parentClose.click();else await parent.getByRole('button',{name:'Вернуться в игру',exact:true}).click();await sample('cycle-'+k);assert.equal(samples.at(-1).modalCount,0);
 }
 assert.deepEqual(errors,[]);assert.deepEqual(assetErrors,[]);writeFileSync(join(folder,'reopen-report.json'),JSON.stringify({startupMs,times,samples,errors,assetErrors,note:'Chromium emulation; post-GC renderer counters, not device GPU or physical iPhone'},null,2));await ctx.close();
}finally{await api.dispose();await browser.close();}
