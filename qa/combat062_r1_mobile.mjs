import assert from "node:assert/strict";
import {execFileSync} from "node:child_process";
import {mkdirSync, mkdtempSync, writeFileSync, rmSync} from "node:fs";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {chromium,request} from "playwright-core";

const origin="http://127.0.0.1:5173";
const db=new URL(process.env.DATABASE_URL);
assert.ok(["127.0.0.1","[::1]"].includes(db.hostname) && /^\/shron_combat062(?:_[a-z0-9]+)*$/.test(db.pathname));
assert.equal(process.env.APP_ENV,"development");
assert.match(process.env.ENABLE_COMBAT_062_INVENTORY,/^(true|1)$/);
const shots=process.env.SHRON_MOBILE_SCREENSHOTS;
if(shots)mkdirSync(shots,{recursive:true});
const binary=process.env.CHROME?{args:[],executablePath:async()=>process.env.CHROME}:(await import("@sparticuz/chromium")).default;
const browser=await chromium.launch({executablePath:await binary.executablePath(),headless:true,args:[...binary.args,"--no-sandbox","--disable-dev-shm-usage"]});
const api=await request.newContext({baseURL:origin});
const url="/api/v061/combat";
try{
 for(const [width,height] of [[320,568],[390,844],[402,874]]){
  const tg=1710000000+width+Number(process.env.SHRON_FIXTURE_OFFSET??0);
  const a=await api.post("/api/auth/telegram",{data:{dev_tg_id:tg,dev_name:"Ратибор (арена)"}});
  assert.equal(a.status(),200);
  const headers={Authorization:`Bearer ${(await a.json()).access_token}`};
  const seed=mode=>execFileSync("python",["qa/combat062_fixture.py",mode,String(tg)],{encoding:"utf8"});
  seed("seed");const items=JSON.parse(seed("read"));
  const get=async()=>{const a=await api.get(url,{headers});assert.equal(a.status(),200);return a.json()};
  const page=await browser.newPage({viewport:{width,height},isMobile:true,deviceScaleFactor:1,hasTouch:true});
  page.setDefaultTimeout(14000);
  const errors=[];
  page.on("pageerror",e=>errors.push(e.message));
  page.on("response",r=>{if(r.status()>=400&&r.url().includes("/combat061/art/"))errors.push(r.url());});
  await page.addInitScript(id=>localStorage.setItem("shron_combat061_synthetic",String(id)),tg);
  const capture=async n=>{if(shots&&width===390)await page.screenshot({path:`${shots}/${n}.png`})};
  const action=id=>page.locator(`[data-action="${id}"]`);
  const effect=(type,side)=>page.locator(`[data-event="${type}"]${side?`[data-side="${side}"]`:""}`);
  const waitResponse=kind=>page.waitForResponse(r=>r.url().endsWith("/v061/combat/command")&&r.request().postDataJSON().action===kind);
  const command=async(id,button=action(id))=>{
   const [r]=await Promise.all([waitResponse(id),button.click()]);
   assert.equal(r.status(),200,await r.text());return r.json();
  };
  const prep=page.getByRole("region",{name:"Подготовка к бою"});
  const start=prep.getByRole("button",{name:"Начать бой",exact:true});
  await page.goto(origin+"/combat061.html");
  await prep.getByRole("heading",{name:"Гатейник"}).waitFor();
  await prep.getByText("Копьё межи",{exact:true}).waitFor();
  await prep.getByRole("button",{name:/Взять:.*настой/i}).click();
  await capture("01-подготовка");
  let recording;
  if(shots&&width===390&&process.env.SHRON_RECORD_COMBAT==="1"){
   const session=await page.context().newCDPSession(page);
   recording={session,path:mkdtempSync(join(tmpdir(),"shron-r1-video-")),frames:[],capture:true};
   session.on("Page.screencastFrame",({data,metadata,sessionId})=>{
    void session.send("Page.screencastFrameAck",{sessionId}).catch(()=>{});
    const {frames,path}=recording;
    if(!recording.capture||frames.length>=610)return;
    const name=join(path,`frame-${frames.length}.jpg`);
    writeFileSync(name,Buffer.from(data,"base64"));
    frames.push({name,t:metadata.timestamp??Date.now()/1000});
   });
   await session.send("Page.startScreencast",{format:"jpeg",quality:80,maxWidth:390,maxHeight:844,everyNthFrame:1});
  }
  let state=await command("start",start);
  await page.locator(".combat-intent").waitFor();
  await page.locator(".combat-stage[data-render=pixi]").waitFor({timeout:18000});
  const stage=page.locator(".combat-shell[data-view=battle]");
  const bounds=await stage.evaluate(el=>({h:el.clientHeight,s:el.scrollHeight,x:el.clientWidth,y:el.scrollWidth}));
  assert.ok(bounds.s<=bounds.h+1&&bounds.y<=bounds.x+1,JSON.stringify(bounds));
  for(const id of ["attack","heavy","guard","dodge","use","retreat"]){
   const p=await action(id).boundingBox();
   assert.ok(p&&p.width>=44&&p.height>=44&&p.y+p.height<=height+1,`target ${id} ${JSON.stringify(p)}`);
  }
  await capture("02-начало-боя");
  state=await command("guard");
  assert.ok(state.turnEvents.some(x=>x.type==="block"));
  await effect("block","hero").waitFor();
  await capture("06-защита");
  await effect("block","hero").waitFor({state:"hidden"});
  await page.locator('.combat-intent[data-intent="heavy"]').waitFor();
  await capture("03-замах");
  state=await command("attack");
  assert.ok(state.turnEvents.some(x=>x.type==="damage"&&x.target==="player"));
  await effect("damage","hero").waitFor();
  await capture("04-получение-урона");
  await page.locator(".combat-reaction").waitFor({state:"hidden"});
  state=await command("guard"); // brace → open strike; heal and hit in the same turn.
  await page.locator(".combat-reaction").waitFor({state:"hidden"});
  await action("use").click();
  const tonic=page.getByLabel("Взятые припасы").getByRole("button",{name:/Знахарский настой/});
  const useRevision=state.revision;
  await page.evaluate(()=>{
   window.__r1Visual=[];
   let seen;
   const observer=new MutationObserver(()=>{
    const el=document.querySelector(".combat-reaction");
    if(el&&el!==seen){
     seen=el;
     if(el.dataset.side==="hero" && ["heal","damage"].includes(el.dataset.event))window.__r1Visual.push(el.dataset.event);
    }
   });
   observer.observe(document.body,{childList:true,subtree:true});
  });
  state=await command("use",tonic);
  const retry=await api.post(url+"/command",{headers,data:{revision:useRevision,action:"use",itemId:items.tonic.id}});
  assert.equal(retry.status(),200);
  const replay=await retry.json();
  assert.equal(replay.commandApplied,false);
  assert.deepEqual(replay.turnEvents,state.turnEvents);
  const hp=state.turnEvents.filter(x=>x.target==="player"&&["heal","damage"].includes(x.type));
  assert.deepEqual(hp.map(x=>x.type),["heal","damage"]);
  await effect("heal","hero").waitFor();
  await capture("05-использование-настоя");
  await page.waitForFunction(()=>window.__r1Visual.length>=2);
  assert.deepEqual(await page.evaluate(()=>window.__r1Visual),["heal","damage"]);
  await page.locator(".combat-reaction").waitFor({state:"hidden"});
  if(recording){
   recording.capture=false;
   await recording.session.send("Page.stopScreencast");
   const {frames,path}=recording;
   const concat=join(path,"frames.txt");
   assert.ok(frames.length>8);
   const data=frames.map(({name,t},i)=>`file '${name}'\nduration ${Math.max(1/30,Math.min(1.4,(frames[i+1]?.t??(t+.5))-t))}`).join("\n");
   writeFileSync(concat,data+`\nfile '${frames.at(-1).name}'\n`);
   execFileSync("ffmpeg",["-loglevel","error","-y","-f","concat","-safe","0","-i",concat,"-vf","fps=18,format=yuv420p","-c:v","libx264","-movflags","+faststart",join(shots,"09-демо-боя.mp4")]);
   rmSync(path,{recursive:true,force:true});
  }
  const previous=state.revision;
  await page.reload({waitUntil:"domcontentloaded"});
  await page.getByText(`Раунд ${state.round}`,{exact:true}).waitFor();
  assert.equal(await page.locator(".combat-reaction").count(),0);
  assert.equal((await get()).revision,previous);
  assert.equal(JSON.parse(seed("read")).tonic.quantity,items.tonic.quantity-1);
  if(width===402){
   let lost=false;
   await page.route("**/v061/combat/command",async route=>{
    const committed=await route.fetch();
    assert.equal(committed.status(),200);
    lost=true;
    await route.abort("connectionreset");
   });
   await action("guard").click();
   const sync=page.getByRole("button",{name:"Сверить бой"});
   await sync.waitFor();
   assert.ok(lost&&(await get()).revision===previous+1);
   await sync.click();
   await page.waitForFunction(()=>!document.querySelector(".combat-resync"));
   assert.equal(await page.locator(".combat-reaction").count(),0);
  }
  if(width===390){
   // Separate battles for terminal screenshots, without artificial state injection.
   await command("retreat");
   await page.getByRole("button",{name:"Подготовиться снова"}).click();
   state=await command("start",start);
   const choose=(s,reckless)=>reckless?
      (["heavy","attack","guard"].find(id=>s.actions.some(a=>a.id===id&&a.enabled))) :
      (({strike:"guard",heavy:"dodge",brace:"heavy"}[s.enemy.intent.id])??"attack");
   const play=async(reckless)=>{
    for(let i=0;i<30&&state.status==="active";i++){
     let move=choose(state,reckless);
     if(!state.actions.some(a=>a.id===move&&a.enabled))move="guard";
     state=await command(move);
    }
   };
   await play(false);
   assert.equal(state.status,"victory");
   await page.getByRole("heading",{name:"Победа"}).waitFor();
   await page.locator(".combat-reaction").waitFor({state:"hidden"});
   await capture("07-победа");
   await page.getByRole("button",{name:"Подготовиться снова"}).click();
   state=await command("start",start);
   await play(true);
   assert.equal(state.status,"defeat");
   await page.getByRole("heading",{name:"Поражение"}).waitFor();
   await page.locator(".combat-reaction").waitFor({state:"hidden"});
   await capture("08-поражение");
  }
  assert.deepEqual(errors,[]);
  console.log(width,height,"safe layout, independent events, reload, exact debit",width===390?"and both results":"");
  await page.close();
 }
}finally{await api.dispose();await browser.close();}
