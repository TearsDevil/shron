/** Native signed UX179 smoke: five phone sizes, old/candidate builds, real commands.
 * Fixture only selects already-admitted encountered event, not an outcome.
 * Chromium emulation, NOT a physical iPhone test. */
import assert from 'node:assert/strict';
import {createHmac,randomInt} from 'node:crypto';
import {mkdirSync,writeFileSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import {join} from 'node:path';
import {request,chromium} from 'playwright-core';
const db=new URL(process.env.DATABASE_URL), bot='123456:LOCAL_TEST_BOT';
assert.equal(db.hostname,'127.0.0.1');assert.equal(db.pathname,'/shron_mire063_ridge067');assert.equal(db.search,'');assert.equal(process.env.APP_ENV,'development');assert.equal(process.env.BOT_TOKEN,bot);
const base='http://127.0.0.1:'+Number(process.env.SHR179UX_PORT||58482),folder=process.env.SHR179UX_PROOF||'/tmp/shr179ux-proof';
const baseline=process.env.SHR179UX_BASELINE==='1';mkdirSync(folder,{recursive:true});
const binary=process.env.CHROME||await (await import('@sparticuz/chromium')).default.executablePath();
const browser=await chromium.launch({executablePath:binary,args:['--no-sandbox','--disable-dev-shm-usage','--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader']});
const api=await request.newContext({baseURL:base}), report=[];
for(const [width,height] of [[320,568],[375,812],[390,844],[402,874],[430,932]].filter(([w])=>!process.env.SHR179UX_WIDTH||+process.env.SHR179UX_WIDTH===w)){
 const tg=1791000000+randomInt(1,8000000),init=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:tg,first_name:'Ива'})});
 init.set('hash',createHmac('sha256',createHmac('sha256','WebAppData').update(bot).digest()).update([...init].sort().map(([k,v])=>k+'='+v).join('\n')).digest('hex'));
 const auth=await api.post('/auth/telegram',{data:{init_data:init.toString()}});assert.ok(auth.ok(),await auth.text());const {snapshot,access_token}=await auth.json();const headers={Authorization:'Bearer '+access_token};
 const seed=mode=>execFileSync('python',['qa/ux179_seed.py',snapshot.me.id,String(tg),String(width),mode],{stdio:'pipe'});seed('home');
 const get=async path=>{const r=await api.get(path,{headers});assert.ok(r.ok(),await r.text());return r.json();};
 const ctx=await browser.newContext({viewport:{width,height},isMobile:true,hasTouch:true,deviceScaleFactor:1,reducedMotion:'reduce'});
 const errors=[],assetErrors=[],writes=[],screens=[],results=[];
 await ctx.route('**/*',r=>new URL(r.request().url()).origin===base?r.continue():r.fulfill({body:''}));
 await ctx.addInitScript(data=>{Object.defineProperty(window,'Telegram',{configurable:true,get:()=>({WebApp:{initData:data,platform:'ios',ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}}}),set(){}});window.addEventListener('DOMContentLoaded',()=>{let s=document.documentElement.style;s.setProperty('--tg-safe-area-inset-top','32px');s.setProperty('--tg-content-safe-area-inset-top','12px');s.setProperty('--tg-content-safe-area-inset-bottom','21px');});},init.toString());
 const page=await ctx.newPage();page.setDefaultTimeout(16000);page.on('pageerror',e=>errors.push(e.message));page.on('response',r=>{if(new URL(r.url()).origin===base&&r.status()>=400&&(/\.(webp|png|jpg|jpeg)(?:\?|$)/i.test(r.url())||r.status()>=500))assetErrors.push([r.status(),r.url()]);});page.on('request',r=>{if(r.method()==='POST'&&new URL(r.url()).origin===base)writes.push([new URL(r.url()).pathname,r.postDataJSON()]);});
 let stopRecord;
 if(width===390&&!baseline&&process.env.SHR179UX_RECORD==='1'){
  const cdp=await ctx.newCDPSession(page),frames=[],dir=join(folder,'frames');mkdirSync(dir,{recursive:true});
  cdp.on('Page.screencastFrame',f=>{const name='frame-'+String(frames.length).padStart(6,'0')+'.jpg';writeFileSync(join(dir,name),Buffer.from(f.data,'base64'));frames.push({file:name,at:f.metadata.timestamp});void cdp.send('Page.screencastFrameAck',{sessionId:f.sessionId}).catch(()=>{});});await cdp.send('Page.startScreencast',{format:'jpeg',quality:84,everyNthFrame:2});stopRecord=async()=>{await cdp.send('Page.stopScreencast');writeFileSync(join(dir,'timestamps.json'),JSON.stringify(frames));};
 }
 async function capture(name,loc){
  if(loc){await loc.waitFor();await loc.evaluate(async el=>await Promise.race([Promise.all([...el.querySelectorAll('img')].filter(i=>{let b=i.getBoundingClientRect();return b.width>0&&b.height>0&&b.bottom>0&&b.top<innerHeight;}).map(i=>i.decode().catch(()=>{}))),new Promise(r=>setTimeout(r,1500))]));}
  const facts=await page.evaluate(()=>({documentOverflow:document.documentElement.scrollWidth>innerWidth+1,visibleDialogs:[...document.querySelectorAll('dialog[open],[role=dialog]')].filter(e=>{let b=e.getBoundingClientRect(),s=getComputedStyle(e);return b.width>0&&b.height>0&&s.visibility!=='hidden'&&s.display!=='none'&&!e.closest('[inert]');}).map(e=>[e.className,e.scrollWidth,e.clientWidth]),modalCount:document.querySelectorAll('dialog:modal').length,broken:[...document.images].filter(i=>{const b=i.getBoundingClientRect();return b.width>0&&b.height>0&&b.top<innerHeight&&b.bottom>0&&i.complete&&!i.naturalWidth;}).map(i=>i.src)}));
  screens.push({name,...facts});await page.screenshot({path:join(folder,width+'-'+name+'.png'),animations:'disabled'});if(stopRecord)await page.waitForTimeout(600);
  if(!baseline){assert.equal(facts.documentOverflow,false,name);assert.deepEqual(facts.broken,[],name);assert.deepEqual(facts.visibleDialogs.filter(([,scroll,width])=>scroll>width+2),[],name+' dialog overflow');}
 }
 const close=async loc=>{const x=loc.getByRole('button',{name:'Закрыть',exact:true});if(await x.isVisible())await x.click();else await loc.getByRole('button',{name:'Вернуться в игру',exact:true}).click();await loc.waitFor({state:'hidden'});};
 try{
  await page.goto(base,{waitUntil:'domcontentloaded'});await page.locator('.home .bag').waitFor();await capture('hut',page.locator('.hearth-scene'));
  const elder=page.getByRole('button',{name:'Борислав',exact:true});await elder.click();const voice=page.locator('[data-voice-scene="meet_borislav"]');if(!await voice.isVisible()){
    const special=page.getByRole('button',{name:'Поговорить о старой гати',exact:true});if(await special.isVisible())await special.click();
  }await voice.waitFor();await capture('borislav-parent');await voice.click();
  const dialog=page.locator('.voices072-dialog').filter({hasText:'Знакомство в избе'});await dialog.waitFor();assert.match(await dialog.innerText(),/Почему здесь нельзя гасить огонь/);await capture('borislav-hero',dialog);
  if(!baseline){assert.equal(await page.locator('dialog:modal').count(),1);const portrait=dialog.locator('[data-voice-portrait="player"]');await portrait.waitFor();assert.ok(await portrait.evaluate(i=>i.complete&&i.naturalWidth>0));assert.equal(await page.locator('[data-voice-suspended=true]').isVisible(),false);assert.equal(await dialog.getByRole('button',{name:'Закрыть',exact:true}).count(),1);}
  await dialog.getByRole('button',{name:'Дальше',exact:true}).click();await capture('borislav-answer',dialog);
  assert.match(await dialog.innerText(),/Борислав/);
  if(!baseline){assert.equal(await page.locator('dialog:modal').count(),1);await dialog.locator('[data-voice-portrait="npc"]').waitFor();}
  const rsp=page.waitForResponse(r=>new URL(r.url()).pathname==='/v072/voices'&&r.request().method()==='POST');await dialog.locator('[data-voice-choice="watch_note"]').click();assert.ok((await rsp).ok());await dialog.getByText('Вернуться в игру',{exact:true}).waitFor();await capture('borislav-confirmed',dialog);if(!baseline){assert.equal(await dialog.getByRole('button',{name:'Закрыть',exact:true}).count(),0);assert.equal(await dialog.getByRole('button',{name:'Вернуться в игру',exact:true}).count(),1);}await close(dialog);if(!baseline)assert.equal(await voice.evaluate(el=>document.activeElement===el),true);
  // Prior panel must be restored, then explicit close returns to the scene.
  const parent=page.getByRole('dialog',{name:'Борислав'});if(await parent.isVisible()){await capture('borislav-restored',parent);await close(parent);}
  else{const mire=page.locator('.mire-talk,.mire-conversation');if(await mire.isVisible())await close(mire);}
  if(await voice.isVisible()){const x=page.getByRole('button',{name:'Закрыть',exact:true});if(await x.count()===1)await x.click();}
  await page.reload({waitUntil:'domcontentloaded'});await page.locator('.home .bag').waitFor();
  const bag=page.getByRole('dialog',{name:'Сумка и снаряжение'});await page.locator('.home .bag').click();await bag.waitFor();await capture('backpack',bag);
  await bag.getByRole('button',{name:'Снаряжение',exact:true}).click();await capture('equipment',bag);await close(bag);
  const chest=page.getByRole('dialog',{name:'Общий ларь',exact:true});await page.locator('.fixture.chest').click();await chest.waitFor();await capture('chest',chest);await close(chest);
  if(await page.locator('[data-campaign171-open]').isVisible()){
    await page.locator('[data-campaign171-open]').click();const book=page.getByRole('dialog',{name:'Летопись',exact:true});await capture('campaign-book',book);await close(book);
  }
  await page.locator('.home .book').click();const chronicle=page.getByRole('dialog',{name:'Летопись',exact:true});await capture('chronicle',chronicle);
  await chronicle.getByRole('button',{name:'Бестиарий',exact:true}).click();const bestiary=page.getByRole('dialog',{name:'Бестиарий',exact:true});await capture('bestiary',bestiary);await bestiary.getByRole('button',{name:'Закрыть бестиарий'}).click();await bestiary.waitFor({state:'hidden'});
  const community=page.getByRole('dialog',{name:'Община',exact:true});await page.locator('.home .hut').click();await capture('community',community);
  await community.getByRole('button',{name:'Обмен',exact:true}).click();await capture('peddler',page.getByRole('region',{name:'Лавка коробейника',exact:true}));await close(community);
  await page.locator('.fixture.hatch_stand').click();await page.locator('.workshop button.workbench').waitFor();await page.locator('.workshop button.workbench').click();const bench=page.getByRole('dialog',{name:/^Верстак/});await capture('workbench',bench);await close(bench);
  await page.locator('.fixture.stairs').click();await page.locator('.home .map').waitFor();

  await page.locator('.home .map').click();const map=page.getByRole('dialog',{name:'Живая карта долины'});await map.waitFor();await capture('map',map);
  await map.locator('[data-area="overgrown_edge"].world093__point').click();const loc=map.locator('[data-area-sheet="overgrown_edge"]');await loc.waitFor();await capture('location',loc);await map.locator('[data-map-resource163]').first().click();const resource=page.locator('[data-map-resource-card163]');await capture('resource',resource);await resource.getByRole('button',{name:'Закрыть сведения о материале'}).click();await loc.waitFor();
  await map.locator('[data-map-action="depart-side"]').first().click();const travel=page.locator('.travel094');await travel.waitFor();await capture('journey-start',travel);
  // Select an encountered event checkpoint but leave outcome to server RNG.
  for(const [event,choice] of [['OE_12','c2'],['OE_13','c1']]){
   seed(event);await page.reload({waitUntil:'domcontentloaded'});const action=page.locator('[data-travel094-action="'+choice+'"]');await action.waitFor();await capture(event+'-choice',travel);
   const before=await get('/v030/snapshot'),res=page.waitForResponse(r=>new URL(r.url()).pathname==='/v030/command'&&r.request().method()==='POST'&&r.request().postDataJSON().action===choice);await action.click();assert.ok((await res).ok());
   const receipt=page.locator('[data-decision-result163]');await receipt.waitFor();const after=await get('/v030/snapshot'),result=after.edge.decisionResult163;assert.ok(result.text&&result.changes.length);
   assert.equal(result.title,before.edge.event.title);assert.equal(result.id,await receipt.getAttribute('data-decision-result163'));await capture(event+'-result',receipt);
   if(!baseline)assert.doesNotMatch(result.text,/^Ты закончил действие[.!]?$/);
   await receipt.getByRole('button',{name:'Прочитать итог полностью'}).click();const reader=page.getByRole('dialog',{name:'Полный итог решения'});await reader.waitFor();assert.equal((await reader.locator('.decision163-text').textContent()).trim(),result.text.trim());await capture(event+'-reader',reader);await reader.getByRole('button',{name:'Закрыть итог решения'}).click();
   results.push({event,choice,text:result.text,changes:result.changes});await page.reload({waitUntil:'domcontentloaded'});await receipt.waitFor();assert.deepEqual((await get('/v030/snapshot')).edge.decisionResult163,result);
   if(event==='OE_12'){const key=travel.getByRole('button',{name:'Карта текущего пути',exact:true});await key.click();const p=page.getByRole('dialog',{name:'Карта текущего пути',exact:true});await capture('journey-map',p);await p.getByRole('button',{name:'Закрыть карту пути'}).click();}
  }
  await capture('journey-final',travel);
  const home=page.locator('[data-travel094-action="home"]');await home.waitFor();const returning=page.waitForResponse(r=>new URL(r.url()).pathname==='/v030/command'&&r.request().method()==='POST'&&r.request().postDataJSON().action==='home');await home.click();assert.ok((await returning).ok());const returned=page.getByRole('dialog',{name:'Вернулся в схрон'});await returned.waitFor();await capture('return',returned);const final=await get('/v030/snapshot');assert.equal(final.edge,null);assert.ok(final.returnSummary);await close(returned);
  assert.deepEqual(errors,[]);if(!baseline)assert.deepEqual(assetErrors,[]);if(stopRecord)await stopRecord();report.push({width,height,screens,results,writes:writes.filter(x=>['/v030/command','/v072/voices'].includes(x[0])).length,errors,assetErrors});
 }catch(e){await page.screenshot({path:join(folder,width+'-failure.png')}).catch(()=>{});if(stopRecord)await stopRecord().catch(()=>{});report.push({width,height,screens,results,errors,assetErrors,failure:String(e)});if(!baseline){writeFileSync(join(folder,'report.json'),JSON.stringify(report,null,2));throw e;}console.error(width,e);}
 finally{await ctx.close();writeFileSync(join(folder,'report.json'),JSON.stringify(report,null,2));}
}
await browser.close();await api.dispose();console.log(JSON.stringify({emulation:'Chromium; physical iPhone not verified',baseline,report:report.map(({width,screens,results,failure,errors,assetErrors})=>({width,screens:screens.length,results:results.length,failure,errors,assetErrors}))}));
