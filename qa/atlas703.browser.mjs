import assert from 'node:assert/strict';
import {createHmac} from 'node:crypto';
import {execFileSync} from 'node:child_process';
import {writeFileSync,mkdirSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {join,dirname} from 'node:path';
import {chromium,request} from 'playwright-core';
import bin from '@sparticuz/chromium';
const origin=process.env.SHRON_ATLAS703_ORIGIN??'http://127.0.0.1:5183',bot='123456:LOCAL_TEST_BOT',out=process.env.SHRON_ATLAS703_PROOF??join(process.cwd(),'artifacts-atlas703'),stage=process.argv[2]??'after';
const db=new URL(process.env.DATABASE_URL);assert.equal(db.hostname,'127.0.0.1');assert.equal(db.pathname,'/shron_mire063_ridge067');assert.equal(db.search,'');assert.equal(new URL(origin).hostname,'127.0.0.1');assert.equal(process.env.APP_ENV,'development');assert.equal(process.env.BOT_TOKEN,bot);mkdirSync(out,{recursive:true});
assert.ok(['before','after'].includes(stage));
const api=await request.newContext({baseURL:origin});
function sign(id,name){const q=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id,first_name:name})});q.set('hash',createHmac('sha256',createHmac('sha256','WebAppData').update(bot).digest()).update([...q].sort().map(([k,v])=>k+'='+v).join('\n')).digest('hex'));return q.toString()}
const sM=sign(1701520001,'Яромир'),sF=sign(1701520002,'Мирослава');
async function auth(init_data){const r=await api.post('/auth/telegram',{data:{init_data}});assert.ok(r.ok(),await r.text());return r.json()}
const aM=await auth(sM),aF=await auth(sF);
const people=JSON.parse(execFileSync(process.env.PYTHON??'python',[fileURLToPath(new URL('./atlas703_seed.py',import.meta.url)),aM.snapshot.me.id,aF.snapshot.me.id],{encoding:'utf8'}));
const browser=await chromium.launch({executablePath:process.env.CHROME??await bin.executablePath(),args:[...(process.env.CHROME?['--no-sandbox','--disable-dev-shm-usage']:bin.args.filter(x=>x!=='--single-process')),'--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader']});
const results=[];
const approved041=new Set(['rags','smith_hammer','hide_coat','iron_cleaver','field_wrap','antivenom','tonic','whetstone_strap','hunter_spear','dried_catch','bone_hook','wolf_sinew','marsh_slime']);
const getSnapshot=async token=>{const r=await api.get('/hut/snapshot',{headers:{Authorization:'Bearer '+token}});assert.ok(r.ok(),await r.text());return r.json()};
const projection=s=>JSON.stringify([s.me.id,s.me.inventory.map(x=>[x.id,x.template_code,x.quantity,x.durability,x.equipped_slot]).sort(),s.hut.shared_storage]);
const prior=projection(await getSnapshot(aM.access_token));
async function session(signed,width,height){
 const c=await browser.newContext({viewport:{width,height},isMobile:true,hasTouch:true,deviceScaleFactor:1,reducedMotion:'reduce'}),p=await c.newPage();
 await c.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.fulfill({body:''}));
 await c.addInitScript(data=>{const h=new Map();const bridge={initData:data,platform:'ios',isActive:true,ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){},onEvent(n,f){if(!h.has(n))h.set(n,new Set());h.get(n).add(f)},offEvent(n,f){h.get(n)?.delete(f)}};Object.defineProperty(window,'Telegram',{configurable:true,get:()=>({WebApp:bridge}),set(){}})},signed);
 const errors=[],bad=[],posts=[];p.on('pageerror',e=>errors.push(e.message));p.on('response',r=>{if(r.url().startsWith(origin)&&r.status()>=400&&(/\.(webp|png|jpg|json)(?:\?|$)/i.test(r.url())||r.status()>=500))bad.push([r.status(),r.url()])});p.on('request',r=>{if(r.method()==='POST')posts.push(new URL(r.url()).pathname)});
 p.setDefaultTimeout(15000);await p.goto(origin,{waitUntil:'domcontentloaded'});await p.locator('.hearth-scene.layered.izba').waitFor();
 return {c,p,errors,bad,posts}
}
async function geometry(loc){
 const cells=loc.locator('.atlas-cell:visible');
 await cells.evaluateAll(async nodes=>{for(const n of nodes){const i=n.querySelector('img');if(i)await i.decode().catch(()=>{})}});
 return cells.evaluateAll(nodes=>nodes.map(n=>{
  const i=n.querySelector('img'),r=n.getBoundingClientRect(),q=i.getBoundingClientRect(),s=getComputedStyle(i),t=getComputedStyle(n),imgPos={left:q.left-r.left,top:q.top-r.top};
  const cellExpected=(parseInt(i.style.left)||0)/100;const rowExpected=(parseInt(i.style.top)||0)/100;
  const good=r.width>0&&r.height>0&&Math.abs(q.width/r.width-4)<.06&&Math.abs(q.height/r.height-5)<.06&&Math.abs(imgPos.left/r.width-cellExpected)<.06&&Math.abs(imgPos.top/r.height-rowExpected)<.06&&s.position==='absolute'&&t.overflow==='hidden';
  return {code:n.closest('[data-goods-code]')?.dataset.goodsCode??'empty-slot',crop:[r.width,r.height],sheet:[q.width,q.height],offset:[imgPos.left,imgPos.top],expected:[cellExpected,rowExpected],position:s.position,overflow:t.overflow,natural:[i.naturalWidth,i.naturalHeight],good}
 }))
}
async function record(session,label,loc,screenshot=true){
 const {p}=session;
 const imgs=loc.locator('.goods[data-goods-code] .socket>img:visible');
 for(let i=0;i<await imgs.count();i++){const img=imgs.nth(i);await img.scrollIntoViewIfNeeded();await img.evaluate(i=>i.decode().catch(()=>{}));}
 await loc.evaluate(e=>{e.scrollTop=0});
 const cells=await geometry(loc);
 const standalone=await loc.locator('.goods[data-goods-code] .socket>img:visible').evaluateAll(async nodes=>{
   await Promise.all(nodes.map(i=>i.decode().catch(()=>{})));return nodes.map(i=>({code:i.closest('[data-goods-code]').dataset.goodsCode,src:i.currentSrc,natural:[i.naturalWidth,i.naturalHeight]}));
 });
 const accepted=standalone.filter(x=>approved041.has(x.code));
 assert.ok(cells.length||accepted.length,label+' no visible item art');
 if(stage==='after'){
   assert.ok(accepted.every(x=>x.src.includes('/art041-approved/'+x.code+'.webp')&&x.natural[0]===512&&x.natural[1]===512),JSON.stringify({label,accepted}));
   if(label.startsWith('foreign'))for(const code of ['smith_hammer','hide_coat','iron_cleaver'])assert.ok(accepted.some(x=>x.code===code),label+' missing '+code);
   if(label==='bag320'){
    for(const code of approved041)assert.ok(accepted.some(x=>x.code===code),label+' missing '+code);
    assert.ok(cells.some(x=>x.code==='wild_game'),label+' lost legacy wild_game atlas');
    assert.ok(standalone.some(x=>x.code==='ember_brand'&&x.src.includes('/assets/0519/ember_brand.svg')));
   }
   if(label==='gear320')assert.ok(cells.some(x=>x.code==='empty-slot'),label+' no empty slot atlas geometry');
   assert.ok(!cells.some(x=>approved041.has(x.code)),JSON.stringify({label,cells}));
 }

 if(screenshot)await p.screenshot({path:out+'/'+stage+'-'+label+'.png'});
 results.push({label,cells,standalone:accepted,geometry:await p.evaluate(()=>({width:innerWidth,documentWidth:document.documentElement.scrollWidth})),errors:session.errors,bad:session.bad});
 if(stage==='after')assert.ok(cells.every(c=>c.good&&c.natural[0]===320&&c.natural[1]===400),JSON.stringify({label,cells}));
 console.log(stage,label,cells.map(c=>[c.code,c.good]))
}
try{
 const peer=await session(sF,390,844),viewer=await session(sM,390,844);
 const p=viewer.p;
 const subject=p.locator('[data-remote-character="'+people.female.id+'"]');await subject.waitFor();await subject.click();
 const dialog=p.locator('[data-remote-profile="'+people.female.id+'"]');await dialog.waitFor();
 const wanted=['smith_hammer','hide_coat','iron_cleaver'];for(const code of wanted)await dialog.locator('[data-goods-code="'+code+'"]').waitFor();
 await record(viewer,'foreign390',dialog);
 await p.setViewportSize({width:320,height:568});await p.waitForTimeout(200);await record(viewer,'foreign320',dialog);
 await dialog.getByRole('button',{name:'Закрыть',exact:true}).click();
 await p.locator('.home .bag').click();const bag=p.getByRole('dialog',{name:'Сумка и снаряжение'});await bag.getByRole('button',{name:'Снаряжение',exact:true}).click();await bag.locator('.kit').waitFor();await record(viewer,'gear320',bag);
 await bag.getByRole('button',{name:'Сумка',exact:true}).click();await record(viewer,'bag320',bag);
 await bag.getByRole('button',{name:'Закрыть',exact:true}).click();
 if(process.env.SHRON_ATLAS703_EXTENDED==='1'){
  for(let n=0;n<12;n++){
   const toast=p.locator('.wisdom266-toast');if(!await toast.isVisible())break;
   const reveal=toast.locator('.wisdom702-reveal');if(await reveal.isVisible())await reveal.click();
   const skip=toast.getByRole('button',{name:'Пропустить',exact:true});if(await skip.isVisible())await skip.click();else break;
   await p.waitForTimeout(120);
  }
  await p.locator('.fixture.chest').click();const chest=p.getByRole('dialog',{name:'Общий ларь'});await chest.waitFor();await record(viewer,'larder320',chest);
  await chest.getByRole('button',{name:'Закрыть',exact:true}).click();
 }
 assert.equal(projection(await getSnapshot(aM.access_token)),prior);
 assert.deepEqual(viewer.errors,[]);assert.deepEqual(viewer.bad,[]);
 if(stage==='after')assert.equal(results.length,process.env.SHRON_ATLAS703_EXTENDED==='1'?5:4);
 }finally{writeFileSync(out+'/'+stage+'.json',JSON.stringify(results,null,2));await browser.close();await api.dispose()}
