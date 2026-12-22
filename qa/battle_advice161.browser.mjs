/** Real signed disposable hunt and post-battle advice. Only the track roll is fixed by existing QA app. */
import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {execFileSync} from "node:child_process";
import {mkdirSync} from "node:fs";
import {chromium,request} from "playwright-core";
const origin="http://127.0.0.1:58087", bot="123456:LOCAL_TEST_BOT";
const db=new URL(process.env.DATABASE_URL);
assert.equal(db.hostname,"127.0.0.1");assert.equal(db.pathname,"/shron_mire063_ridge067");assert.equal(db.search,"");
assert.equal(process.env.APP_ENV,"development");assert.equal(process.env.BOT_TOKEN,bot);
const init=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:1700870320,first_name:"Ива"})});
init.set("hash",createHmac("sha256",createHmac("sha256","WebAppData").update(bot).digest()).update([...init].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
const api=await request.newContext({baseURL:origin});
let b;
try{
 const auth=await api.post("/auth/telegram",{data:{init_data:init.toString()}});
 assert.equal(auth.status(),200,await auth.text());const {snapshot,access_token}=await auth.json();
 const headers={Authorization:"Bearer "+access_token};
 const read=async p=>{const r=await api.get(p,{headers});assert.equal(r.status(),200,await r.text());return r.json();};
 execFileSync("python",["qa/battle_advice161_seed.py",snapshot.me.id,"320"],{stdio:"pipe"});
 const opening=await read("/hut/snapshot");
 assert.equal(opening.me.hp,3);
 const exact=opening.me.inventory.find(i=>i.template_code==="hunter_spear"&&i.equipped_slot==="MAIN_HAND");
 assert.equal(exact.durability,1);
 const binary=process.env.CHROME?null:(await import("@sparticuz/chromium")).default;
 b=await chromium.launch({executablePath:binary?await binary.executablePath():process.env.CHROME,args:[...(binary?binary.args.filter(x=>x!=="--single-process"):[]),"--no-sandbox","--disable-dev-shm-usage","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"]});
 const page=await b.newPage({viewport:{width:320,height:568},isMobile:true,hasTouch:true,deviceScaleFactor:1});
 const errors=[];page.on("pageerror",e=>errors.push(e.message));page.setDefaultTimeout(18000);
 await page.route("https://telegram.org/**",r=>r.fulfill({body:""}));await page.route("https://fonts.googleapis.com/**",r=>r.fulfill({body:""}));
 await page.addInitScript(s=>{window.Telegram={WebApp:{initData:s,platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}}};},init.toString());
 const shot=async n=>{let where=process.env.SHRON_161_BATTLE_PROOF;if(where){mkdirSync(where,{recursive:true});await page.screenshot({path:where+"/"+n+".png",animations:"disabled"})}};
 const scene=page.locator("[data-hunt087]"), phase=s=>page.locator(`[data-hunt087=${s}]`);
 const action=id=>scene.locator(`[data-hunt-action="${id}"]`).first();
 const act=async id=>{const [r]=await Promise.all([page.waitForResponse(r=>r.url().endsWith("/v087/hunt/command")&&r.request().method()==="POST"&&r.request().postDataJSON().action===id),action(id).click()]);assert.equal(r.status(),200,await r.text());return r.json();};
 await page.goto(origin);await page.locator(".home .map").click();
 const map=page.getByRole("dialog",{name:"Живая карта долины"});
 await map.getByRole("button",{name:/Гнилая Топь|Болотные земли/}).click();await map.locator("[data-hunt-region=mire]").click();
 await phase("idle").waitFor();await scene.locator("[data-hunt-enemy=bog_wraith]").click();await act("start");await phase("tracks").waitFor();
 let state=await act("quick");await phase("active").waitFor();
 for(let n=0;state.status==="active"&&n<8;n++){
  let id;for(const choice of ["attack","heavy","guard"]){const c=action(choice);if(await c.count()&&await c.isEnabled()&&await c.isVisible()){id=choice;break;}}
  assert.ok(id);state=await act(id);
 }
 assert.equal(state.status,"defeat",JSON.stringify(state));
 const tip=page.locator("[data-battle-advice161=defeat]");await tip.waitFor();assert.equal(await tip.count(),1);
 assert.match(await tip.innerText(),/Совет мастера/);await shot("battle-defeat");
 await act("dismiss");await page.locator(".home .map").waitFor();
 const home=page.locator("[data-battle-advice161=home]");await home.waitFor();assert.equal(await home.count(),1);
 const persisted=await read("/hut/snapshot"), gear=persisted.me.inventory.find(i=>i.id===exact.id);
 assert.ok(gear.durability<=1);assert.match(await home.innerText(),/Оружие.*(сломано|низкая прочность)/i);
 await shot("home-advice");
 await home.locator("button.home161-action").click();
 const bench=page.getByRole("dialog",{name:/^Верстак/});
 await bench.getByRole("region",{name:"Ремонт снаряжения"}).waitFor();
 assert.equal(await bench.locator(".inv080-repair-pick button[aria-pressed=true]").getAttribute("aria-label"),gear.name);
 await shot("exact-repair");
 assert.deepEqual(errors,[]);
 console.log("PASS actual defeat, shelter advice, exact repair target");
}finally{await api.dispose();if(b)await b.close()}
