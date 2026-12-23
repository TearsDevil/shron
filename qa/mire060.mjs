import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {execFileSync} from "node:child_process";
import {mkdirSync} from "node:fs";
import {chromium,request} from "playwright-core";

const width=Number(process.argv[2]||390);
const height={320:568,390:844,402:874}[width];
assert.ok(height);
const port=Number(process.env.SHRON_MIRE060_PORT||58000);
assert.ok(Number.isInteger(port)&&port>1024&&port<65535);
const root="http://127.0.0.1:"+port;
const bot="123456:LOCAL_TEST_BOT";
assert.equal(process.env.BOT_TOKEN,bot);
const db=new URL(process.env.DATABASE_URL);
assert.ok(["localhost","127.0.0.1"].includes(db.hostname));
assert.equal(db.pathname,"/craft_test");
function sign(id){
  const init=new URLSearchParams({auth_date:Math.floor(Date.now()/1000).toString(),
    user:JSON.stringify({id,first_name:"Ратибор Тестовый"})});
  const secret=createHmac("sha256","WebAppData").update(bot).digest();
  init.set("hash",createHmac("sha256",secret).update([...init].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
  return init.toString();
}
const binary=process.env.CHROME?{args:[],executablePath:async()=>process.env.CHROME}:(await import("@sparticuz/chromium")).default;
const browser=await chromium.launch({executablePath:await binary.executablePath(),headless:true,
  args:[...binary.args,"--no-sandbox","--disable-dev-shm-usage"]});
const api=await request.newContext({baseURL:root});
const path="docs/044/screens";
mkdirSync(path,{recursive:true});
try {
 const id=97006000+width+Number(process.env.TEST_OFFSET||0);
 const initData=sign(id);
 const login=await api.post("/auth/telegram",{data:{init_data:initData}});
 assert.ok(login.ok(),await login.text());
 const body=await login.json();
 const headers={Authorization:"Bearer "+body.access_token};
 const read=async()=>await (await api.get("/v030/snapshot",{headers})).json();
 execFileSync("python",["qa/mire060_seed.py",body.snapshot.me.id,"100"],{stdio:"pipe"});
 const page=await browser.newPage({viewport:{width,height},isMobile:true,hasTouch:true});
 page.setDefaultTimeout(12000);
 const errors=[];
 page.on("pageerror",err=>errors.push(err.message));
 page.on("response",r=>{if(r.status()>=400&&r.url().includes("/assets/"))errors.push(r.url())});
 await page.route("https://telegram.org/**",r=>r.fulfill({body:""}));
 await page.route("https://fonts.googleapis.com/**",r=>r.fulfill({body:""}));
 await page.addInitScript((initData)=>{window.Telegram={WebApp:{initData,platform:"ios",ready(){},expand(){},
   isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},
   disableVerticalSwipes(){},requestFullscreen(){}}};},initData);
 await page.goto(root);
 const borislav=page.getByRole("button",{name:"Борислав",exact:true});
 const npc=page.getByRole("dialog",{name:"Борислав"});
 const click=async name=>await page.getByRole("button",{name,exact:true}).click();
 await borislav.waitFor();
 assert.equal(await page.locator("main > button.mire-npc").count(),0);
 assert.equal(await page.locator(".hearth-scene button.mire-npc").count(),1);
 assert.ok(await borislav.evaluate(el=>{
   const pile=el.parentElement.querySelector(".woodpile");
   return pile && Math.abs(parseFloat(el.style.left)-parseFloat(pile.style.left))<6 &&
     Math.abs(parseFloat(el.style.top)-parseFloat(pile.style.top))<10;
 }));
 await borislav.focus(); await borislav.press("Enter");
 await npc.getByText(/На сапоге болотная слизь/).waitFor();
 await click("Что искать на гати?");
 await click("Собраться в Топь");
 const map=page.getByRole("dialog",{name:"Живая карта долины"});
 await map.locator('[data-area-sheet="REG_045_ROTTEN_MIRE"]').waitFor();
 assert.equal((await read()).edge,null);
 await map.locator('[data-map-action="depart-mire-legacy"]').click();
 const forest=page.locator(".journey-scene");
 await forest.locator('[data-journey-action="path"]').filter({hasText:"Старая гать"}).click();
 await page.getByRole("heading",{name:"Осевшая гать и межевая свая"}).waitFor();
 assert.equal((await read()).edge.mire,"pile");
 await page.reload({waitUntil:"domcontentloaded"});
 await page.getByRole("heading",{name:"Осевшая гать и межевая свая"}).waitFor();
 const clueId="clue_starosta_pile_found";
 assert.equal((await read()).edge.event.id,"EVT_060_MIRE_BOUNDARY_PILE");
 assert.equal((await read()).edge.event.clueId,clueId);
 const checkArt=async (locator,name,w,h)=>{
   assert.equal((await locator.getAttribute("src"))?.replace(/^\/assets\/by-content\/[0-9a-f]{24}/,""),`/assets/060/${name}-art022.webp`);
   assert.deepEqual(await locator.evaluate(async img=>{
     await img.decode();return [img.naturalWidth,img.naturalHeight];
   }),[w,h]);
 };
 const illustration=forest.locator(".event081-panel figure img");
 await checkArt(illustration,"mire-pile",768,1024);
 assert.ok(await illustration.evaluate(img=>{
   const r=img.getBoundingClientRect(),width=img.parentElement.clientWidth;
   return r.height>= (innerHeight<=620?82:93) && r.width>=width-1 && getComputedStyle(img).objectFit==="cover";
 }),"the confirmed illustration should fill the route event's dedicated frame");
 await checkArt(forest.locator(".mire-clue-preview img"),"mire-strap",192,192);
 assert.equal(await forest.locator(".trail-choices button").count(),4);
 assert.ok(await forest.evaluate(el=>el.scrollWidth<=el.clientWidth+1));
 await page.screenshot({path:`${path}/${width}-mire-pile.png`});
 assert.ok(await forest.getByRole("button",{name:/Подсветить тину/}).isDisabled());
 if(width===320)await forest.locator(".trail-choices button").last().click();
 else await forest.getByRole("button",{name:/Срубить и осмотреть сваю/}).click();
 await page.getByRole("heading",{name:width===320?"Отступление с гати":"Добыта весть и сырьё"}).waitFor();
 const pre=await read();
 let dropped=false;
 await page.route("**/v030/command",async route=>{
   if(route.request().postDataJSON().action!=="mire:return")return route.continue();
   const committed=await route.fetch();
   assert.ok(committed.ok(),await committed.text());
   dropped=true;await route.abort("connectionreset");
 });
 await click("Вернуться домой");
 await page.waitForFunction(()=>!!document.querySelector(".mire-npc")||!!document.querySelector(".return-dialog"));
 assert.ok(dropped);
 const done=await read();
 assert.equal(done.revision,pre.revision+1);
 assert.equal(done.mire.outcome,width===320?"C_RETREAT":"A_FULL");
 const replay=await api.post("/v030/command",{headers,data:{revision:pre.revision,action:"mire:return"}});
 assert.deepEqual((await replay.json()).returnSummary,done.returnSummary);
 await page.reload({waitUntil:"domcontentloaded"});
 await borislav.click();
 if(width===320)assert.equal(await npc.locator(".mire-clue-icon").count(),0);
 else await checkArt(npc.locator(".mire-clue-icon"),"mire-strap",192,192);
 await click("Посмотреть итог похода");
 const receipt=page.getByRole("dialog",{name:"Вернулся в схрон"});
 await receipt.waitFor();
 if(width!==320)await receipt.getByText("В общий ларь").waitFor();
 else await receipt.getByText("Ничего не принесено.").waitFor();
 await page.screenshot({path:`${path}/${width}-mire-return.png`});
 await receipt.getByRole("button",{name:"Закрыть",exact:true}).click();
 await borislav.click();
 await click("Расспросить о знаке");
 if(width===320){
   await click("Собраться в Топь");
   const retryTrip=page.waitForResponse(r=>r.url().endsWith("/v030/command")&&
     r.request().postDataJSON().action==="depart:mire");
   await map.locator('[data-map-action="depart-mire-legacy"]').click();
   assert.equal((await retryTrip).status(),200);
   await forest.locator('[data-journey-action="path"]').filter({hasText:"Старая гать"}).waitFor();
   assert.equal((await read()).edge.mire,"approach");
 }else{
   await npc.getByText(/Укрепи сруб/).waitFor();
   assert.equal((await read()).mire.stage,"goal");
   await npc.getByRole("button",{name:"Закрыть",exact:true}).click();
   await click("Летопись");
   const chronicle=page.getByRole("dialog",{name:"Летопись"});
   await checkArt(chronicle.locator(".mire-clue-icon"),"mire-strap",192,192);
   await page.screenshot({path:`${path}/${width}-mire-chronicle.png`});
 }
 assert.deepEqual(errors,[]);
 console.log("Mire mobile",width,height,done.mire.outcome,"reload, lost return response, replay and debrief verified");
}finally{await api.dispose();await browser.close()}
