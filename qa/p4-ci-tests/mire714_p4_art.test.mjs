import {test} from "node:test";
import assert from "node:assert/strict";
import {existsSync} from "node:fs";
import {mireCardArt714,mireP4714,mireNative714} from "../frontend/src/card405/mireArt714.ts";
import {acceptedCardFeedback708} from "../frontend/src/card405/feedback708.ts";
const v4="714-mire-bog-wraith-local-p4-v1:abcdef";
const s={weapon:"knotted_cudgel",weaponUsable:true,shield:"bark_buckler",shieldUsable:true,armor:"hide_coat",armorUsable:true,boots:"bast_lapti",bootsUsable:true};
const c=(code,sourceRole,sourceTemplate,more={})=>({id:"0",code,name:"Приём",sourceRole,sourceTemplate,...more});
test("strict successor and no unrecognized version",()=>{
 assert.equal(mireP4714(v4),true);
 assert.equal(mireP4714("714-mire-bog-wraith-local-p4-v10:abcdef"),false);
 assert.equal(mireNative714("714-mire-bog-wraith-local-p3-v1:abcdef"),true);
 assert.equal(mireNative714("714-mire-bog-wraith-local-p2-v2:abcdef"),false);
});
test("P4 exact action or exact physical source art, not a proxy",()=>{
 const cases=[
  [c("c454_001","weapon","knotted_cudgel"),s,"assets/card097/c454_001.webp","action"],
  [c("ward","shield","bark_buckler"),s,"assets/card097/ward.webp","action"],
  [c("guard","shield","bark_buckler"),s,"assets/041/bark_buckler.webp","source"],
  [c("parry","armor","hide_coat"),s,"assets/art710-approved/parry.webp","action"],
  [c("c454_081","boots","bast_lapti"),s,"assets/card097/c454_081.webp","action"],
  [c("c454_031","weapon","polearm_pike"),{...s,weapon:"polearm_pike"},"assets/041/polearm_pike.webp","source"],
  [c("oak","weapon","ember_brand"),{...s,weapon:"ember_brand"},"assets/art710-r1-approved/ember_brand.webp","source"],
  [c("c454_002","magic","knotted_cudgel",{magicCode:"ash_edge"}),s,"assets/041/knotted_cudgel.webp","source"],
  [c("parry","magic","knotted_cudgel",{magicCode:"knot_guard"}),s,"assets/041/knotted_cudgel.webp","source"],
  [c("band","supply","field_wrap"),s,"assets/card097/band.webp","action"],
 ];
 for(const [card,source,url,kind] of cases){
  assert.deepEqual(mireCardArt714(card,source),{url,kind});assert.ok(existsSync(new URL("../frontend/public/"+url,import.meta.url)));
 }
 for(const [card,source] of [
   [c("parry","body"),s],[c("c454_001","weapon","iron_cleaver"),s],
   [c("c454_001","weapon","knotted_cudgel"),{...s,weaponUsable:false}],
   [c("c454_002","magic","knotted_cudgel",{magicCode:"future_spell"}),s],
   [c("parry","magic","iron_cleaver",{magicCode:"knot_guard"}),s],
   [c("guard","shield","bark_buckler"),{...s,shieldUsable:false}],
   [c("c454_081","boots","bast_lapti"),{...s,bootsUsable:false}],
   [c("parry","armor","hide_coat"),{...s,armorUsable:false}],
 ])assert.equal(mireCardArt714(card,source),undefined);
});
test("committed magic animation uses exact before-source; sync cannot animate",()=>{
 const card=c("c454_002","magic","knotted_cudgel",{magicCode:"ash_edge"});
 const v={version:v4,enemyName:"Болотник",enemyHealth:30,health:100,block:0,turn:1,hand:[card],sources:{weapon:{template:"knotted_cudgel",durability:4}}};
 const a={revision:1,edge:{card431:v}},b={revision:2,edge:{card431:{...v,enemyHealth:10,hand:[],sources:{weapon:{template:"knotted_cudgel",durability:0}}}}};
 const cue=acceptedCardFeedback708(a,b,"card431:play:0");
 assert.equal(cue?.played?.exactArt,"assets/041/knotted_cudgel.webp");
 assert.equal(cue?.played?.magicCode,"ash_edge");
 assert.equal(cue?.enemy,-20);
 assert.equal(acceptedCardFeedback708(a,b,"sync"),undefined);
});
