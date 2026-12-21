import test from "node:test";
import a from "node:assert/strict";
import {existsSync,readFileSync,readdirSync} from "node:fs";
const source=p=>readFileSync(new URL("../frontend/src/"+p,import.meta.url),"utf8");
const assets=p=>existsSync(new URL("../frontend/"+p,import.meta.url));
test("the approved surfaces are not hidden behind the 100 prototype flag",()=>{
 const files=["ui/Modals.tsx","ui/BagModal148.tsx","ui/WorkbenchModal.tsx","combat061/Battle098.tsx"];
 for(const file of files)a.equal(/VITE_SHRON_(?:ART|BAG)100_DRAFT/.test(source(file)),false,file+" still uses the draft flag");
 a.match(source("ui/WorkbenchModal.tsx"),/data-art101="workbench"/);
 a.match(source("combat061/Battle098.tsx"),/data-art101="battle"/);
 a.match(source("ui/Modals.tsx"),/data-inventory101="chest"/);
 a.match(source("ui/BagModal148.tsx"),/data-inventory101=/);
});
test("D1 metal and timber remain shipped slices, not Css-only placeholders",()=>{
 for(const a101 of ["d1-iron-ring","d1-iron-plate","d1-wood-board","d1-boss-frame"]){
  a.ok(assets("src/combat061/art/r1/"+a101+".webp"),a101);
  a.match(source("combat061/battle098.css"),new RegExp(a101+"\\.webp"));
 }
 a.match(source("styles/workbench.css"),/data-art101=workbench/);
 a.match(source("styles/workbench.css"),/border-image:\s*var\(--bench100-result\)/);
 a.match(source("styles/workbench.css"),/craft_result_frame\.webp/);
});
test("public item materials and illustrated book remain separate",()=>{
 for(const file of ["01_bestiary_book_closed","03_bestiary_page_vertical_9x16","06_bestiary_studied_wax_seal"])
  a.ok(assets("public/assets/bestiary084-private/"+file+".webp"),file);
 for(const file of ["inventory_slot_empty","inventory_slot_equipped","inventory_slot_selected","loot_panel_frame","craft_result_frame"])
  a.ok(assets("public/assets/inventory080-private/"+file+".webp"),file);
 const allowed=new URL("../frontend/src/combat061/art/r1",import.meta.url);
 a.ok(!readdirSync(allowed).some(x=>/atlas|preview|mock/i.test(x)));
});
