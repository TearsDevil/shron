/** Signed new hero creation for two exact male masters. */
import assert from "node:assert/strict";
import {mkdirSync,writeFileSync} from "node:fs";
import {join} from "node:path";
import {makeActors,session,closeAll,failureShots} from "./hero184_world.mjs";
const folder=process.env.SHR184_PORTRAIT_PROOF||"/tmp/shr184-portrait";mkdirSync(folder,{recursive:true});
const reports=[];
try{
 for(const [preset,label,width] of [["preset_m_guardsman_0","Дружинник",390],["preset_m_fisherman_0","Рыбак",402]]){
  const [a]=await makeActors("new",[preset]),ui=await session(a,width,folder);
  const picker=ui.page.locator(".hero-creation");await picker.waitFor();
  await ui.page.getByRole("button",{name:"Мужчина",exact:true}).click();
  await ui.page.getByRole("button",{name:label,exact:true}).click();
  const portrait=picker.locator("img.portrait");await portrait.waitFor();
  const info=await portrait.evaluate(async i=>{await i.decode();return {src:i.src,w:i.naturalWidth,h:i.naturalHeight}});
  assert.ok(info.src.includes("/assets/hero184/portrait_"+preset.slice(7,-2)+".webp"),JSON.stringify(info));assert.ok(info.w>0&&info.h>0);
  await ui.shot(width+"-new-portrait");
  assert.deepEqual(ui.errors,[]);assert.deepEqual(ui.assets,[]);
  reports.push({preset,label,width,...info});await ui.ctx.close();
 }
 assert.notEqual(reports[0].src,reports[1].src);
 writeFileSync(join(folder,"report.json"),JSON.stringify({pass:true,reports},null,2));console.log(JSON.stringify(reports));
} catch(e){await failureShots(folder);throw e;}finally{await closeAll()}
