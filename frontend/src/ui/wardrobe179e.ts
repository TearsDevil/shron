import type {InventoryItem} from "../types/game";
import type {Hero179dKit} from "../combat061/hero179d";
import {rigItem179d,rigModel179d,type RigModel179d} from "../combat061/hero179dModel.ts";
import {accessorySpecs179d,type AccessoryCode179d} from "../combat061/hero179dAccessories.ts";
import {coatNames179d} from "../combat061/hero179dCoat.ts";
import {propVariants189,isProp189} from "../combat061/prop189.ts";
import {shoeNames179d} from "../combat061/hero179dShoes.ts";
import {baseSilhouetteName252,equipmentBase234s} from "./itemArt234s.ts";

const weapons = new Set(["knotted_cudgel","spiked_club","iron_cleaver","marsh_crusher","hunter_spear","polearm_pike","ember_brand"]);
const tools180={bone_fishing_rod:"MAIN_HAND",iron_pick_axe:"MAIN_HAND",hearth_torch:"OFF_HAND"} as const;
const garmentNames:Record<string,string>={...coatNames179d,...shoeNames179d,
 ...Object.fromEntries(Object.entries(accessorySpecs179d).map(([code,spec])=>[code,spec.name]))};
const slots:Record<string,string>={...tools180,hide_coat:"BODY","160_wolf_coat":"BODY","160_road_coat":"BODY",bast_lapti:"BOOTS",marsh_boots:"BOOTS","160_raven_boots":"BOOTS","160_firm_lapti":"BOOTS",bark_buckler:"OFF_HAND",
 ...Object.fromEntries([...weapons].map(code=>[code,"MAIN_HAND"])),
 ...Object.fromEntries(Object.entries(accessorySpecs179d).map(([code,spec])=>[code,spec.slot]))};
const visualSlot=(slot:string)=>slot==="FEET"?"BOOTS":slot;
export function wardrobeModel179e(gender?:string,preset?:string){return rigModel179d(gender,preset);}
function sound(item:InventoryItem){return item.quantity===1&&Number.isFinite(item.durability)&&item.durability>0&&item.max_durability>0;}
const rare187:Record<string,string>={"160_wolf_coat":"hide_coat","160_raven_boots":"marsh_boots","160_road_coat":"hide_coat","160_firm_lapti":"bast_lapti","160_bark_ward":"bark_sign","160_frost_ward":"amber_ward_talisman"};
const fittedRarities188:Record<string,string>={"160_wolf_coat":"RARE","160_raven_boots":"RARE","160_road_coat":"UNCOMMON","160_firm_lapti":"UNCOMMON","160_bark_ward":"UNCOMMON","160_frost_ward":"RELIC"};
/** Rare visual IDs are derived from the genuine persisted base + matching
 * variant metadata, never a custom name or arbitrary client-facing label. */
export function wardrobeCode187(item:InventoryItem){
 const id=item.equipment160?.id;
 if(id&&item.genetics.equipment160===id&&Object.hasOwn(rare187,id)&&rare187[id]===item.template_code&&item.equipment160?.rarity===fittedRarities188[id]&&item.category==="ARMOR"&&
   item.genetics.custom_name===garmentNames[id]&&item.name===garmentNames[id])return id;
 return item.template_code;
}
const craftTierLabels179d={TRASH:"Хлам",COMMON:"Обычное",FINE:"Добротное",ENCHANTED:"Заговорённое",MYTHIC:"Мифическое"} as const;
function canonical(item:InventoryItem){
 if(item.equipment160?.id||item.genetics.equipment160){
  const id=item.equipment160?.id;
  const spec=id&&baseSilhouetteName252(id);
  // A known canonical item with an accepted base rig only: no fitted/Felix
  // art by name, and no new variant source path until separate approval.
  return Boolean(id&&spec&&item.genetics.equipment160===id&&equipmentBase234s[id]===item.template_code&&
   item.equipment160?.rarity===spec[1]&&item.name===spec[0]&&item.genetics.custom_name===spec[0]);
 }
 const name=garmentNames[item.template_code],custom=item.genetics.custom_name;
 if(!name)return false;
 if(!custom||custom===name)return item.name===item.template_code||item.name===name;
 // Craft labels describe quality, not an alternate physical garment.
 // The same exact tier, template, slot and category must all match.
 const prefix=craftTierLabels179d[item.rarity];
 return Boolean(prefix&&custom===prefix+": "+name&&item.name===custom);
}
export function wardrobeSupported179e(item:InventoryItem,slot:string|null|undefined){
 const code=wardrobeCode187(item);
 if(!slot||!sound(item)||slots[code]!==visualSlot(slot))return false;
 if(code!==item.template_code)return true;
 if(weapons.has(item.template_code))return item.category==="WEAPON";
 if(Object.hasOwn(tools180,item.template_code))return item.category==="TOOL";
 if(Object.hasOwn(accessorySpecs179d,item.template_code)){
  const spec=accessorySpecs179d[item.template_code as AccessoryCode179d];
  return item.category===spec.category&&canonical(item);
 }
 if(item.category!=="ARMOR")return false;
 return item.template_code==="bark_buckler"||canonical(item);
}
/** Preview is a local projection only. Slot resolution for supported items
 * follows the same real recipe/expedition rule; a false bag fallback may
 * never override a known fitted slot. */
