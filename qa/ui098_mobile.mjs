/** Signed local Chromium smoke. Uses seeded test heroes and real combat HTTP commands. */
import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {execFileSync} from "node:child_process";
import {mkdirSync,writeFileSync} from "node:fs";
import {chromium,request} from "playwright-core";

const width=Number(process.argv[2]||390), height={320:568,390:844,402:874}[width];
assert.ok(height);
const port=Number(process.env.SHRON_UI098_PORT||58197);
assert.ok(Number.isInteger(port)&&port>1024&&port<65535);
const origin="http://127.0.0.1:"+port, bot="123456:LOCAL_TEST_BOT";
const db=new URL(process.env.DATABASE_URL);
assert.equal(db.hostname,"127.0.0.1");
assert.equal(db.pathname,"/shron_mire063_ridge067");
assert.equal(db.search,"");
assert.equal(process.env.BOT_TOKEN,bot);
assert.equal(process.env.APP_ENV,"development");
assert.equal(process.env.ENABLE_RIDGE067,"true");
const api=await request.newContext({baseURL:origin});
const focus=process.env.SHRON_UI098_FOCUS;
assert.ok(!focus||["hunt","boss","gatekeeper","skirmish","progression","choices","residents","asides","weather","secrets","mastery","wolf","guard"].includes(focus));
const heroine=process.env.SHRON_UI126==="1";
const hunter=process.env.SHRON_UI127==="1";
const output=process.env.SHRON_UI098_PROOF;
const frames=width===390&&process.env.SHRON_UI098_FRAMES;
if(output)mkdirSync(output,{recursive:true});
if(frames)mkdirSync(frames,{recursive:true});
let browser;
const errors=[],missing=[],controls=[],watches=[];
const validateImage=async locator=>assert.ok(await locator.evaluate(async img=>{await img.decode();return img.complete&&img.naturalWidth>0}));
const fixture=async name=>{
 const init=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:({hunt:1700980000,boss:1700981000,gatekeeper:1700982000,skirmish:1700983000,progression:1700984000,choices:1700985000,residents:1700986000,asides:1700987000,weather:1700988000,secrets:1700989000,mastery:1700990000,wolfstory:1700991000,wolfhunt:1700992000,guardstory:1700993000,guardhunt:1700994000}[name])+width,first_name:"Ива"})});
 const secret=createHmac("sha256","WebAppData").update(bot).digest();
 init.set("hash",createHmac("sha256",secret).update([...init].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
 const auth=await api.post("/auth/telegram",{data:{init_data:init.toString()}});
 assert.equal(auth.status(),200,await auth.text());
 const {snapshot,access_token}=await auth.json();
 execFileSync("python",["qa/ui098_seed.py",snapshot.me.id,String(width),name],{stdio:"pipe"});
 const headers={Authorization:"Bearer "+access_token};
 const read=async p=>{const r=await api.get(p,{headers});assert.equal(r.status(),200,await r.text());return r.json();};
 const context=await browser.newContext({viewport:{width,height},isMobile:true,hasTouch:true,deviceScaleFactor:1,reducedMotion:width===320?"reduce":"no-preference"});
 const page=await context.newPage();
 page.setDefaultTimeout(19000);
 page.on("pageerror",error=>errors.push(error.message));
 page.on("response",response=>{if(new URL(response.url()).origin===origin&&response.status()>=400&&(/\.(webp|png|jpg|svg)(?:\?|$)/.test(response.url())||response.status()>=500))missing.push(response.status()+" "+response.url());});
 await page.route("https://telegram.org/**",route=>route.fulfill({body:"",contentType:"application/javascript"}));
 await page.addInitScript(({data,stableArt})=>{
   if(stableArt)Object.defineProperty(navigator,"connection",{configurable:true,value:{effectiveType:"4g",saveData:false}});
   const mini={initData:data, platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}};
   Object.defineProperty(window,"Telegram",{configurable:true,get:()=>({WebApp:mini}),set(){}});
   window.addEventListener("DOMContentLoaded",()=>{
     const style=document.documentElement.style;
     style.setProperty("--tg-safe-area-inset-top","32px");style.setProperty("--tg-content-safe-area-inset-top","12px");style.setProperty("--tg-safe-area-inset-bottom","21px");
   });
 },{data:init.toString(),stableArt:heroine||hunter||focus==="wolf"||focus==="guard"});
 const timeline=[];
 const cdp=frames&&await context.newCDPSession(page);
 const captureStart=async()=>{
   if(!cdp)return;
   cdp.on("Page.screencastFrame",frame=>{
     const file=name+"-"+String(timeline.length).padStart(6,"0")+".jpg";
     writeFileSync(frames+"/"+file,Buffer.from(frame.data,"base64"));
     timeline.push([file,frame.metadata.timestamp??Date.now()/1000]);
     cdp.send("Page.screencastFrameAck",{sessionId:frame.sessionId}).catch(()=>{});
   });
   await cdp.send("Page.startScreencast",{format:"jpeg",quality:75,everyNthFrame:2});
 };
 const close=async()=>{if(cdp&&timeline.length){await cdp.send("Page.stopScreencast");writeFileSync(frames+"/"+name+".json",JSON.stringify(timeline));}await context.close();};
 const hold=async seconds=>{if(cdp)await page.waitForTimeout(seconds);};
 const shot=async label=>{
   if(output){
     await page.evaluate(async()=>await Promise.race([Promise.all([...document.images].filter(im=>{const r=im.getBoundingClientRect();return r.width>0&&r.top<innerHeight&&r.bottom>0;}).map(im=>im.decode().catch(()=>{}))),new Promise(r=>setTimeout(r,350))]));
     await page.screenshot({path:output+"/"+width+"-"+name+"-"+label+".png",animations:"disabled",timeout:10000});
   }
   await hold(1350);
 };
 const geometry=async locator=>{
   const rect=await locator.boundingBox(); assert.ok(rect);
   const reachable=rect.x>=-1&&rect.x+rect.width<=width+1&&rect.y>=44&&rect.y+rect.height<=height-19;
   controls.push([name,[rect.x,rect.y,rect.width,rect.height],reachable]);
   if(process.env.SHRON_UI098_CANDIDATE==="1")assert.ok(reachable&&rect.height>=40,JSON.stringify(rect));
 };
 const inspect=async()=>{
   if(process.env.SHRON_UI098_CANDIDATE!=="1")return;
   const overlay=page.locator(".battle098");
   await overlay.waitFor();
   const intent=overlay.locator(".battle098-intent strong");
   assert.ok((await intent.innerText()).trim(),"intention visible on HUD");
   const info=overlay.getByRole("button",{name:"Сведения о бое",exact:true});
   await geometry(info);
   await info.click();
   assert.equal(await info.getAttribute("aria-expanded"),"true");
   const note=overlay.getByRole("complementary",{name:"Сведения о бое",exact:true});
   assert.ok((await note.innerText()).includes(await intent.innerText()));
   assert.ok(await note.locator("ul>li").count()>0);
   await shot("info");
   await info.click();
   await note.waitFor({state:"detached"});
   if(width===320)assert.equal(await overlay.evaluate(()=>matchMedia("(prefers-reduced-motion: reduce)").matches),true);
 };
 const motion=async()=>{
   if(width!==320||process.env.SHRON_UI098_CANDIDATE!=="1")return;
   assert.deepEqual(await page.locator(".battle098-pulse,.battle098-ridge-actor div,.battle098-ridge-actor img,.battle098-world .ridge-sprite").evaluateAll(els=>[...new Set(els.map(e=>getComputedStyle(e).animationName))].filter(n=>n!=="none")),[]);
 };
 const act=async(path, button, id)=>{
   const [r]=await Promise.all([page.waitForResponse(r=>r.url().endsWith(path+"/command")&&r.request().method()==="POST"&&r.request().postDataJSON().action===id),button.click()]);
   assert.equal(r.status(),200,await r.text());
   return r.json();
 };
 return {page,context,read,close,captureStart,shot,hold,geometry,act,inspect,motion,headers};
};

