/** Signed new hero creation, actual exact herbalist portrait; no seeded appearance. */
import assert from "node:assert/strict";
import {mkdirSync,writeFileSync} from "node:fs";
import {join} from "node:path";
import {makeActors,session,closeAll,failureShots} from "./hero183_world.mjs";
const folder=process.env.SHR183_PORTRAIT_PROOF||"/tmp/shr183-portrait";mkdirSync(folder,{recursive:true});
try{
 const [a]=await makeActors("new",["preset_f_herbalist_0"]),ui=await session(a,390,folder);
 const picker=ui.page.locator(".hero-creation");await picker.waitFor();
 await ui.page.getByRole("button",{name:"Женщина",exact:true}).click();
 await ui.page.getByRole("button",{name:"В полотняном платке",exact:true}).click();
 const portrait=picker.locator("img.portrait");await portrait.waitFor();
 const info=await portrait.evaluate(async i=>{await i.decode();return {src:i.src,w:i.naturalWidth,h:i.naturalHeight}});
 assert.ok(info.src.includes("/assets/hero183/portrait_f_herbalist.webp"));assert.ok(info.w>0&&info.h>0);
 await ui.shot("390-new-portrait");
 assert.deepEqual(ui.errors,[]);assert.deepEqual(ui.assets,[]);
 writeFileSync(join(folder,"report.json"),JSON.stringify({pass:true,info},null,2));console.log(info);
} catch(e){await failureShots(folder);throw e;}finally{await closeAll()}
