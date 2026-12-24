/** Signed real UI F5 acceptance against a local restored save192 plus eight
 * independent synthetic identities, with no administrative changes inside F5. */
import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {writeFileSync,mkdirSync} from "node:fs";
import {execFileSync} from "node:child_process";
import {join} from "node:path";
import {api,makeActors,session,read,command,ready,localRig,noBoss,closeAll,failureShots} from "./hero185_world.mjs";
const folder=process.env.SHR194_PROOF||"/tmp/shr194-proof";mkdirSync(folder,{recursive:true});
const bot="123456:LOCAL_TEST_BOT";
const report={method:"save192 restored; signed IX API actions; F5 signed actual UI; eight additional prepared heroes, one restored original; Chromium only",actors:[],loops:[]};
async function restored(){
 const tg=1796926693,init=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:tg,first_name:"Яромир"})});
 init.set("hash",createHmac("sha256",createHmac("sha256","WebAppData").update(bot).digest()).update([...init].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
 const r=await api.post("/auth/telegram",{data:{init_data:init.toString()}});assert.ok(r.ok(),await r.text());
 const body=await r.json();return {tg,preset:"preset_m_wanderer_0",id:body.snapshot.me.id,init:init.toString(),headers:{Authorization:"Bearer "+body.access_token}};
}
const room=(a,id)=>a.page.locator('[data-room174="'+id+'"]');
const panel=(a,id)=>a.page.locator('[data-floor194-panel="'+id+'"]');
const obj=(a,id)=>a.page.locator('[data-floor194-object="'+id+'"]');
const act=(a,id,loc)=>command(a,id,()=>loc.click());
async function idle(a){await a.page.locator("main[aria-busy=false]").waitFor();await a.page.waitForTimeout(100);}
async function inRoom(a,id){
 await room(a,id).waitFor();await room(a,id).locator("img.layer").evaluate(x=>x.decode());
 await idle(a);await ready(a,localRig(a),false);return await a.proof();
}
async function inspect(a){
 await act(a,"floor194:inspect",obj(a,"lower_hatch194").locator(".floor176-hit")); await panel(a,"gate").waitFor();await idle(a);
}
async function down5(a){
 const start=performance.now(),s=await act(a,"down5",a.page.locator('[data-floor194-action="down5"]'));
 assert.equal(s.room,"sanctum_5");await inRoom(a,"sanctum_5");return Math.round(performance.now()-start);
}
async function up5(a,physical=false){
 const start=performance.now(),s=await act(a,"up5",physical?obj(a,"up5"):a.page.locator("footer.home .floor172-footer-up"));
 assert.equal(s.room,"herbalist_4");await inRoom(a,"herbalist_4");return Math.round(performance.now()-start);
}
async function close(d){await d.getByRole("button",{name:"Закрыть",exact:true}).click();await d.waitFor({state:"detached"})}
async function altar(a){
 await act(a,"floor194:altar",obj(a,"altar194").locator(".floor176-hit"));await panel(a,"altar").waitFor();await idle(a);
}
async function downPrior(a){
 await act(a,"down",a.page.locator('[data-goal-fixture141="hatch_stand"]'));await inRoom(a,"cellar_1");
 await act(a,"floor172:mark",a.page.locator('[data-floor172-object="rune_door172"]'));await act(a,"down2",a.page.locator('[data-floor172-action="down2"]'));await inRoom(a,"butchery_2");
 await act(a,"floor174:inspect",a.page.locator('[data-floor174-object="lower_hatch174"]'));await act(a,"down3",a.page.locator('[data-floor174-action="down3"]'));await inRoom(a,"smeltery_3");
 await act(a,"floor176:inspect",a.page.locator('[data-floor176-object="lower_hatch176"] .floor176-hit'));await act(a,"down4",a.page.locator('[data-floor176-action="down4"]'));await inRoom(a,"herbalist_4");
}
async function finishIX(a){
 const path="/v193/rune";let s=await read(a,path);const stages=[];
 if(!s.complete){
  for(const action of ["preserve","compare","depart","trace","proof","seal","report_custodian"]){
   assert.ok(s.choices.some(c=>c.id===action),JSON.stringify({action,s}));
   const r=await api.post(path+"/command",{headers:a.headers,data:{revision:s.revision,action}});
   assert.ok(r.ok(),await r.text());s=await r.json();stages.push({action,step:s.step,revision:s.revision});
  }
 }
 assert.equal(s.complete,true);report.ix=stages;
}
try{
 const original=await restored();await finishIX(original);
 const heroes=["preset_f_scout_0","preset_f_fisher_0","preset_m_hunter_0","preset_f_herbalist_0","preset_m_guardsman_0","preset_m_fisherman_0","preset_f_craftsman_0","preset_f_leatherworker_0"];
 const extras=await makeActors("new",heroes);execFileSync("python",["qa/floor194_seed.py",original.id,JSON.stringify(extras.map(({tg,preset,id})=>({tg,preset,id})))],{stdio:"pipe"});
 const a=await session(original,390,folder);
 const initialRoom=(await read(a)).room;
 await inRoom(a,initialRoom);
 await a.record("f5-tour");
 if(initialRoom==="sanctum_5"){
  // A retry after a test-only rounding failure must not replay the payment.
  assert.equal((await read(a)).sanctum194.open,true);
  await up5(a);await inspect(a);await down5(a);
 }else{
  assert.equal(initialRoom,"izba");assert.ok(!a.urls.some(u=>u.includes("/194-sanctum/")),"new F5 art loaded before entering room");
  await downPrior(a);await inspect(a);await a.shot("01-seal");
  const q=(await read(a)).sanctum194;assert.ok(q.canOpen&&q.quote&&q.credit);assert.equal(q.open,false);
  await a.page.locator('[data-floor194-action="credit"]').click();const conf=a.page.getByRole("dialog",{name:"Открыть проход?"});await conf.waitFor();await a.shot("02-confirm");
  await act(a,"floor194:open:credit",conf.getByRole("button",{name:"Открыть",exact:true}));await idle(a);assert.ok((await read(a)).sanctum194.open);
  await down5(a);
 }
 await a.shot("03-sanctum");
 await altar(a);await a.shot("04-altar");await close(panel(a,"altar"));
 // Real movement on walkable lower platform, then reload and check position.
 const rect=await room(a,"sanctum_5").boundingBox();const move=await command(a,"walk",()=>room(a,"sanctum_5").click({position:{x:rect.width*260/540,y:rect.height*840/960}}));await idle(a);
 assert.equal(move.room,"sanctum_5");assert.ok(Math.abs(move.position[0]-260)<3);assert.ok(Math.abs(move.position[1]-840)<3);
 await a.page.reload({waitUntil:"domcontentloaded"});await inRoom(a,"sanctum_5");assert.deepEqual((await read(a)).position,move.position);
 await a.shot("05-reload");
 const b=await session(extras[0],320,folder);await inRoom(b,"herbalist_4");await inspect(b);assert.equal((await read(b)).sanctum194.open,true);await down5(b);
 const peerA=a.page.locator('[data-remote-character="'+b.id+'"][data-remote-room="sanctum_5"]'),peerB=b.page.locator('[data-remote-character="'+a.id+'"][data-remote-room="sanctum_5"]');
 await peerA.waitFor();await peerB.waitFor();await a.shot("06-two-peers");await b.shot("06-two-peers");report.peers=true;
 await up5(b,true);await peerA.waitFor({state:"detached"});const proofB=await b.proof();await b.ctx.close();noBoss(b);assert.deepEqual(b.errors,[]);assert.deepEqual(b.assets,[]);
 report.actors.push({preset:b.preset,width:320,memory:proofB});
 const initial=await a.proof();
 for(let n=0;n<10;n++){const up=await up5(a,n===0);await inspect(a);const down=await down5(a);const m=await a.proof();assert.ok(m.canvas<=1);assert.equal(m.sockets,1);assert.equal(m.listeners,initial.listeners);assert.equal(m.wsOpened,initial.wsOpened);report.loops.push({n,up,down,...m});}
 await a.page.emulateMedia({reducedMotion:"reduce"});await a.page.waitForTimeout(1000);await a.shot("07-light");
 await a.page.evaluate(()=>window.__qa182.emit("deactivated"));await a.page.waitForTimeout(500);const hidden=await a.proof();
 assert.equal(hidden.canvas,0);assert.equal(hidden.liveBytes,0);assert.equal(hidden.created,hidden.closed);report.hidden=hidden;
 await a.page.evaluate(()=>window.__qa182.emit("activated"));await a.page.emulateMedia({reducedMotion:"no-preference"});await inRoom(a,"sanctum_5");
 await a.stopRecord();noBoss(a);assert.deepEqual(a.errors,[]);assert.deepEqual(a.assets,[]);report.actors.push({preset:a.preset,width:a.width,memory:await a.proof()});await a.ctx.close();
 for(let i=1;i<extras.length;i++){
  const h=await session(extras[i],[375,390,402,430,320,390,402][i-1],folder);await inRoom(h,"herbalist_4");await inspect(h);await down5(h);await h.shot("sanctum");
  await altar(h);await close(panel(h,"altar"));await up5(h,true);assert.equal((await read(h)).room,"herbalist_4");noBoss(h);assert.deepEqual(h.errors,[]);assert.deepEqual(h.assets,[]);report.actors.push({preset:h.preset,width:h.width,memory:await h.proof()});await h.ctx.close();
 }
 assert.equal(report.actors.length,9);report.pass=true;writeFileSync(join(folder,"report.json"),JSON.stringify(report,null,2));console.log(JSON.stringify(report));
}catch(e){await failureShots(folder);writeFileSync(join(folder,"failure.json"),JSON.stringify({error:String(e),report},null,2));throw e;}
finally{await closeAll();}
