/** Limited signed UI regression on pre-opened basement floors, not a repeat
 * of the entire SHR-DEV-176 acceptance. Existing prior-save fixture only. */
import assert from 'node:assert/strict';
import {createHmac,randomInt} from 'node:crypto';
import {mkdirSync,writeFileSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import {join} from 'node:path';
import {request,chromium} from 'playwright-core';
const db=new URL(process.env.DATABASE_URL),bot='123456:LOCAL_TEST_BOT';assert.equal(db.hostname,'127.0.0.1');assert.equal(db.pathname,'/shron_mire063_ridge067');assert.equal(db.search,'');assert.equal(process.env.APP_ENV,'development');assert.equal(process.env.BOT_TOKEN,bot);
const base='http://127.0.0.1:'+Number(process.env.SHR179UX_PORT||58482),folder=process.env.SHR179UX_PROOF||'/tmp/shr179ux-floors';mkdirSync(folder,{recursive:true});
const browser=await chromium.launch({executablePath:process.env.CHROME,args:['--no-sandbox','--disable-dev-shm-usage','--enable-unsafe-swiftshader']});const api=await request.newContext({baseURL:base});
try{
 const tg=1792000000+randomInt(1,8000000),init=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:tg,first_name:'Яромир'})});init.set('hash',createHmac('sha256',createHmac('sha256','WebAppData').update(bot).digest()).update([...init].sort().map(([k,v])=>k+'='+v).join('\n')).digest('hex'));
 const auth=await api.post('/auth/telegram',{data:{init_data:init.toString()}});assert.ok(auth.ok(),await auth.text());const {snapshot,access_token}=await auth.json();const headers={Authorization:'Bearer '+access_token};execFileSync('python',['qa/shrine178_seed.py',snapshot.me.id,String(tg),'390'],{stdio:'pipe'});
 const ctx=await browser.newContext({viewport:{width:390,height:844},isMobile:true,hasTouch:true,deviceScaleFactor:1,reducedMotion:'reduce'});await ctx.route('**/*',r=>new URL(r.request().url()).origin===base?r.continue():r.fulfill({body:''}));await ctx.addInitScript(data=>{Object.defineProperty(window,'Telegram',{configurable:true,get:()=>({WebApp:{initData:data,platform:'ios',ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}}}),set(){}});},init.toString());
 const page=await ctx.newPage(),errors=[],rooms=[];page.setDefaultTimeout(16000);page.on('pageerror',e=>errors.push(e.message));const get=async()=>{const r=await api.get('/v030/snapshot',{headers});assert.ok(r.ok(),await r.text());return r.json();};
 async function capture(room){const pane=page.locator(`[data-room174="${room}"]`);await pane.waitFor();await pane.locator('.layer').evaluate(i=>i.decode());assert.ok(await pane.locator('.layer').evaluate(i=>i.complete&&i.naturalWidth>0));assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);assert.equal((await get()).room,room);await page.screenshot({path:join(folder,'390-floor-'+room+'.png'),animations:'disabled'});rooms.push(room);}
 async function setRoom(action,loc){const res=page.waitForResponse(r=>new URL(r.url()).pathname==='/v030/command'&&r.request().method()==='POST'&&r.request().postDataJSON().action===action);await loc.click();assert.ok((await res).ok());}
 await page.goto(base,{waitUntil:'domcontentloaded'});await page.locator('.home .bag').waitFor();await setRoom('down',page.locator('.fixture.hatch_stand'));await capture('cellar_1');
 await setRoom('floor172:mark',page.locator('[data-floor172-object="rune_door172"]'));const down2=page.locator('[data-floor172-action="down2"]');await down2.waitFor();await setRoom('down2',down2);await capture('butchery_2');
 await setRoom('floor174:inspect',page.locator('[data-floor174-object="lower_hatch174"]'));const down3=page.locator('[data-floor174-action="down3"]');await down3.waitFor();await setRoom('down3',down3);await capture('smeltery_3');
 await setRoom('floor176:inspect',page.locator('[data-floor176-object="lower_hatch176"] .floor176-hit'));const down4=page.locator('[data-floor176-action="down4"]');await down4.waitFor();await setRoom('down4',down4);await capture('herbalist_4');
 await page.reload({waitUntil:'domcontentloaded'});await capture('herbalist_4');await setRoom('up4',page.getByRole('button',{name:'В плавильню',exact:true}));await capture('smeltery_3');assert.deepEqual(errors,[]);writeFileSync(join(folder,'floor-report.json'),JSON.stringify({rooms,errors},null,2));await ctx.close();
}finally{await api.dispose();await browser.close();}
