import assert from "node:assert/strict";
import {mkdirSync} from "node:fs";
import {join} from "node:path";
import {chromium} from "playwright-core";

const base=new URL(process.env.SHRON_MOBILE_URL??"http://127.0.0.1:5173");
const db=new URL(process.env.DATABASE_URL);
assert.equal(base.hostname,"127.0.0.1");
assert.equal(db.hostname,"127.0.0.1");
assert.match(db.pathname,/^\/shron_combat062(?:_[a-z0-9]+)*$/);
assert.equal(process.env.APP_ENV,"development");
const shots=process.argv[2];
if(shots)mkdirSync(shots,{recursive:true});
const binary=process.env.CHROME?{args:[],executablePath:async()=>process.env.CHROME}:(await import("@sparticuz/chromium")).default;
const browser=await chromium.launch({executablePath:await binary.executablePath(),args:[...binary.args,"--no-sandbox"]});
const foes={"bog_wraith":"Болотник","mavka":"Мавка","pilot_leech":"Пиявочник","pilot_marsh_hunter":"Топяной ловчий"};
try{
 for(const [width,height] of [[320,568],[390,844],[402,874]]){
  const page=await browser.newPage({viewport:{width,height},deviceScaleFactor:1,isMobile:true,hasTouch:true});
  const errors=[];
  page.on("pageerror",e=>errors.push(e.message));
  page.on("response",r=>{if(r.status()>=400&&r.url().includes("/art/"))errors.push(r.url());});
  page.setDefaultTimeout(16000);
  const loaded=new Set();
  page.on("response",r=>{if(r.status()>=200&&r.status()<400&&r.url().includes("/e3/")&&new URL(r.url()).pathname.endsWith(".webp")&&!new URL(r.url()).searchParams.has("import"))loaded.add(new URL(r.url()).pathname);});
  const call=async(action,button)=>{const [r]=await Promise.all([
    page.waitForResponse(r=>r.url().endsWith("/v061/combat/command")&&r.request().postDataJSON().action===action),
    button.click()
  ]);assert.equal(r.status(),200,await r.text());return r.json();};
  const shot=async name=>{if(shots&&width===390)await page.screenshot({path:join(shots,name+".png")});};
  await page.goto(new URL("/combat061.html",base).href);
  for(const [id,name] of Object.entries(foes)){
   await page.locator(`input[name="enemy-profile"][value="${id}"]`).check();
   await page.getByRole("heading",{name,exact:true}).waitFor();
   if(id==="bog_wraith")await shot("arena-prep");
   const state=await call("start",page.getByRole("button",{name:"Начать бой",exact:true}));
   assert.equal(state.enemy.id,id); assert.equal(state.enemy.name,name);
   await page.locator(".combat-stage[data-render=pixi]").waitFor();
   // Initial art plus all four frames for the selected foe, none from later foes.
   const deadline=Date.now()+10000;
   const frames=()=>[...loaded].filter(path=>path.includes("/e3/"+id+"-"));
   // Worker-decoded Pixi textures appear in Playwright's network events, not
   // necessarily in the main window's PerformanceResourceTiming buffer.
   while(frames().length<4&&Date.now()<deadline)await new Promise(resolve=>setTimeout(resolve,80));
   assert.equal(frames().length,4,`preload ${id}: ${frames()}`);
   const size=await page.locator(".combat-shell").evaluate(el=>[el.clientHeight,el.scrollHeight,el.clientWidth,el.scrollWidth]);
   assert.ok(size[1]<=size[0]+1&&size[3]<=size[2]+1,JSON.stringify(size));
   await shot(id);
   if(id==="pilot_leech"){
    const guard=page.locator('[data-action="guard"]');
    await call("guard",guard);
    await page.getByText(/ядовитый бросок/i).waitFor();
    await page.reload();
    await page.getByText(/ядовитый бросок/i).waitFor();
    assert.equal(await page.locator(".combat-reaction").count(),0);
    await call("attack",page.locator('[data-action="attack"]'));
    await page.locator('.combat-reaction[data-event="damage"][data-side="hero"]').waitFor();
    const hit=await page.locator('.combat-reaction[data-event="damage"][data-side="hero"]').boundingBox();
    const stage=await page.locator(".combat-theater").boundingBox();
    assert.ok(hit&&stage&&hit.y>=stage.y+stage.height,"reaction covers arena");
    await shot("arena-feedback");
    await page.locator(".combat-reaction").waitFor({state:"hidden"});
   }
   await call("retreat",page.locator('[data-action="retreat"]'));
   await page.getByRole("button",{name:"Подготовиться снова"}).click();
  }
  assert.deepEqual(errors,[]);
  console.log(`${width}x${height}: all 4 E3 foes, gameplay, reconnect and non-overlap`);
  await page.close();
 }
}finally{await browser.close();}
