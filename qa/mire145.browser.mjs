import assert from "node:assert/strict";
import {createHmac,randomInt} from "node:crypto";
import {execFileSync} from "node:child_process";
import {chromium,request} from "playwright-core";

const origin="http://127.0.0.1:58445";
const db=new URL(process.env.DATABASE_URL);
const bot="123456:LOCAL_TEST_BOT";
assert.equal(db.hostname,"127.0.0.1");
assert.equal(db.pathname,"/shron_mire063_ridge067");
assert.equal(process.env.APP_ENV,"development");
assert.equal(process.env.BOT_TOKEN,bot);
assert.ok(process.env.CHROME);
const api=await request.newContext({baseURL:origin});
const browser=await chromium.launch({executablePath:process.env.CHROME,args:["--no-sandbox","--disable-dev-shm-usage","--enable-unsafe-swiftshader"]});
try {
 for(const archived of [false,true]){
  const signed=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:1714500000+randomInt(1,900000),first_name:"Ива"})});
  const secret=createHmac("sha256","WebAppData").update(bot).digest();
  signed.set("hash",createHmac("sha256",secret).update([...signed].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
  const auth=await api.post("/auth/telegram",{data:{init_data:signed.toString()}});
  assert.equal(auth.status(),200,await auth.text());
  const login=await auth.json();
  execFileSync("python",["qa/ridge067_seed.py",login.snapshot.me.id,"restore",...(!archived?["mire"]:[])],{stdio:"pipe"});
  const headers={Authorization:"Bearer "+login.access_token};
  const read=async p=>{const r=await api.get(p,{headers});assert.equal(r.status(),200,await r.text());return r.json();};
  const mire=()=>read("/v063/mire"), book=()=>read("/v030/snapshot");
  const inventory=async()=> (await read("/hut/snapshot")).me.inventory.map(i=>[i.id,i.template_code,i.quantity]).sort();
  const context=await browser.newContext({viewport:{width:390,height:844},isMobile:true,hasTouch:true,deviceScaleFactor:1});
  try {
   await context.route("https://telegram.org/**",r=>r.fulfill({body:""}));
   await context.route("https://fonts.googleapis.com/**",r=>r.fulfill({body:""}));
   await context.addInitScript(data=>{window.Telegram={WebApp:{initData:data,platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},
    setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}}};},signed.toString());
   const page=await context.newPage(),errors=[],writes=[];
   page.setDefaultTimeout(12000);
   page.on("pageerror",error=>errors.push(error.message));
   page.on("request",r=>{if(r.method()==="POST"&&new URL(r.url()).pathname.endsWith("/command"))writes.push(r.postDataJSON().action);});
   const original=await mire(), items=await inventory();
   assert.equal(original.chapter145.tasks.length,8);
   assert.equal(original.chapter145.clues.length,5);
   assert.ok((await book()).chronicleBook.chapter145,"Chronicle must include server chapter summary");
   const shell=page.locator(".mire-shell");
   const entry=async()=>{
    await page.goto(origin,{waitUntil:"domcontentloaded"});
    const map=page.locator(".home .map");
    await map.or(shell).first().waitFor();
    if(await map.isVisible()){
     await map.click();
     const marker=page.locator('button[data-area="swamp_gate"]:visible');
     await marker.click();
     const card=page.locator('[data-area-sheet="swamp_gate"]');
     await card.locator('[data-map-action="primary"]').click();
    }
    await shell.waitFor();
   };
   const submit=async action=>{
    const button=shell.locator('[data-choice="'+action+'"]:visible').first();
    const [r]=await Promise.all([page.waitForResponse(r=>r.request().method()==="POST"&&new URL(r.url()).pathname==="/v063/mire/command"&&r.request().postDataJSON().action===action),button.click()]);
    assert.equal(r.status(),200,await r.text());
    return r.json();
   };
   await page.goto(origin,{waitUntil:"domcontentloaded"});
   await page.getByRole("button",{name:"Летопись",exact:true}).click();
   const journal=page.getByRole("dialog",{name:"Летопись"});
   await journal.getByRole("button",{name:"Записи",exact:true}).click();
   await journal.locator("[data-mire145-chronicle]:visible").waitFor();
   await journal.getByRole("button",{name:"Закрыть",exact:true}).click();
   await entry();
   if(archived){
    assert.equal(original.status,"complete");
    assert.ok(Array.isArray(original.chapter145.archive)&&original.chapter145.archive.length>0,"legacy completed save must have a read-only archive");
    const archive=shell.locator("[data-mire145-archive]:visible");
    await archive.locator(":scope > summary").click();
    assert.equal(await archive.getAttribute("open"),"");
    await archive.locator(":scope > details > summary").first().click();
    assert.ok((await archive.innerText()).includes(original.chapter145.archive[0].turns[0].text));
    assert.deepEqual(writes,[]);
    const still=await mire();
    assert.equal(still.status,"complete");
    assert.equal(still.revision,original.revision);
    assert.deepEqual(await inventory(),items);
   } else {
    assert.equal(original.status,"available");
    assert.ok(original.chapter145.clues.some(row=>!row.found));
    let state=await submit("investigate");
    for(const action of ["follow","read_tracks","inspect_patrol","read_marks"]){
     if(state.chapter145.dialogue?.choices?.length)break;
     if(!state.choices.some(c=>c.id===action))break;
     state=await submit(action);
    }
    const dialogue=state.chapter145.dialogue;
    assert.ok(dialogue?.id&&dialogue.choices.length,"reachable first optional dialogue");
    const option=dialogue.choices[0];
    const command=option.action??option.id;
    const before=state;
    const loreTool=shell.locator("[data-story095-tool=read]:visible");
    if(await loreTool.isVisible())await loreTool.click();
    state=await submit(command);
    assert.equal(state.revision,before.revision+1);
    assert.ok(state.chapter145.dialogue?.answer || state.chapter145.dialogue?.id!==dialogue.id,"the optional choice must be reflected in the server projection");
    const replay=await api.post("/v063/mire/command",{headers,data:{action:command,revision:before.revision}});
    assert.equal(replay.status(),200,await replay.text());
    const repeated=await replay.json();
    assert.equal(repeated.revision,state.revision);
    assert.deepEqual(repeated.chapter145,state.chapter145);
    await entry();
    assert.deepEqual((await mire()).chapter145,state.chapter145);
    assert.deepEqual(await inventory(),items);
   }
   assert.deepEqual(errors,[]);
   assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);
  }finally{await context.close();}
 }
}finally{await browser.close();await api.dispose();}
