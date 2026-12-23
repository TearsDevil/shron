/** Signed candidate UI checks only, no claim of art or physical iPhone QA. */
import assert from 'node:assert/strict';
import {createHmac,randomInt} from 'node:crypto';
import {execFileSync} from 'node:child_process';
import {request,chromium} from 'playwright-core';
const origin='http://127.0.0.1:'+(process.env.SHRON_UI096_PORT||58448),bot='123456:LOCAL_TEST_BOT';
const db=new URL(process.env.DATABASE_URL);
assert.equal(db.hostname,'127.0.0.1');assert.equal(db.pathname,'/shron_mire063_ridge067');
assert.equal(process.env.APP_ENV,'development');assert.equal(process.env.BOT_TOKEN,bot);
const api=await request.newContext({baseURL:origin});
const browser=await chromium.launch({executablePath:process.env.CHROME||'/usr/bin/chromium',args:['--no-sandbox','--disable-dev-shm-usage','--enable-unsafe-swiftshader']});
try {
 for(const [width,height] of [[320,568],[390,844]]){
  const init=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:1790000000+randomInt(1,900000),first_name:'Ива'})});
  init.set('hash',createHmac('sha256',createHmac('sha256','WebAppData').update(bot).digest()).update([...init].sort().map(([k,v])=>k+'='+v).join('\n')).digest('hex'));
  const r=await api.post('/auth/telegram',{data:{init_data:init.toString()}});
  assert.ok(r.ok(),await r.text());const {snapshot,access_token}=await r.json();
  execFileSync('python',['qa/shrine178_seed.py',snapshot.me.id,String(JSON.parse(init.get('user')).id),String(width)],{stdio:'pipe'});
  execFileSync('python',['qa/leshy179_seed.py',snapshot.me.id],{stdio:'pipe'});
  const headers={Authorization:'Bearer '+access_token};
  const get=async path=>{const r=await api.get(path,{headers});assert.ok(r.ok(),await r.text());return r.json();};
  const state=()=>get('/v179/leshy');
  const ctx=await browser.newContext({viewport:{width,height},isMobile:true,hasTouch:true,deviceScaleFactor:1});
  try {
   await ctx.route('**/*',route=>new URL(route.request().url()).origin===origin?route.continue():route.fulfill({body:''}));
   await ctx.addInitScript(data=>{Object.defineProperty(window,'Telegram',{configurable:true,get:()=>({WebApp:{initData:data,platform:'ios',ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}}}),set(){}})},init.toString());
   const page=await ctx.newPage();page.setDefaultTimeout(20000);const errors=[],art=[];
   page.on('pageerror',e=>errors.push(e.message));page.on('request',r=>{if((r.url().includes('/assets/live179/')||r.url().includes('/hero179c/')||r.url().includes('/hero179d/')||r.url().includes('/hero179r1-coat/')||r.url().includes('/hero179r1-shoes/')||r.url().includes('/hero179r1-accessories/')))art.push(r.url())});
   await page.goto(origin+'/');
   const snap=await get('/v030/snapshot'),goal=snap.campaign171.goal;
   assert.equal(goal.kind,'leshy179');
   const btn=page.locator('[data-goal141="'+goal.id+'"]');
   await btn.waitFor();await btn.click();
   const main=page.locator('main[data-leshy179-step]');
   if(goal.mapId!=='shelter'){await page.locator('[data-map-action="open-leshy179"]').click();}
   await main.waitFor();
   for(const action of ['protect','depart_leshy','track_trees','speak_border','fight_leshy']){
    const button=main.locator('[data-leshy179-action="'+action+'"]');
    await button.click();
    await main.locator('[data-leshy179-action="'+action+'"]').waitFor({state:'detached'});
   }
   await page.locator('main[data-leshy179-step="battle"]').waitFor();
   const v=await state();
   assert.equal(v.battle.enemy.id,'leshy_bonebreaker');
   assert.match(await main.innerText(),/Графика кандидата отключена/i);
   assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);
   await page.reload();await page.locator('main[data-leshy179-step="battle"]').waitFor();
   assert.deepEqual(art,[]);assert.deepEqual(errors,[]);
   console.log(width+'×'+height+': signed native chapter, battle/reload, no asset request/substitution; candidate only');
  } finally {await ctx.close();}
 }
} finally {await browser.close();await api.dispose();}
