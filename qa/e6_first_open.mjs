/** Fresh context timing on actual built client, signed technical PostgreSQL only. */
import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {mkdirSync} from "node:fs";
import {execFileSync} from "node:child_process";
import {chromium,request} from "playwright-core";

const bot="123456:LOCAL_TEST_BOT";
const target=process.env.DATABASE_URL;
const db=new URL(target);
const mode=process.env.SHRON_E6_BUILD;
const origin=process.env.SHRON_RELEASE_ORIGIN;
assert.ok(["old","candidate","warm"].includes(mode));
assert.equal(new URL(origin).hostname,"127.0.0.1");
assert.equal(db.hostname,"127.0.0.1");assert.equal(db.pathname,`/shron_release064_tech_e6_${mode}`);assert.ok(!db.search);
assert.equal(process.env.APP_ENV,"production");assert.equal(process.env.BOT_TOKEN,bot);
const output=process.env.SHRON_E6_OUTPUT;
if(output)mkdirSync(output,{recursive:true});
const delay=(ms)=>new Promise(resolve=>setTimeout(resolve,ms));
const binary=process.env.CHROME?{args:[],executablePath:async()=>process.env.CHROME}:(await import("@sparticuz/chromium")).default;
const binaryPath=await binary.executablePath();
const launch=()=>chromium.launch({headless:true,executablePath:binaryPath,
 args:[...binary.args,"--no-sandbox","--disable-dev-shm-usage","--enable-unsafe-swiftshader"]});
const api=await request.newContext({baseURL:origin});
const match={story:/\/assets\/MireStory064-[\w-]+\.js$/,pixi:/\/assets\/lib-[\w-]+\.js$/};
const rounded=n=>n===undefined||!Number.isFinite(n)?null:Math.round(n);

