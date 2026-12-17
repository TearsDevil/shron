import assert from "node:assert/strict";
import {execFileSync} from "node:child_process";
import {mkdirSync} from "node:fs";
import {chromium,request} from "playwright-core";

const root="http://127.0.0.1:5173";
const db=new URL(process.env.DATABASE_URL);
assert.ok(["localhost","127.0.0.1","[::1]"].includes(db.hostname));
assert.match(db.pathname,/^\/shron_combat062(?:_[a-z0-9]+)*$/);
assert.equal(process.env.APP_ENV,"development");
assert.match(process.env.ENABLE_COMBAT_062_INVENTORY,/^(true|1)$/);
const art=process.env.SHRON_MOBILE_SCREENSHOTS;
if(art)mkdirSync(art,{recursive:true});
const cli=process.env.CHROME?{args:[],executablePath:async()=>process.env.CHROME}:(await import("@sparticuz/chromium")).default;
const browser=await chromium.launch({executablePath:await cli.executablePath(),headless:true,args:[...cli.args,"--no-sandbox","--disable-dev-shm-usage"]});
const api=await request.newContext({baseURL:root});
const widths=[[320,568],[390,844],[402,874]];
try {
 for(const [width,height] of widths){
  const id=1700000000+Number(process.env.SHRON_FIXTURE_OFFSET??0)+width;
  const auth=await api.post("/api/auth/telegram",{data:{dev_tg_id:id,dev_name:"Ратибор (арена)"}});
  assert.equal(auth.status(),200,await auth.text());
  const token=(await auth.json()).access_token;
  const headers={Authorization:`Bearer ${token}`};
  const counts=mode=>execFileSync("python",["qa/combat062_fixture.py",mode,String(id)],{encoding:"utf-8"});
  counts("seed");
  const before=JSON.parse(counts("read"));
  const page=await browser.newPage({viewport:{width,height},deviceScaleFactor:1,isMobile:true,hasTouch:true});
  page.setDefaultTimeout(14000);
  const issues=[];
  page.on("pageerror",e=>issues.push(e.message));
  await page.addInitScript(id=>localStorage.setItem("shron_combat061_synthetic",String(id)),id);
  await page.goto(root+"/combat061.html");
  const prep=page.getByRole("region",{name:"Подготовка к бою"});
  await prep.getByRole("heading",{name:"Гатейник"}).waitFor();
  await prep.getByText("Копьё межи",{exact:true}).waitFor();
  await prep.getByRole("button",{name:/Взять:.*повязка/i}).click();
  await prep.getByRole("button",{name:/Взять:.*настой/i}).click();
  if(width===402){
   await prep.locator("label").filter({hasText:"Заслон"}).click();
   assert.ok(await prep.getByRole("radio").last().isChecked());
  }
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
  const go=prep.getByRole("button",{name:"Начать бой",exact:true});
  const bounds=await go.boundingBox();
  assert.ok(bounds&&bounds.y>=0&&bounds.y+bounds.height<=height+1,"Start stays visible on short screens");
  if(art)await page.screenshot({path:`${art}/Схрон-062-${width}-подготовка.png`,fullPage:true});
  await go.click();
  await page.locator(".combat-intent").waitFor();
  assert.deepEqual(JSON.parse(counts("read")),before,"Selecting and starting must not debit inventory");
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
  const hit=page.locator('[data-action="attack"]');
  for(let i=0;i<3;i++){
   const [answered]=await Promise.all([
     page.waitForResponse(r=>r.url().endsWith("/v061/combat/command")&&r.request().postDataJSON().action==="attack"),
     hit.click(),
   ]);
   assert.equal(answered.status(),200);
   const current=await (await api.get("/api/v061/combat",{headers})).json();
   if(current.player.hp<current.player.maxHp)break;
  }
  await page.locator(".combat-hit-report").waitFor();
  if(art&&width===390)await page.screenshot({path:`${art}/Схрон-062-${width}-реакция.png`});
  await page.locator('[data-action="use"]').click();
  const bag=page.getByLabel("Взятые припасы");
  const tonic=bag.getByRole("button",{name:/Знахарский настой/});
  await tonic.waitFor();
  assert.ok(await tonic.isEnabled());
  if(art&&width===390)await page.screenshot({path:`${art}/Схрон-062-${width}-припасы.png`});
  let sent;
  await page.route("**/v061/combat/command",async route=>{
   if(route.request().postDataJSON().action!=="use")return route.continue();
   sent=route.request().postDataJSON();
   const r=await route.fetch();
   assert.equal(r.status(),200,await r.text());
   await route.abort("connectionreset");
  });
  await tonic.click();
  const sync=page.getByRole("button",{name:"Сверить бой"});
  await sync.waitFor();
  assert.equal(sent.itemId,before.tonic.id);
  const replays=await Promise.all(Array.from({length:2},()=>api.post("/api/v061/combat/command",{headers,data:sent})));
  const [replayed,also]=await Promise.all(replays.map(r=>r.json()));
  assert.equal(replays[0].status(),200);
  assert.equal(replayed.revision,sent.revision+1);
  assert.deepEqual(also,replayed);
  const after=JSON.parse(counts("read"));
  assert.equal(after.tonic.quantity,before.tonic.quantity-1);
  assert.equal(after.field_wrap.quantity,before.field_wrap.quantity);
  await sync.click();
  await page.locator(".combat-intent").waitFor();
  await page.reload({waitUntil:"domcontentloaded"});
  await page.getByText(`Раунд ${replayed.round}`,{exact:true}).waitFor();
  if(art)await page.screenshot({path:`${art}/Схрон-062-${width}-бой.png`});
  await page.locator('[data-action="retreat"]').click();
  await page.getByRole("heading",{name:"Ты отошёл"}).waitFor();
  assert.deepEqual(JSON.parse(counts("read")),after,"Retreat must not debit selected unused supplies");
  await page.getByRole("button",{name:"Подготовиться снова"}).click();
  await prep.getByRole("heading",{name:"Гатейник"}).waitFor();
  await prep.getByRole("button",{name:/Взять:.*повязка/i}).waitFor();
  assert.deepEqual(issues,[]);
  console.log(width,height,"prep, inventory once, lost reply, reload and retreat OK");
  await page.close();
 }
}finally{await api.dispose();await browser.close()}
