/** Native signed nine-look selection and exact creation for both new female masters. */
import assert from "node:assert/strict";
import {mkdirSync,writeFileSync} from "node:fs";
import {join} from "node:path";
import {makeActors,session,read,command,closeAll,failureShots} from "./hero185_world.mjs";
const folder=process.env.SHR185_PORTRAIT_PROOF||"/tmp/shr185-portrait";mkdirSync(folder,{recursive:true});
const choices=[
 ["preset_m_hunter_0","В меховой шапке","Мужчина"],
 ["preset_m_wanderer_0","Странник","Мужчина"],
 ["preset_m_guardsman_0","Дружинник","Мужчина"],
 ["preset_m_fisherman_0","Рыбак","Мужчина"],
 ["preset_f_herbalist_0","В полотняном платке","Женщина"],
 ["preset_f_craftsman_0","Ремесленница","Женщина"],
 ["preset_f_fisher_0","Рыбачка","Женщина"],
 ["preset_f_scout_0","Следопытка","Женщина"],
 ["preset_f_leatherworker_0","Кожевница","Женщина"]
];
const reports=[],previews=[];
async function select(ui,preset,label,sex,width,shot){
 const picker=ui.page.locator(".hero-creation");await picker.waitFor();
 await ui.page.getByRole("button",{name:sex,exact:true}).click();
 await ui.page.getByRole("button",{name:label,exact:true}).click();
 const portrait=picker.locator("img.portrait");await portrait.waitFor();
 const art="portrait_"+preset.slice(7,-2);
 const info=await portrait.evaluate(async i=>{await i.decode();return {src:i.src,w:i.naturalWidth,h:i.naturalHeight}});
 assert.ok(info.src.includes("/"+art+"."),JSON.stringify(info));assert.ok(info.w>0&&info.h>0);
 if(preset==="preset_f_craftsman_0"||preset==="preset_f_leatherworker_0"){assert.ok(info.src.includes("/assets/hero185/"+art+".webp"));assert.deepEqual([info.w,info.h],[640,640]);}
 assert.equal(await ui.page.getByRole("button",{name:label,exact:true}).getAttribute("aria-pressed"),"true");
 assert.ok(await picker.locator(".hero-primary").isVisible(),"mobile creation action not visible");
 if(shot)await ui.shot(width+"-"+preset);
 return {preset,label,width,...info};
}
try{
 const [actor]=await makeActors("new",["preset_f_craftsman_0"]);const picker=await session(actor,320,folder);
 for(const [preset,label,sex] of choices)previews.push(await select(picker,preset,label,sex,320,true));
 assert.equal(new Set(previews.map(r=>r.src)).size,9,"each historical preset must have its own portrait");
 assert.deepEqual(picker.errors,[]);assert.deepEqual(picker.assets,[]);await picker.ctx.close();
 for(const [preset,label,width] of [["preset_f_craftsman_0","Ремесленница",390],["preset_f_leatherworker_0","Кожевница",402]]){
  const [a]=await makeActors("new",[preset]),ui=await session(a,width,folder);
  const info=await select(ui,preset,label,"Женщина",width,true);
  const original=(await read(a,"/hut/snapshot")).me;
  assert.equal(original.customization_completed,false);
  await ui.page.getByRole("textbox",{name:"Имя",exact:true}).fill(label+" QA");
  await ui.page.getByRole("button",{name:"Продолжить",exact:true}).click();
  await ui.page.locator(".hero-origins button").first().click();
  await ui.page.getByRole("button",{name:"Продолжить",exact:true}).click();
  await ui.page.locator(".hero-motives button").first().click();
  await command(ui,preset,()=>ui.page.getByRole("button",{name:"Начать историю",exact:true}).click());
  const now=(await read(a,"/hut/snapshot")).me;assert.equal(now.appearance.preset,preset);assert.equal(now.gender,"FEMALE");assert.equal(now.customization_completed,true);assert.equal(now.avatar_variant,original.avatar_variant);
  await ui.page.reload({waitUntil:"domcontentloaded"});await ui.page.locator(".hero-creation").waitFor({state:"detached"});
  const reload=(await read(a,"/hut/snapshot")).me;assert.equal(reload.appearance.preset,preset);assert.equal(reload.avatar_variant,original.avatar_variant);assert.equal(reload.customization_completed,true);
  assert.deepEqual(ui.errors,[]);assert.deepEqual(ui.assets,[]);
  reports.push({...info,created:true,gender:now.gender,avatar:now.avatar_variant,reload:true});await ui.ctx.close();
 }
 writeFileSync(join(folder,"report.json"),JSON.stringify({pass:true,previews,reports},null,2));console.log(JSON.stringify({pass:true,previews,reports}));
} catch(e){await failureShots(folder);throw e;}finally{await closeAll()}
