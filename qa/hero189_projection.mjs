import assert from "node:assert/strict";
import {propVariants189,visualProp189,baseProp189} from "../frontend/src/combat061/prop189.ts";
import {wardrobeKit179e,wardrobePreviewSlot179e} from "../frontend/src/ui/wardrobe179e.ts";
let checks=0;
for(const model of ["male","female","hunter","fisher","herbalist","guardsman","fisherman","craftsman","leatherworker"])for(const [id,p] of Object.entries(propVariants189)){
 const row={id,template_code:p.base,name:p.name,category:p.category,quantity:1,durability:50,max_durability:60,equipped_slot:null,genetics:{equipment160:id,custom_name:p.name,...(id==="209_last_bank_oar"?{relic209Binding:id}:{})},equipment160:{id,rarity:p.rarity}};
 const old={...row,id:"base",name:p.base,genetics:{},equipment160:undefined,equipped_slot:p.slot};
 const which=p.slot==="MAIN_HAND"?"weapon":"shield";const rows=[old,row],snapshot=JSON.stringify(rows);
 assert.equal(wardrobePreviewSlot179e(row,p.slot,model),p.slot);
 assert.equal(wardrobeKit179e(rows)[which].code,p.base);
 assert.equal(wardrobeKit179e(rows)[which].visualVariant189,undefined);
 const preview=wardrobeKit179e(rows,{id,slot:p.slot})[which];
 assert.equal(preview.code,p.base);assert.equal(preview.visualVariant189,id);assert.equal(visualProp189(preview,which==="shield"),id);
 assert.equal(baseProp189(id),p.base);assert.equal(JSON.stringify(rows),snapshot);
 assert.equal(visualProp189({...preview,condition:0},which==="shield"),undefined);
 assert.equal(visualProp189({...preview,code:"other"},which==="shield"),undefined);
 assert.equal(visualProp189(preview,which!=="shield"),undefined);
 assert.equal(wardrobeKit179e([{...row,equipped_slot:p.slot,genetics:{equipment160:id,custom_name:"wrong"}}])[which].visualVariant189,undefined);
 if(id==="209_last_bank_oar")assert.equal(wardrobeKit179e([{...row,equipped_slot:p.slot,genetics:{equipment160:id,custom_name:p.name}}])[which].visualVariant189,undefined);
 checks+=11;
}
console.log(JSON.stringify({checks,variants:Object.keys(propVariants189).length,exactPresets:9}));
