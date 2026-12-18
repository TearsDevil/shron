import assert from "node:assert/strict";
import {waitForRidgeActions,RIDGE_TROPHY} from "./ridge068_natural.mjs";
import {createHmac} from "node:crypto";
import {execFileSync} from "node:child_process";
import {mkdirSync} from "node:fs";
import {chromium,request} from "playwright-core";

const origin="http://127.0.0.1:58077",w=Number(process.argv[2]||390),h={320:568,390:844,402:874}[w];
const db=new URL(process.env.DATABASE_URL);
assert.equal(db.hostname,"127.0.0.1");assert.equal(db.pathname,"/shron_mire063_ridge067");
const bot="123456:LOCAL_TEST_BOT";
assert.equal(process.env.BOT_TOKEN,bot);
const api=await request.newContext({baseURL:origin});
const initData=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:1700741300+w,first_name:"Ива"})});
const secret=createHmac("sha256","WebAppData").update(bot).digest();
initData.set("hash",createHmac("sha256",secret).update([...initData].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
const auth=await api.post("/auth/telegram",{data:{init_data:initData.toString()}});
assert.equal(auth.status(),200,await auth.text());
const {snapshot,access_token}=await auth.json();
const decision={320:"restore",390:"burn",402:"secret"}[w];
execFileSync("python",["qa/ridge067_seed.py",snapshot.me.id,decision,"report"],{stdio:"pipe"});
const b=await chromium.launch({executablePath:process.env.CHROME,args:["--no-sandbox","--disable-dev-shm-usage"]});
try{
 const page=await b.newPage({viewport:{width:w,height:h},isMobile:true,hasTouch:true});
 const errors=[];page.on("pageerror",e=>errors.push(e.message));
 await page.route("https://telegram.org/**",r=>r.fulfill({body:""}));
 await page.route("https://fonts.googleapis.com/**",r=>r.fulfill({body:""}));
 await page.addInitScript(s=>{window.Telegram={WebApp:{initData:s,platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}}};},initData.toString());
 await page.goto(origin);
 await page.getByRole("button",{name:"Борислав",exact:true}).click();
 const openedAt=performance.now();
 await page.getByRole("button",{name:"Дорога на Сухой Кряж",exact:true}).click();
 const pane=page.locator(".ridge-journey");
 await pane.waitFor();
 const headers={Authorization:"Bearer "+access_token};
 const path="/v067/ridge";
 const read=async p=>{const r=await api.get(p,{headers});assert.equal(r.status(),200,await r.text());return r.json();};
 const count=async()=> (await read("/hut/snapshot")).me.inventory.filter(i=>i.template_code===RIDGE_TROPHY).reduce((n,i)=>n+i.quantity,0);
 const report=await read(path);
 assert.equal(report.step,"report");
 assert.equal(await count(),0);
 const [response]=await Promise.all([
   page.waitForResponse(r=>r.url().endsWith(path+"/command")&&r.request().method()==="POST"&&r.request().postDataJSON().action==="report"),
   pane.locator("[data-ridge-action=report]").click()
 ]);
 assert.equal(response.status(),200,await response.text());
 const done=await response.json();
 assert.equal(done.step,"complete");
 assert.equal(done.applied,true);
 assert.equal(done.revision,report.revision+1);
 await waitForRidgeActions(page,done);
 const reward = pane.locator(".ridge-reward");
 await reward.waitFor({timeout:5000});
 assert.match(await reward.innerText(), /Расколотое било/);
 assert.equal(await count(),1);
 const replay=await api.post(path+"/command",{headers,data:{action:"report",revision:report.revision}});
 assert.equal(replay.status(),200,await replay.text());
 const receipt=await replay.json();
 assert.equal(receipt.applied,false);
 assert.equal(receipt.revision,done.revision);
 assert.equal(await count(),1);
 assert.equal((await read(path)).step,"complete");
 assert.deepEqual(errors,[]);
 console.log(w,"signed synthetic terminal fixture: report, trophy 0→1, replay unchanged");
}finally{await b.close();await api.dispose();}