try{
 browser=await chromium.launch({executablePath:process.env.CHROME,args:["--no-sandbox","--disable-dev-shm-usage","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"]});
 if(focus==="residents"){
   const {page,read,headers,close,geometry,act}=await fixture("residents");
   const path="/v030", npc=id=>page.locator('[data-resident124="'+id+'"]');
   const dialogue=page.locator("dialog.voices072-dialog[open]");
   const choice=id=>dialogue.locator('[data-voice-choice="'+id+'"]');
   const open=async id=>{await npc(id).click();await dialogue.waitFor();};
   const dismiss=async()=>{await dialogue.getByRole("button",{name:"Закрыть",exact:true}).click();await dialogue.waitFor({state:"detached"});};
   const doChoice=async id=>act(path,choice(id),id);
   try {
     await page.goto(origin,{waitUntil:"domcontentloaded"});
     await npc("elder").waitFor();
     for(const id of ["elder","savvana","velta"]){
       assert.equal(await npc(id).getAttribute("data-resident-quest"),"true");
       await geometry(npc(id));
     }
     await open("elder");
     assert.match(await dialogue.innerText(),/Поговорить о старой гати/);
     await dialogue.getByRole("button",{name:"Поговорить о старой гати",exact:true}).click();
     await page.locator("dialog.mire-dialog[open]").waitFor();
     // Reload closes overlays but retains all story state.
     await page.reload({waitUntil:"domcontentloaded"});
     await open("velta");
     await validateImage(dialogue.locator(".voices072-hero img"));
     await doChoice("resident124:velta:intro:listen");
     await choice("resident124:velta:errand:private").waitFor();
     await doChoice("resident124:velta:errand:private");
     await dialogue.getByRole("heading",{name:"Строка, которую не зачеркнули"}).waitFor();
     await dismiss();
     await open("savvana");
     await doChoice("resident124:savvana:intro:listen");
     const id="resident124:savvana:errand:mediate";
     await choice(id).waitFor();
     await geometry(choice(id));
     assert.match(await dialogue.innerText(),/укрепить обе тропы/);
     assert.match(await dialogue.innerText(),/Вельта просит оставить разговор у очага/);
     const old=await read(path+"/snapshot");
     const [a,retry]=await Promise.all([doChoice(id),api.post(path+"/command",{headers,data:{action:id,revision:old.revision}})]);
     assert.equal(retry.status(),200,await retry.text());
     const b=await retry.json();
     assert.equal(a.revision,old.revision+1);
     assert.equal(b.revision,a.revision);
     assert.equal(b.residents124.find(x=>x.id==="savvana").relation,"Союзник");
     assert.deepEqual(b.roads,old.roads);
     assert.equal(b.trust,old.trust);
     await page.reload({waitUntil:"domcontentloaded"});
     await open("savvana");
     await dialogue.getByRole("heading",{name:"Чья это зарубка"}).waitFor();
     await doChoice("resident124:savvana:trusted:listen");
     await dismiss();
     await page.locator('[data-resident124="savvana"]:not([data-resident-quest])').waitFor();
     await page.getByRole("button",{name:"Летопись",exact:true}).click();
     const relations=page.locator("[data-resident-relations-124]");
     await relations.locator("summary").click();
     assert.match(await relations.innerText(),/Саввана · Союзник/);
     assert.match(await relations.innerText(),/Вельта · Доверяет/);
     watches.push({scene:"residents",result:"three quest markers; travel-aware mediation; same-revision retry; reload; private story and chronicle"});
   }finally{await close();}
 }
 if(focus==="choices"){
   const {page,read,headers,close,geometry,act}=await fixture("choices");
   const path="/v030", action=id=>page.locator('[data-travel094-action="'+id+'"]');
   const command=async(action,revision)=>{
     const r=await api.post(path+"/command",{headers,data:{action,revision}});
     assert.equal(r.status(),200,await r.text());
     return r.json();
   };
   try {
     await page.goto(origin,{waitUntil:"domcontentloaded"});
     const old=await read(path+"/snapshot");
     assert.equal(old.edge.solved,1);
     await geometry(action("side123:open"));
     const opened=await act(path,action("side123:open"),"side123:open");
     assert.equal(opened.edge.event.id,"EVT_123_CHARCOAL_WHISTLE_1");
     await page.reload({waitUntil:"domcontentloaded"});
     const scene=page.locator('[data-event-id="EVT_123_CHARCOAL_WHISTLE_1"]');
     await scene.locator("h2").waitFor();
     assert.equal(await scene.locator("h2").innerText(),"Три коротких свиста");
     await validateImage(scene.locator("figure img"));
     const paid="side123:charcoal_whistle:0:silence";
     await geometry(action(paid));
     assert.equal(await action("side123:charcoal_whistle:0:read_tracks").count(),1);
     // A real tap and a sibling HTTP retry share one revision.
     const [played,retry]=await Promise.all([act(path,action(paid),paid),command(paid,opened.revision)]);
     assert.equal(played.revision,opened.revision+1);
     assert.equal(retry.revision,played.revision);
     assert.equal(played.edge.energy,old.edge.energy-3);
     assert.equal(played.edge.event,undefined);
     assert.equal(played.edge.sideStory,undefined);
     assert.deepEqual(played.edge.bag,old.edge.bag);
     assert.equal(played.edge.solved,old.edge.solved);
     assert.match(played.chronicleBook.discovery,/растирает следы/);
     const home=await act(path,action("home"),"home");
     let snap=await command("depart:road:0:0",home.revision);
     assert.equal(snap.edge.sideStory,undefined);
     snap=await command("path:0",snap.revision);
     for(let i=0;snap.edge.enemy&&i<20;i++)snap=await command("strike",snap.revision);
     const normal=snap.edge.event.choices.find(c=>!Object.keys(c.supplies??{}).length);
     assert.ok(normal);
     snap=await command(normal.id,snap.revision);
     assert.equal(snap.edge.sideStory.id,"side123:open");
     const later=await command("side123:open",snap.revision);
     assert.equal(later.edge.event.id,"EVT_123_CHARCOAL_WHISTLE_2");
     assert.match(later.edge.event.sign,/Один проход ещё свободен/);
     assert.ok(later.edge.event.choices.some(c=>c.id.endsWith(":take_free_path")));
     assert.ok(!later.edge.event.choices.some(c=>c.id.endsWith(":side_trail")));
     watches.push({scene:"choices",result:"real tap, same-revision retry, reload, next trip, delayed fork and journal"});
   }finally{await close();}
 }
 if(focus==="asides"){
   const {page,read,headers,close,geometry,act}=await fixture("asides");
   const path="/v030", action=id=>page.locator('[data-travel094-action="'+id+'"]');
   try{
     await page.addInitScript(()=>{Math.random=()=>0;}); // cosmetic client RNG only
     await page.goto(origin,{waitUntil:"domcontentloaded"});
     const old=await read(path+"/snapshot");
     const stock=async()=>JSON.stringify([...(await read("/hut/snapshot")).me.inventory].sort((a,b)=>a.id.localeCompare(b.id)));
     const beforeInventory=await stock();
     assert.equal(old.edge.sideStory.id,"side123:open");
     assert.equal(old.edge.aside129.id,"aside129:open");
     await geometry(action("aside129:open"));
     const opened=await act(path,action("aside129:open"),"aside129:open");
     assert.equal(opened.edge.event.id,"EVT_129_DEADMANS_TOLL");
     await page.reload({waitUntil:"domcontentloaded"});
     const scene=page.locator('[data-event-id="EVT_129_DEADMANS_TOLL"]');
     await scene.locator("h2").waitFor();
     assert.equal(await scene.locator("h2").innerText(),"Пошлина на покой");
     const footnote=scene.locator("[data-road-lore144]");
     assert.equal(await footnote.count(),0,"reading flavor must not appear over the scene");
     const noteButton=scene.getByRole("button",{name:"Прочитать описание события"});
     await noteButton.click();
     await footnote.getByText(/На проветривании/).waitFor();
     assert.equal((await read(path+"/snapshot")).revision,opened.revision,"reading is always client-only");
     await scene.getByRole("button",{name:"Закрыть описание"}).click();
     await noteButton.click();
     assert.equal(await footnote.count(),1,"same opened text, never an extra draw");
     await scene.getByRole("button",{name:"Закрыть описание"}).click();
     const choice="aside129:deadmans_toll:alive";
     await geometry(action(choice));
     const played=await act(path,action(choice),choice);
     const retry=await api.post(path+"/command",{headers,data:{action:choice,revision:opened.revision}});
     assert.equal(retry.status(),200,await retry.text());
     assert.equal((await retry.json()).revision,played.revision);
     assert.equal(played.revision,opened.revision+1);
     assert.equal(played.edge.energy,old.edge.energy);
     assert.equal(played.edge.hp,old.edge.hp);
     assert.deepEqual(played.edge.gear,opened.edge.gear);
     assert.deepEqual(played.edge.bag,old.edge.bag);
     assert.equal(await stock(),beforeInventory);
     assert.equal(played.edge.solved,old.edge.solved);
     assert.equal(played.edge.aside129,undefined);
     assert.equal(played.edge.event,undefined);
     assert.equal(played.edge.sideStory.id,"side123:open");
     assert.match(played.edge.notice,/шёл своими ногами/);
     await page.locator(".travel094-notice").getByText(/шёл своими ногами/).waitFor();
     assert.equal(await page.locator(".shron129-aside").count(),0,"do not add a random aside after an authored ending");
     // Advance only the cosmetic cooldown before the existing rare-return assertion.
     await page.evaluate(()=>{
       const keys=Object.keys(sessionStorage).filter(k=>k.startsWith("shron:hush129:"));
       for(const key of keys){
         const diary=JSON.parse(sessionStorage.getItem(key));
         if(diary?.last!=null){diary.last-=46_000;sessionStorage.setItem(key,JSON.stringify(diary));}
       }
     });
     const home=await act(path,action("home"),"home");
     assert.equal(home.returnSummary.defeated,false);
     assert.equal(home.returnSummary.loot.length,0);
     const receipt=page.getByRole("dialog",{name:"Вернулся в схрон"});
     await receipt.locator(".shron129-aside").filter({hasText:/добыча, видно, ног не имела/i}).waitFor();
     assert.equal(await receipt.getByText("Ничего не принесено.").count(),1,"official outcome text remains visible");
     await page.reload({waitUntil:"domcontentloaded"});
     await page.locator(".home .map").waitFor();
     assert.equal(await page.locator(".shron129-aside").count(),0,"reload never replays a quip");
     watches.push({scene:"asides129",result:"real tap, resumed choice, retry, zero effects, existing quest and rare confirmed return"});
   }finally{await close();}
 }
 if(focus==="mastery"){
   const {page,read,headers,close,geometry,act}=await fixture("mastery");
   const path="/v030", action=id=>page.locator('[data-travel094-action="'+id+'"]');
   const offer="secret131:open:resin_note", technique="secret131:resin_note:technique132";
   const xp=async()=> (await read("/hut/snapshot")).me.professions132.find(x=>x.id==="hunter").xp;
   try{
     await page.goto(origin,{waitUntil:"domcontentloaded"});
     const old=await read(path+"/snapshot");
     assert.equal(old.edge.solved,0);
     assert.equal(old.edge.secret131.id,offer);
     assert.equal(await xp(),8);
     await action(offer).scrollIntoViewIfNeeded();
     await geometry(action(offer));
     const opened=await act(path,action(offer),offer);
     assert.match(opened.edge.event.description,/хвою/i);
     await action(technique).scrollIntoViewIfNeeded();
     await geometry(action(technique));
     const [played,retry]=await Promise.all([
       act(path,action(technique),technique),api.post(path+"/command",{headers,data:{action:technique,revision:opened.revision}})
     ]);
     assert.equal(retry.status(),200,await retry.text());
     assert.equal((await retry.json()).revision,played.revision);
     assert.equal(played.revision,opened.revision+1);
     assert.equal(played.edge.solved,0);
     assert.deepEqual(played.edge.bag,{});
     assert.equal(await xp(),10);
     await page.reload({waitUntil:"domcontentloaded"});
     await act(path,action("home"),"home");
     const receipt=page.getByRole("dialog",{name:"Вернулся в схрон"});
     await receipt.getByRole("button",{name:"Закрыть",exact:true}).click();
     const before=await read(path+"/snapshot");
     await page.locator('[data-resident124="elder"]').click();
     const dialogue=page.locator("dialog.voices072-dialog[open]");
     const topic=dialogue.locator('[data-resident-practice-132="hunter"]');
     await topic.locator("summary").click();
     await topic.getByText(/разок оглянись/i).waitFor();
     await dialogue.getByRole("button",{name:"Закрыть",exact:true}).click();
     assert.equal((await read(path+"/snapshot")).revision,before.revision);
     await page.getByRole("button",{name:"Сумка",exact:true}).click();
     await page.getByRole("button",{name:"Снаряжение",exact:true}).click();
     const card=page.locator("[data-professions-132]");
     await card.locator("summary").scrollIntoViewIfNeeded();
     await geometry(card.locator("summary"));
     await card.locator("summary").click();
     assert.equal(await card.locator("[data-profession-132]").count(),7);
     await card.locator('[data-profession-132="hunter"]').getByText("10/20 опыта").waitFor();
     watches.push({scene:"mastery132",result:"real early trace, one-time practice after concurrent replay, NPC dialogue, all seven professions in equipment"});
   }finally{await close();}
 }
 if(focus==="secrets"){
   const {page,read,headers,close,geometry,act}=await fixture("secrets");
   const path="/v030", action=id=>page.locator('[data-travel094-action="'+id+'"]');
   const offer="secret131:open:resin_cache", win="secret131:resin_cache:split", wrong="secret131:resin_cache:bend";
   try{
     await page.goto(origin,{waitUntil:"domcontentloaded"});
     const old=await read(path+"/snapshot");
     assert.equal(old.edge.secret131.id,offer);
     assert.equal(old.chronicleBook.secrets131.length,2);
     assert.equal(old.chronicleBook.secrets131.some(x=>x.id==="resin_cache"),false);
     await action(offer).scrollIntoViewIfNeeded();
     await geometry(action(offer));
     const opened=await act(path,action(offer),offer);
     assert.equal(opened.edge.event.id,"EVT_131_RESIN_CACHE");
     const bad=await act(path,action(wrong),wrong);
     assert.match(bad.edge.event.sign,/Не сходится/);
     assert.deepEqual(bad.edge.bag,{});
     await page.reload({waitUntil:"domcontentloaded"});
     await action(win).scrollIntoViewIfNeeded();
     await geometry(action(win));
     const [played,retry]=await Promise.all([
       act(path,action(win),win),api.post(path+"/command",{headers,data:{action:win,revision:bad.revision}})
     ]);
     assert.equal(retry.status(),200,await retry.text());
     assert.equal((await retry.json()).revision,played.revision);
     assert.equal(played.revision,bad.revision+1);
     assert.equal(played.edge.bag.dry_branch.qty,1);
     assert.equal(played.edge.secret131,undefined);
     assert.equal(played.edge.hp,old.edge.hp);
     assert.equal(played.edge.energy,old.edge.energy);
     assert.equal(played.edge.solved,old.edge.solved);
     const home=await act(path,action("home"),"home");
     assert.deepEqual(home.returnSummary.loot.map(x=>[x.code,x.quantity]),[["dry_branch",1]]);
     const duplicate=await api.post(path+"/command",{headers,data:{action:"home",revision:played.revision}});
     assert.equal((await duplicate.json()).revision,home.revision);
     const receipt=page.getByRole("dialog",{name:"Вернулся в схрон"});
     await receipt.getByRole("button",{name:"Закрыть",exact:true}).click();
     await page.reload({waitUntil:"domcontentloaded"});
     await page.getByRole("button",{name:"Летопись",exact:true}).click();
     await page.getByRole("button",{name:"Записи",exact:true}).click();
     const saved=page.locator("[data-chronicle-secrets-131]");
     await saved.getByText("Следы прошлого",{exact:true}).waitFor();
     assert.equal(await saved.locator("ol>li").count(),3);
     await saved.locator("summary").first().click();
     assert.match(await saved.innerText(),/сосн/i);
     watches.push({scene:"secrets131",result:"tapped trace, wrong answer, reload, concurrent replay, single returned loot and persisted journal"});
   }finally{await close();}
 }
 if(focus==="weather"){
   const {page,read,headers,close,geometry,act}=await fixture("weather");
   const path="/v030", action=id=>page.locator('[data-travel094-action="'+id+'"]');
   const offer="weather130:open:night_watch", choice="weather130:night_watch:fog";
   try{
     const expected={part:"night",weather:"fog",refreshIn:5,slot:2_000_009};
     const clock=async part=>{
       const response=await api.post("/_qa/weather130/"+part);
       assert.equal(response.status(),200,await response.text());
       return response.json();
     };
     await clock("night");
     assert.deepEqual(await read(path+"/world"),expected);
     await page.goto(origin,{waitUntil:"domcontentloaded"});
     const old=await read(path+"/snapshot");
     assert.deepEqual(old.world130,expected);
     assert.equal(old.edge.phase,"day","the original mechanical clock has not changed");
     assert.equal(old.edge.sideStory.id,"side123:open");
     assert.equal(old.edge.aside129.id,"aside129:open");
     assert.equal(old.edge.weatherScene130.id,offer);
     await page.locator('.travel081-stage[data-world-part="night"][data-world-weather="fog"]').waitFor();
     await page.getByRole("img",{name:"Ночь · Туман",exact:true}).waitFor();
     await geometry(action(offer));
     const opened=await act(path,action(offer),offer);
     assert.equal(opened.edge.event.id,"EVT_130_NIGHT_WATCH");
     const choiceRow=opened.edge.event.choices.find(x=>x.id===choice);
     assert.equal(choiceRow.stamina_cost,0);
     await clock("dawn");
     await page.reload({waitUntil:"domcontentloaded"});
     await geometry(action(choice));
     const played=await act(path,action(choice),choice);
     const retry=await api.post(path+"/command",{headers,data:{action:choice,revision:opened.revision}});
     assert.equal(retry.status(),200,await retry.text());
     assert.equal((await retry.json()).revision,played.revision);
     assert.equal(played.edge.energy,old.edge.energy);
     assert.equal(played.edge.hp,old.edge.hp);
     assert.deepEqual(played.edge.gear,opened.edge.gear);
     assert.deepEqual(played.edge.bag,old.edge.bag);
     assert.equal(played.edge.solved,old.edge.solved);
     assert.equal(played.edge.aside129.id,"aside129:open");
     assert.equal(played.edge.sideStory.id,"side123:open");
     assert.equal(played.edge.weatherScene130,undefined);
     assert.match(played.edge.notice,/сменщик/i);
     await page.locator(".travel094-notice").getByText(/сменщик/i).waitFor();
     await act(path,action("home"),"home");
     const receipt=page.getByRole("dialog",{name:"Вернулся в схрон"});
     await receipt.getByRole("button",{name:"Закрыть",exact:true}).click();
     const mapButton=page.locator(".home .map");await mapButton.waitFor();
     await page.locator('[data-world130="cabin"][data-weather="storm"]').waitFor();
     await page.locator('.hearth-scene.izba.day>img[src$="/assets/052/day.jpg"]').waitFor({state:"attached"});
     await mapButton.press("Enter");
     const map=page.getByRole("dialog",{name:"Живая карта долины"});
     await map.locator('.world079__map[data-world-part="dawn"][data-world-weather="storm"]').waitFor();
     await map.getByRole("img",{name:"Утро · Гроза",exact:true}).waitFor();
     // Same document, actual public GET after the disclosed refresh interval.
     await clock("night");
     await map.locator('.world079__map[data-world-part="night"][data-world-weather="fog"]').waitFor();
     await map.getByRole("img",{name:"Ночь · Туман",exact:true}).waitFor();
     await page.locator('.hearth-scene.izba.night>img[src$="/assets/052/night.jpg"]').waitFor({state:"attached"});
     assert.ok(await map.locator("canvas").count()<=1,"weather introduces no extra canvas");
     await geometry(map.getByRole("button",{name:"Закрыть карту",exact:true}));
     watches.push({scene:"weather130",result:"real night encounter, fog-only choice, retry, original day/night, unchanged resources, live map update"});
   }finally{await close();}
 }
 if(focus==="progression"){
   const {page,read,close,geometry,act}=await fixture("progression");
   const path="/v030", action=id=>page.locator('[data-travel094-action="'+id+'"]');
   try {
     await page.goto(origin,{waitUntil:"domcontentloaded"});
     const bait=action("ambush_bait");
     await bait.waitFor();
     assert.match(await bait.innerText(),/Паёк/);
     assert.match(await action("ambush_armor").innerText(),/Броня.*3/);
     await geometry(bait);
     const old=await read(path+"/snapshot");
     assert.equal(old.edge.enemy,14);
     assert.match(old.chronicleBook.detail,/без боя/);
     const passed=await act(path,bait,"ambush_bait");
     assert.equal(passed.revision,old.revision+1);
     assert.equal(passed.edge.event.id,"EVT_122_MIRE_LANTERN");
     assert.equal(passed.edge.solved,0);
     await page.reload({waitUntil:"domcontentloaded"});
     await page.getByText("Фонарь на затопленной вехе",{exact:true}).first().waitFor();
     await geometry(action("c1"));
     const guided=await act(path,action("c1"),"c1");
     assert.equal(guided.edge.solved,1);
     assert.equal(guided.edge.energy,passed.edge.energy-6);
     assert.match(guided.chronicleBook.discovery,/янтарной зарубкой/);
     const records=await read(path+"/snapshot");
     assert.equal(records.revision,guided.revision);
     watches.push({scene:"progression",result:"real ambush bypass, restored event, real branching choice and learned journal lead"});
   }finally{await close();}
 }
 if(focus==="wolf"||focus==="guard"){
   const guard=focus==="guard", foe=guard?"boundary_guard":"slope_wolf";
   const assetPath=guard?"/assets/live134/":"/assets/live133/";
   const packFlag=guard?process.env.SHRON_UI134:process.env.SHRON_UI133;
   const spriteTag=guard?"foe":"wolf", intent=guard?"thrust":"pounce";
   const clipAttr="data-"+focus+"-clip";
   for(const kind of width===390?["story","hunt"]:["story"]){
     const {page,read,headers,close,geometry,act}=await fixture(focus+kind);
     const story=kind==="story";
     const path=story?"/v067/ridge":"/v087/hunt";
     const scene=page.locator(story?".ridge-journey":"[data-hunt087]");
     const button=id=>scene.locator(`[data-${story?"ridge":"hunt"}-action="${id}"]`).first();
     const action=id=>act(path,button(id),id);
     const rig=scene.locator('canvas[data-live-'+focus+'="'+foe+'"]');
     const fallback=scene.locator("img.ridge-sprite-"+spriteTag);
     const wing=(story,s)=>story?s.battle:s.combat;
     const canDraw=width!==320&&packFlag==="1";
     const requests=[];
     page.on("request",r=>{if(new URL(r.url()).pathname.startsWith(assetPath))requests.push(r.url());});
     const live=async()=>{
       if(!canDraw){await fallback.waitFor({timeout:12000});return;}
       try{await rig.waitFor({timeout:19500});}
       catch(e){throw Error("Ridge atlas "+(await scene.locator("canvas.ridge-wolf133").getAttribute("data-atlas-state",{timeout:2000})),{cause:e});}
     };
     if(canDraw)await page.addInitScript(attr=>{
       const clips=[];
       window.__ridgeObservedClips=clips;
       new MutationObserver(list=>{
         for(const record of list){
           const el=record.target;
           if(el instanceof HTMLCanvasElement&&!el.hidden){
             const clip=el.getAttribute(attr);if(clip&&clips.at(-1)!==clip)clips.push(clip);
           }
         }
       }).observe(document,{subtree:true,attributes:true,attributeFilter:[attr]});
     },clipAttr);
     const seen=async clip=>{
       if(canDraw)await page.waitForFunction(k=>window.__ridgeObservedClips?.includes(k),clip,{timeout:5500});
     };
     try{
       await page.goto(origin,{waitUntil:"domcontentloaded"});
       let started;
       if(story){
         const before=await read(path);assert.equal(before.encounter.id,foe);
         await button("face").waitFor();
         assert.equal(requests.length,0,"no pack loaded outside battle");
         started=await action("face");
       }else{
         await page.locator(".home .map").click();
         const map=page.getByRole("dialog",{name:"Живая карта долины"});
         await map.getByRole("button",{name:/Сухой Кряж/}).first().press("Enter");
         await map.locator("[data-hunt-region=ridge]").click();
         await scene.locator("[data-hunt-enemy="+foe+"]").click();
         assert.equal(requests.length,0,"no pack loaded in hunt preparation");
         await action("start");
         started=await action("cautious");
       }
       assert.equal(wing(story,started).enemy.id,foe);
       await live();
       await geometry(button("guard"));
       if(canDraw){
         // A real decoded bitmap must paint some visible, nontransparent pixels.
         assert.equal(await rig.evaluate(canvas=>{
          const {data}=canvas.getContext("2d").getImageData(0,0,canvas.width,canvas.height);
          return data.some((alpha,i)=>i%4===3&&alpha>100);
         }),true);
       }else assert.equal(requests.length,0,"disabled or reduced-motion does not request the atlas");
       let current=started;
       if(guard){
         for(let turn=0;turn<4&&wing(story,current).enemy.intent.id!=="brace";turn++)current=await action("guard");
         const braced=wing(story,current);
         assert.equal(braced.enemy.intent.id,"brace");
         current=await action("lure");
         assert.ok(wing(story,current).player.hp<braced.player.hp,"the brace impact must come from actual server damage");
         await seen("heavy");
       }
       for(let turn=0;turn<4&&wing(story,current).enemy.intent.id!==intent;turn++)current=await action("guard");
       const before=wing(story,current);
       assert.equal(before.enemy.intent.id,intent);
       const command=before.actions.some(x=>x.id==="dodge"&&x.enabled)?"dodge":"cover";
       const after=await action(command);
       assert.equal(after.revision,current.revision+1);
       assert.equal(wing(story,after).player.hp,before.player.hp);
       await seen(guard?"incoming":"heavy");
       const replay=await api.post(path+"/command",{headers,data:{action:command,revision:current.revision}});
       assert.equal(replay.status(),200,await replay.text());
       assert.equal((await replay.json()).revision,after.revision);
       await page.reload({waitUntil:"domcontentloaded"});await live();
       if(canDraw)assert.ok(["idle","ready"].includes(await rig.getAttribute(clipAttr)),"reload does not replay a lunge");
       assert.equal((await read(path)).revision,after.revision);
       if(canDraw){
         const atlasRoute="**"+assetPath+"foe.json";
         await page.route(atlasRoute,r=>r.abort());
         const requested=page.waitForRequest(r=>r.url().includes(assetPath+"foe.json"));
         await page.reload({waitUntil:"domcontentloaded"});
         await requested;
         await fallback.waitFor();
         assert.equal(await rig.count(),0);
         assert.equal((await read(path)).revision,after.revision);
         if(guard&&story){
           await page.unroute(atlasRoute);
           await page.reload({waitUntil:"domcontentloaded"});
           await live();
           let state=await read(path);
           for(let turn=0;turn<8&&state.battle;turn++){
             const {enemy,actions,opening}=state.battle;
             const enabled=id=>actions.some(a=>a.id===id&&a.enabled!==false);
             const next=opening||enemy.intent.id==="rest"
              ?["heavy","attack","guard"].find(enabled)
              :[enemy.intent.id==="brace"?"flank":"guard","attack","guard"].find(enabled);
             assert.ok(next);
             state=await action(next);
           }
           assert.deepEqual(state.outcome,{kind:"victory",enemyId:foe});
           await seen("fall");
           await scene.locator('[data-outcome084="victory"]').waitFor({timeout:4000});
         }
       }
       watches.push({scene:focus+(guard?"134-":"133-")+kind,result:canDraw?"decoded atlases, actual "+intent+"/dodge, no replay, abort fallback":"confirmed server battle and still-art fallback"});
     }finally{await close();}
   }
 }
 if(!focus||focus==="hunt"){
 const {page,read,close,shot,hold,geometry,act,captureStart,inspect,motion,headers}=await fixture("hunt");
 const path="/v087/hunt", scene=page.locator("[data-hunt087]"), phase=s=>page.locator(`[data-hunt087=${s}]`);
 const button=id=>scene.locator(`[data-hunt-action="${id}"]`).first();
 const action=id=>act(path,button(id),id);
 try{
   assert.equal((await api.get(path)).status(),401);
   await page.goto(origin,{waitUntil:"domcontentloaded"});
   await page.locator(".home .map").click();
   const map=page.getByRole("dialog",{name:"Живая карта долины"});
   const swamp=map.getByRole("button",{name:/Гнилая Топь|Болотные земли/});
   if(heroine||hunter)await swamp.press("Enter");else await swamp.click();
   await map.locator("[data-hunt-region=mire]").click();
   await phase("idle").waitFor();
   const selected119=process.env.SHRON_UI119==="1";
   const selected121=process.env.SHRON_UI121==="1";
   await scene.locator(hunter?"[data-hunt-enemy=pilot_marsh_hunter]":selected121?"[data-hunt-enemy=pilot_leech]":selected119?"[data-hunt-enemy=mavka]":"[data-hunt-enemy=bog_wraith]").click();
   await scene.getByRole("button",{name:/^Взять: .*повязка/i}).first().click();
   await action("start");await phase("tracks").waitFor();
   let battle=await action("cautious");await phase("active").waitFor();
   const rev=battle.revision;
   await page.reload({waitUntil:"domcontentloaded"});await phase("active").waitFor();
   assert.equal((await read(path)).revision,rev,"restore combat after app reload");
   if(hunter){
     assert.equal(battle.combat.enemy.id,"pilot_marsh_hunter");
     const rig=page.locator('.combat-stage-host[data-live117~="lovchiy"]');
     await rig.waitFor({timeout:30000});await shot("hunter-hunt");
     // Strike (hook), brace (no shot), strike and the real heavy (net).
     const expected=["strike","brace","strike","heavy"];
     for(const intent of expected){
       assert.equal(battle.combat.enemy.intent.id,intent);
       const after=await action(intent==="heavy"?"dodge":"guard");
       assert.equal(after.revision,battle.revision+1);
       const events=after.combat.turnEvents;
       if(intent==="heavy")assert.ok(events.some(e=>e.type==="dodge"&&e.target==="player"&&e.source==="enemy"));
       if(intent!=="brace")assert.ok(!events.some(e=>e.type==="poison"&&e.source==="enemy"));
       battle=after;
     }
     await page.route("**/assets/live127/**",r=>r.abort());
     await page.reload({waitUntil:"domcontentloaded"});
     await scene.locator(".combat-stage canvas").waitFor();
     assert.equal(await rig.count(),0);
     assert.equal((await read(path)).revision,battle.revision);
     await action("guard");
     watches.push({scene:"hunter127-hunt",result:"confirmed strikes, brace, heavy avoided, restored revision and fallback"});
   }else if(selected121){
     assert.equal(battle.combat.enemy.id,"pilot_leech");
     const rig=page.locator('.combat-stage-host[data-live117~="piyavochnik"]');
     await rig.waitFor({timeout:20000});
     await geometry(button("guard"));
     for(let round=0;round<4&&battle.combat.enemy.intent.id!=="heavy";round++)battle=await action("guard");
     assert.equal(battle.combat.enemy.intent.id,"heavy");
     const hit=await action("attack");
     assert.equal(hit.revision,battle.revision+1);
     assert.ok(hit.combat.turnEvents.some(e=>e.type==="poison"&&e.after===2&&e.source==="enemy"));
     await page.route("**/assets/live121/**",r=>r.abort());
     await page.reload({waitUntil:"domcontentloaded"});await phase("active").waitFor();
     await scene.locator(".combat-stage canvas").waitFor();
     assert.equal((await read(path)).revision,hit.revision);
     assert.equal(await rig.count(),0);
     assert.equal((await action("guard")).revision,hit.revision+1);
     watches.push({scene:"leech-hunt",result:"confirmed poison, restore and art fallback"});
   }else if(selected119){
     assert.equal(battle.combat.enemy.id,"mavka");
     const rig=page.locator('.combat-stage-host[data-live117~="mavka"]');
     await rig.waitFor({timeout:20000});
     await geometry(button("guard"));
     const hit=await action("attack");
     assert.equal(hit.revision,rev+1);
     assert.ok(hit.combat.enemy.hp<battle.combat.enemy.hp);
     await page.route("**/assets/live119/**",r=>r.abort());
     await page.reload({waitUntil:"domcontentloaded"});
     await phase("active").waitFor();
     await scene.locator(".combat-stage canvas").waitFor();
     const rev2=(await read(path)).revision;
     assert.equal(rev2,hit.revision);
     assert.equal(await rig.count(),0);
     assert.equal((await action("guard")).revision,rev2+1);
     watches.push({scene:"mavka-hunt",turns:2,result:"real command, saved progress, legacy fallback"});
   }else if(process.env.SHRON_UI118==="1"||heroine){
     const key=heroine?"female:preset_f_scout_0":"male";
     const kit=s=>page.locator(`[data-live118-kit="${key}:${s}"]`);
     await kit("pierce:hunter_spear:bark_buckler").waitFor({timeout:20000});
     if(heroine){assert.equal(battle.combat.hero.preset,"preset_f_scout_0");await shot("scout-spear-shield");}
     await inspect();
     await geometry(button("attack"));
     await page.getByRole("button",{name:"Сведения о бое",exact:true}).click();
     await page.locator("[data-worn118=bark_buckler]").waitFor();
     await page.getByRole("button",{name:"Сведения о бое",exact:true}).click();
     const open=await read(path);
     assert.equal(open.combat.player.condition.weapon,1);
     const strike=await action("attack");
     assert.equal(strike.revision,rev+1);
     assert.equal(strike.combat.player.condition.weapon,0);
     await kit("fist:-:bark_buckler").waitFor({timeout:15000});
     if(heroine)await shot("scout-fists-shield");
     await page.reload({waitUntil:"domcontentloaded"});
     await phase("active").waitFor();
     await kit("fist:-:bark_buckler").waitFor({timeout:20000});
     assert.equal((await read(path)).revision,strike.revision);
     await page.route(heroine?"**/assets/live126/**":"**/assets/live118/**",r=>r.abort());
     await page.reload({waitUntil:"domcontentloaded"});
     await phase("active").waitFor();
     await scene.locator(".combat-stage canvas").waitFor();
     assert.equal(await scene.locator(".combat-stage-host").getAttribute("data-live118-kit"),null);
     const guard=await action("guard");
     assert.equal(guard.revision,strike.revision+1);
     watches.push({scene:heroine?"live126":"live118",turns:2,result:"spear, shield, break, fists, reload and fallback"});
   }else if(process.env.SHRON_UI117==="1"){
     const stage=scene.locator(".combat-stage");
     const host=stage.locator(".combat-stage-host");
     await host.waitFor();
     await page.locator('.combat-stage-host[data-live117="d6 bolotnik"]').waitFor({timeout:15000});
     await inspect();
     await geometry(button("attack"));
     const {combat:before}=await read(path);
     const guard=await action("guard");
     assert.equal(guard.revision,rev+1);
     assert.equal(guard.combat.enemy.hp,before.enemy.hp);
     await page.route("**/assets/live117/**",r=>r.abort());
     await page.reload({waitUntil:"domcontentloaded"});
     await phase("active").waitFor();
     await stage.locator("canvas").waitFor();
     assert.equal(await host.getAttribute("data-live117"),null);
     assert.equal((await read(path)).revision,guard.revision);
     await geometry(button("attack"));
     const strike=await action("attack");
     assert.equal(strike.revision,guard.revision+1);
     watches.push({scene:"live117",turns:2,result:"confirmed, fallback and resume"});
   }else{
   await captureStart();
   await geometry(button("attack"));await shot("opening");await inspect();
   let prior,id,turn=0;
   while(battle.status==="active"){
     assert.ok(turn++<31);
     const current=(await read(path)).combat;
     const intent=current.enemy.intent.id, opening=current.opening||current.enemy.opening;
     const options=width===320?["attack"]:width===402?["retreat"]:
       opening||intent==="rest"||intent==="brace"?["heavy","attack","guard"]:intent==="heavy"?["dodge","guard"]:["guard","attack"];
     id=undefined;
     for(const key of options)if(await button(key).count()&&await button(key).isEnabled()&&await button(key).isVisible()){id=key;break;}
     assert.ok(id,"No enabled action");
     prior=await read(path);battle=await action(id);
     if(turn===1&&battle.status==="active"){await phase("active").waitFor();await motion();await shot("action");}
     if(frames&&turn<8)await hold(450);
   }
   const expected={320:"defeat",390:"victory",402:"retreated"}[width];
   assert.equal(battle.status,expected);
   await phase(expected).waitFor();
   await shot(expected);
   await page.reload({waitUntil:"domcontentloaded"});await phase(expected).waitFor();
   const resumed=await read(path);assert.equal(resumed.revision,battle.revision);
   const snapshot=(await read("/hut/snapshot")).me;
   const reply=await api.post(path+"/command",{headers,data:{action:id,revision:prior.revision}});
   assert.equal(reply.status(),200,await reply.text());assert.equal((await reply.json()).revision,resumed.revision);
   const later=(await read("/hut/snapshot")).me;
   assert.deepEqual(later.inventory,snapshot.inventory,"replayed terminal action must not pay or consume twice");
   if(expected==="victory"){
     assert.ok(battle.receipt.loot.length>0);
     assert.equal(battle.trophyProgress.owned,1);
   }else assert.deepEqual(battle.receipt.loot,[]);
   assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
   await action("dismiss");
   await page.locator(".home .map").waitFor();
   watches.push({scene:"hunt",turns:turn,result:expected});
   }
 }finally{await close();}
 }
 if(!focus||focus==="boss"){
 const {page,read,close,shot,hold,geometry,act,captureStart,inspect,motion}=await fixture("boss");
 const path="/v067/ridge", pane=page.locator(".ridge-journey");
 const button=id=>pane.locator(`[data-ridge-action="${id}"]`).first();
 const action=id=>act(path,button(id),id);
 try{
   await page.goto(origin,{waitUntil:"domcontentloaded"});
   if(!await button("prepare_boss").waitFor({timeout:6500}).then(()=>true,()=>false)){
     await page.getByRole("button",{name:"Борислав",exact:true}).click();
     await page.getByRole("button",{name:"Дорога на Сухой Кряж",exact:true}).click();
   }
   const ready=await read(path);assert.equal(ready.step,"tower_prep");
   let scene=await action("prepare_boss");
   assert.equal(scene.step,"battle");assert.equal(scene.battle.enemy.phase.number,1);
   await pane.getByText("Глухой Звонарь",{exact:true}).first().waitFor();
   if(heroine){
     const rig=pane.locator('[data-live-heroine="preset_f_scout_0"]');
     await rig.waitFor();
     assert.equal(scene.battle.renderKit.weapon.code,"hunter_spear");
     await shot("scout-ridge");
     const after=await action("guard");
     assert.equal(after.revision,scene.revision+1);
     await page.reload({waitUntil:"domcontentloaded"});await rig.waitFor();
     assert.equal((await read(path)).revision,after.revision);
     watches.push({scene:"scout-ridge-story",result:"guard, exact rig and reload"});
   }else{
   await captureStart();
   await geometry(button("guard"));await shot("phase-1");await inspect();
   const phases=[1];
   for(let turn=0;turn<17&&scene.step==="battle"&&phases.at(-1)<3;turn++){
     const {enemy,player,opening,actions}=scene.battle;
     const allowed=k=>actions.some(a=>a.id===k&&a.enabled!==false);
     const defenses={listen:"flank",swing:"flank",bell:"lure",rampage:"cover"};
     const key=(player.hp<30&&allowed("field_wrap"))?"field_wrap":
        opening||enemy.intent.id==="rest"?["heavy","attack","guard"].find(allowed):
        [defenses[enemy.intent.id],"cover","guard","attack"].filter(Boolean).find(allowed);
     assert.ok(key);
     scene=await action(key);
     if(scene.step==="battle"&&scene.battle.enemy.phase.number!==phases.at(-1)){
        phases.push(scene.battle.enemy.phase.number);await shot("phase-"+phases.at(-1));
     }else if(turn===0&&scene.step==="battle"){await motion();await shot("action");}
     if(frames&&turn<10)await hold(360);
     if(width!==390&&turn===1)break;
   }
   assert.equal(scene.step,"battle","boss should remain active before the resume check");
   const revision=scene.revision, hp=scene.battle.enemy.hp;
   await page.reload({waitUntil:"domcontentloaded"});await button("retreat").waitFor();
   const resumed=await read(path);
   assert.equal(resumed.revision,revision);assert.equal(resumed.battle.enemy.hp,hp);
   let outcome=await action("retreat");assert.equal(outcome.step,"return");
   await pane.waitFor();await shot("retreat");
   outcome=await action("home");assert.equal(outcome.away,false);
   await shot("returned");
   assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
   watches.push({scene:"boss",phases,result:"retreated"});
   }
 }finally{await close();}
 }
 if((!focus||focus==="gatekeeper")&&width===390){
 const {page,read,close,shot,hold,geometry,act,captureStart,inspect,motion}=await fixture("gatekeeper");
 const path="/v063/mire", pane=page.locator(".mire-shell");
 const button=id=>pane.locator(`[data-action="${id}"]`).first();
 try{
   await page.goto(origin,{waitUntil:"domcontentloaded"});
   const selected119=process.env.SHRON_UI119==="1";
   const selected121=process.env.SHRON_UI121==="1";
   if(selected119||selected121||hunter){
     const key=hunter?"track_hunter":selected121?"probe_silt":"listen_mavka";
     const choice=pane.locator('[data-choice="'+key+'"]');
     await choice.waitFor();
     assert.equal((await act(path,choice,key)).status,"prepare");
   }
   const fight=pane.locator('[data-choice="fight"]');
   await fight.waitFor();
   let battle=await act(path,fight,"fight");
   assert.equal(battle.status,"combat");
   if(hunter){
     assert.equal(battle.combat.enemy.id,"pilot_marsh_hunter");
     const rig=pane.locator('.combat-stage-host[data-live117~="lovchiy"]');
     await rig.waitFor({timeout:30000});await shot("hunter-story");
     const hit=await act(path,button("guard"),"guard");
     assert.ok(hit.combat.turnEvents.some(e=>e.type==="damage"&&e.target==="player"&&e.source==="enemy"));
     await page.reload({waitUntil:"domcontentloaded"});await rig.waitFor({timeout:30000});
     assert.equal((await read(path)).revision,hit.revision);
     watches.push({scene:"hunter127-story",result:"real patrol transition, confirmed quick strike and resume"});
   }else if(heroine){
     const rig=pane.locator('[data-live118-kit="female:preset_f_scout_0:pierce:hunter_spear:bark_buckler"]');
     try{await rig.waitFor({timeout:30000});}
     catch(err){
       console.error(JSON.stringify({hero:battle.combat.hero,loadout:battle.combat.loadout,heroineNode:await pane.locator(".combat-stage-host").count()}));
       await shot("scout-mire-diagnostic");throw err;
     }
     await shot("scout-mire");
     assert.equal(battle.combat.hero.preset,"preset_f_scout_0");
     const hit=await act(path,button("attack"),"attack");assert.equal(hit.revision,battle.revision+1);
     await page.reload({waitUntil:"domcontentloaded"});await rig.waitFor();
     assert.equal((await read(path)).revision,hit.revision);
     watches.push({scene:"scout-mire-story",result:"exact rig, confirmed turn and reload"});
   }else if(selected121){
     assert.equal(battle.combat.enemy.id,"pilot_leech");
     const rig=page.locator('.combat-stage-host[data-live117~="piyavochnik"]');
     await rig.waitFor({timeout:20000});
     await geometry(button("guard"));
     for(let round=0;round<4&&battle.combat.enemy.intent.id!=="heavy";round++)battle=await act(path,button("guard"),"guard");
     assert.equal(battle.combat.enemy.intent.id,"heavy");
     const guarded=await act(path,button("guard"),"guard");
     assert.equal(guarded.revision,battle.revision+1);
     assert.ok(guarded.combat.turnEvents.some(e=>e.type==="block"));
     assert.ok(!guarded.combat.turnEvents.some(e=>e.type==="poison"&&e.source==="enemy"));
     await page.reload({waitUntil:"domcontentloaded"});await rig.waitFor({timeout:20000});
     assert.equal((await read(path)).revision,guarded.revision);
     watches.push({scene:"leech-story",result:"real story path; guard prevents poison; state restores"});
   }else if(selected119){
     assert.equal(battle.combat.enemy.id,"mavka");
     const rig=page.locator('.combat-stage-host[data-live117~="mavka"]');
     await rig.waitFor({timeout:20000});
     await geometry(button("guard"));
     const hit=await act(path,button("attack"),"attack");
     assert.equal(hit.revision,battle.revision+1);
     assert.ok(hit.combat.enemy.hp<battle.combat.enemy.hp);
     await page.reload({waitUntil:"domcontentloaded"});
     await rig.waitFor({timeout:20000});
     assert.equal((await read(path)).revision,hit.revision);
     watches.push({scene:"mavka-story",turns:1,result:"real story transition and restored battle"});
   }else{
   assert.equal(battle.combat.enemy.phase.number,1);
   await captureStart();
   await geometry(button("guard"));await shot("phase-1");await inspect();
   assert.equal((await read(path)).revision,battle.revision);
   const phases=[1];
   for(let turn=0;turn<29&&battle.status==="combat";turn++){
     const {enemy,player,actions}=battle.combat;
     const allowed=k=>actions.some(a=>a.id===k&&a.enabled!==false);
     const desired=enemy.opening?"heavy":({strike:"heavy",heavy:"dodge",brace:"attack"}[enemy.intent.id]);
     const key=(player.stamina<12&&enemy.intent.id!=="heavy"?"guard":desired);
     const run=[key,"guard","attack"].filter(Boolean).find(allowed);assert.ok(run);
     battle=await act(path,button(run),run);
     if(battle.status==="combat"&&battle.combat.enemy.phase.number!==phases.at(-1)){
        phases.push(battle.combat.enemy.phase.number);await shot("phase-"+phases.at(-1));
     }else if(turn===0&&battle.status==="combat")await shot("action");
     if(frames&&turn<8)await hold(310);
   }
   assert.equal(battle.status,"decision");
   assert.deepEqual(phases,[1,2,3]);
   await shot("victory");
   await page.reload({waitUntil:"domcontentloaded"});
   await pane.locator('[data-choice="restore"]').waitFor();
   assert.equal((await read(path)).revision,battle.revision);
   watches.push({scene:"gatekeeper",phases,result:"victory"});
   }
 }finally{await close();}
 }
 if((!focus||focus==="skirmish")&&width===320){
 const {page,read,close,shot,act}=await fixture("skirmish");
 try{
   const path="/v030", strike=page.locator('[data-journey-action="strike"]').first();
   await page.goto(origin,{waitUntil:"domcontentloaded"});
   await strike.waitFor();
   const opening=await read(path+"/snapshot");assert.equal(opening.edge.enemy,45);
   await shot("first");
   if(process.env.SHRON_UI098_CANDIDATE==="1"){
     const foe=page.getByRole("group",{name:"Столкновение",exact:true});
     assert.equal(await foe.getByRole("heading",{name:"Шишига",exact:true}).count(),1);
     await validateImage(foe.locator("img"));
   }
   const next=await act(path,strike,"strike");
   assert.ok(next.edge.enemy<opening.edge.enemy);
   await page.reload({waitUntil:"domcontentloaded"});
   await strike.waitFor();
   assert.equal((await read(path+"/snapshot")).edge.enemy,next.edge.enemy);
   await shot("struck");
   watches.push({scene:"skirmish",result:"real strike and restore"});
 }finally{await close();}
 }
 assert.deepEqual(errors,[]);
 assert.deepEqual(missing,[]);
 console.log(JSON.stringify({width,height,controls,watches}));
}finally{await browser?.close();await api.dispose();}
