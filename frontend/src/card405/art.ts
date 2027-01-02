export const cardArt405 = {
  "cards": {
  "band": "assets/card097/band.webp",
  "ward": "assets/card097/ward.webp",
  "stab": "assets/card097/stab.webp",
  "oak": "assets/card097/oak.webp",
  "duck": "assets/card097/duck.webp",
  "jab": "assets/card097/jab.webp",
  "c454_001": "assets/card097/c454_001.webp",
  "c454_002": "assets/card097/c454_002.webp",
  "c454_003": "assets/card097/c454_003.webp",
  "c454_038": "assets/card097/c454_038.webp",
  "c454_053": "assets/card097/c454_053.webp",
  "c454_081": "assets/card097/c454_081.webp",
  "c454_101": "assets/card097/c454_101.webp",
  "c454_022": "assets/card097/c454_022.webp",
  "c454_031": "assets/card097/c454_031.webp",
  "c454_103": "assets/card097/c454_103.webp"
} as Record<string,string>,
  "frames": {
    "wax_seals": "",
    "roots": "",
    "ritual": "",
    "scale_armor": "",
    "timber": "",
    "stone_birch": "",
    "blades": "",
    "birch": "",
    "rope": "",
    "iron": ""
  },
  "conditionalCards": {
    "guard": "equipped_shield",
    "ward": "equipped_shield",
    "counter": "equipped_shield",
    "rip": "equipped_shield"
  },
  "frameCategories": {
    "attack": "blades",
    "defense": "iron",
    "dodge": "birch",
    "counter": "stone_birch",
    "tactical": "rope",
    "weapon": "timber",
    "armor": "scale_armor",
    "spell": "ritual",
    "curse": "roots",
    "consumable": "wax_seals"
  }
} as const;


// Exact approved 705 artwork uses the actual native source. Old pinned decks
// and broken/unknown equipment keep the existing category glyph if unmatched.
export function cardArtwork708(code:string,source:{weapon?:string;weaponUsable:boolean;shieldUsable:boolean;sourceRole?:string;sourceTemplate?:string;armorUsable?:boolean}):string|undefined{
 // 710 explicitly requires both the authoritative card source and a usable
 // corresponding item. Old projections lacking these fields keep glyphs.
 if(source.weapon==="spiked_club"&&(code==="c454_001"||code==="c454_002"||code==="c454_003")){
  // Exact existing transparent item illustration in lieu of a mismatched
  // plain wooden cudgel action painting. Keep the approved attack category.
  if(source.sourceRole!=="weapon"||source.sourceTemplate!=="spiked_club"||!source.weaponUsable)return undefined;
  return "assets/041/spiked_club.webp";
 }
 if(code==="c454_021"||code==="c454_026"){
  if(source.sourceRole!=="weapon"||source.sourceTemplate!=="iron_cleaver"||source.weapon!=="iron_cleaver"||!source.weaponUsable)return undefined;
  return code==="c454_021"?"assets/art710-approved/c454_021.webp":"assets/art710-approved/c454_026.webp";
 }
 if(code==="parry"){
  if(source.sourceRole!=="armor"||!source.sourceTemplate||!source.armorUsable)return undefined;
  return "assets/art710-approved/parry.webp";
 }
 if(!Object.hasOwn(cardArt405.cards,code))return undefined;
 if(Object.hasOwn(cardArt405.conditionalCards,code)&&!source.shieldUsable)return undefined;
 if(code==="c454_022"&&(!source.weaponUsable||source.weapon!=="iron_cleaver"))return undefined;
 if((code==="c454_031"||code==="c454_103")&&(!source.weaponUsable||!(source.weapon==="hunter_spear"||source.weapon==="polearm_pike")))return undefined;
 return cardArt405.cards[code];
}