try{
 for(const [p,profile] of ["normal","shaped","save-data-shaped"].entries()){
  if(profile==="save-data-shaped"&&mode!=="warm")continue;
  for(const [w,h] of [[320,568],[390,844],[402,874]]){
   if(profile==="save-data-shaped"&&w!==390)continue;
   const data=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),
    user:JSON.stringify({id:1700659000+p*1000+w,first_name:"Ива"})});
   const secret=createHmac("sha256","WebAppData").update(bot).digest();
   data.set("hash",createHmac("sha256",secret).update([...data].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
   const initData=data.toString();
   const login=await api.post("/auth/telegram",{data:{init_data:initData}});
   assert.equal(login.status(),200,await login.text());
   const {snapshot}=await login.json();
   execFileSync(process.env.PYTHON||"python",[new URL("./e6_first_open_seed.py",import.meta.url).pathname,snapshot.me.id]);
   const browser=await launch();
   const ctx=await browser.newContext({viewport:{width:w,height:h},isMobile:true,hasTouch:true,deviceScaleFactor:1});
   try{
    await ctx.route("https://telegram.org/**",r=>r.fulfill({body:""}));
    await ctx.route("https://fonts.googleapis.com/**",r=>r.fulfill({body:""}));
    await ctx.addInitScript(({initData,saveData})=>{
     Object.defineProperty(navigator,"connection",{configurable:true,value:{saveData,effectiveType:"4g"}});
     window.Telegram={WebApp:{initData,platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},
      setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}}};
    },{initData,saveData:profile!=="normal"});
    const page=await ctx.newPage();
    page.setDefaultTimeout(18000);
    const seen={reads:[],pixi:[],story:[],errors:[],e6:[]};
    const release={};
    page.on("pageerror",e=>seen.errors.push(e.message));
    page.on("request",r=>{
     const url=new URL(r.url());if(url.origin!==origin)return;
     if(/e6|hero[-_]?female|female[-_]?hero|\.atlas\./i.test(url.pathname))seen.e6.push(url.pathname);
     if(r.method()==="GET"&&url.pathname==="/v063/mire")seen.reads.push(performance.now());
     for(const k of ["story","pixi"])if(match[k].test(url.pathname))seen[k].push(performance.now());
    });
    page.on("response",r=>{if(r.status()>=400&&/\/assets\//.test(r.url()))seen.errors.push(r.status()+" "+r.url())});
    if(profile!=="normal"){
     await page.route(match.story,async r=>{await delay(700);release.story=performance.now();await r.continue()});
     await page.route(match.pixi,async r=>{await delay(750);release.pixi=performance.now();await r.continue()});
     await page.route(/\/v063\/mire$/,async r=>{await delay(350);await r.continue()});
    }
    await page.goto(origin);
    await page.locator(".home .map").click();
    const entrance=page.getByRole("button",{name:/Хозяин( мёртвой гати| Гнилой Топи)/i});
    await entrance.waitFor();
    assert.equal(seen.pixi.length,0);
    assert.equal(seen.reads.length,0);
    const entry=performance.now();
    await entrance.click();
    const view=page.locator(".mire-shell");
    await view.locator('button[data-choice="investigate"]').waitFor();
    const interactive=performance.now();
    assert.equal(seen.reads.length,1);
    if(profile!=="normal")assert(seen.story[0]>=entry,"shaped story module must be cold at entrance");
    if(profile==="shaped")await page.evaluate(()=>navigator.connection.saveData=false);
    assert.equal(new URL(page.url()).pathname,"/");
    const post=async id=>{
     const wait=page.waitForResponse(r=>r.url().endsWith("/v063/mire/command")&&r.request().postDataJSON()?.action===id);
     await page.locator(`[data-choice="${id}"]`).click();
     const result=await wait;
     assert.equal(result.status(),200,await result.text());
     const story=await result.json();
     assert.equal(story.viewerId,snapshot.me.id);
     await page.locator(`.mire-shell[data-revision="${story.revision}"]`).waitFor();
     return story;
    };
    const shot=async suffix=>{
     if(output&&profile==="normal")await page.screenshot({path:`${output}/${mode}-${w}-${suffix}.png`,animations:"disabled"});
    };
    await post("investigate");await shot("investigation");
    for(const action of ["follow","read_tracks","inspect_patrol"])await post(action);
    assert.equal(seen.pixi.length,0,"no Pixi library during investigation");
    await post("approach_bolotnik");
    const button=page.locator('[data-choice="fight"]');
    await button.waitFor();
    await button.scrollIntoViewIfNeeded();
    const prep=performance.now();
    // Every variant spends the same measured time reviewing gear before fight click.
    await delay(525);
    const fight=performance.now();
    const active=await post("fight");
    assert.equal(active.combat.hero.model,"female");
    assert.equal(active.combat.loadout.weapon.code,"knotted_cudgel");
    assert.equal(active.combat.loadout.shield.code,"bark_buckler");
    const pixi=view.locator('.combat-stage[data-render="pixi"]');
    await pixi.waitFor();
    const painted=performance.now();
    await page.locator('.mire-shell .combat-stage[data-render=pixi][data-held-weapon="knotted_cudgel"][data-held-shield="bark_buckler"]').waitFor();
    await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
    const equipped=performance.now();
    assert.equal(seen.e6.length,0);
    assert.deepEqual(seen.errors,[]);
    assert.equal(seen.pixi.length,1);
    assert.equal(seen.pixi[0]<fight,mode==="warm"&&profile!=="save-data-shaped");
    assert(await view.evaluate(el=>el.scrollWidth<=el.clientWidth+1&&el.scrollHeight<=el.clientHeight+1));
    await shot("bolotnik");
    console.log("E6FIRST",JSON.stringify({mode,profile,w,h,entryMs:rounded(interactive-entry),
     storyGetMs:rounded(seen.reads[0]-entry),storyJsStartMs:rounded(seen.story[0]-entry),storyReleaseMs:rounded(release.story-entry),
     prepDwellMs:rounded(fight-prep),pixiRequestFromFightMs:rounded(seen.pixi[0]-fight),pixiReleaseFromFightMs:rounded(release.pixi-fight),
     fightToPixiMs:rounded(painted-fight),fightToGearMs:rounded(equipped-fight),e6Requests:seen.e6.length}));
   }finally{await browser.close();}
  }
 }
}finally{await api.dispose();}
