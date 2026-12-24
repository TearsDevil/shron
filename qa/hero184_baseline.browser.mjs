/** Existing released 0.8.34 client served from prior immutable local dist. */
import assert from "node:assert/strict";
import {mkdirSync,writeFileSync} from "node:fs";
import {join} from "node:path";
import {makeActors,session,closeAll,failureShots,localRig} from "./hero184_world.mjs";
const folder=process.env.SHR184_BASELINE_PROOF||"/tmp/shr184-baseline";mkdirSync(folder,{recursive:true});
const reports=[];
if(!process.env.SHR182_BASELINE_DIST)throw Error("Set baseline dist from 0.8.34 release");
try{
 for(const preset of ['preset_m_guardsman_0','preset_m_fisherman_0']){
  const [a]=await makeActors("room",[preset]),ui=await session(a,390,folder,false,true);
  await ui.page.locator(".hearth-scene").waitFor();await ui.page.locator(".traveller:not(.neighbor) .poses").waitFor({state:"attached"});assert.equal(await localRig(ui).count(),0);await ui.shot('baseline-room');
  await ui.page.locator(".home .bag").click();
  const dialog=ui.page.getByRole("dialog",{name:"Сумка и снаряжение"});
  await dialog.getByRole("button",{name:"Снаряжение",exact:true}).click();
  await dialog.locator(".kit").waitFor();
  await ui.shot('baseline-wardrobe');
  const images=await dialog.locator('img').evaluateAll(xs=>xs.map(i=>i.src));
  reports.push({preset,art:images.filter(x=>x.includes("portrait")||x.includes("preset_m_"))});await ui.ctx.close();
 }
 writeFileSync(join(folder,'report.json'),JSON.stringify(reports,null,2));console.log(JSON.stringify(reports));
}catch(e){await failureShots(folder);throw e;}finally{await closeAll()}