export function wardrobePreviewSlot179e(item:InventoryItem,recipeSlot?:string|null,model?:RigModel179d){
 const code=wardrobeCode187(item);
 const slot=item.expedition_item?item.equip_slot:recipeSlot??slots[code];
 return (!model||rigItem179d(model,code))&&!item.equipped_slot&&wardrobeSupported179e(item,slot)?slot!:undefined;
}
export function wardrobeKit179e(items:readonly InventoryItem[],preview?:{id:string;slot:string}|null):Hero179dKit{
 const active=items.find(i=>i.id===preview?.id);
 const candidate=active&&preview&&!active.equipped_slot&&wardrobeSupported179e(active,preview.slot)?{item:active,slot:preview.slot}:undefined;
 const oar=candidate?.item.equipment160?.id==="209_last_bank_oar";
 const rows=items.filter(i=>i.quantity>0&&i.equipped_slot&&(!candidate||visualSlot(i.equipped_slot)!==visualSlot(candidate.slot))&&!(oar&&i.equipped_slot==="OFF_HAND"))
  .map(item=>({item,slot:item.equipped_slot!}));
 if(candidate)rows.push(candidate);
 // Any competing occupied row suppresses the fitted visual, even if the
 // alternative is broken/unsupported. Never mask ambiguity with a preview.
 const exact=(slot:string)=>{
  const group=rows.filter(r=>visualSlot(r.slot)===slot);
  if(group.length!==1)return undefined;
  const {item,slot:actual}=group[0];
  if(!wardrobeSupported179e(item,actual))return undefined;
  const code=wardrobeCode187(item);
  const id=item.equipment160?.id;
  const variant=isProp189(id)?propVariants189[id]:undefined;
  const exactProp=variant&&item.genetics.equipment160===id&&item.equipment160?.rarity===variant.rarity&&
    item.template_code===variant.base&&item.name===variant.name&&item.genetics.custom_name===variant.name&&
    item.category===variant.category&&actual===variant.slot&&(id!=="209_last_bank_oar"||item.genetics.relic209Binding===item.id);
  return {code,name:garmentNames[code]??item.name,condition:item.durability,slot:actual,...(exactProp?{visualVariant189:id}: {}),...(code==="knotted_cudgel"&&item.heldAppearance274?{heldAppearance274:item.heldAppearance274}:{})};
 };
 const armor=["BODY","BOOTS"].map(exact).filter((x):x is NonNullable<typeof x>=>!!x);
 const visualAccessories=["CLOAK","BELT","BACK","NECK","TRAP"].map(exact).filter((x):x is NonNullable<typeof x>=>!!x);
 const main=exact("MAIN_HAND"),off=exact("OFF_HAND");
 const mainTool=main&&Object.hasOwn(tools180,main.code)?main:null;
 const offTool=off&&Object.hasOwn(tools180,off.code)?off:null;
 return {weapon:mainTool?null:main??null,shield:offTool?null:off??null,armor,visualAccessories,
  ...(mainTool||offTool?{wardrobeProps:{main:mainTool,off:offTool}}:{})};
}
