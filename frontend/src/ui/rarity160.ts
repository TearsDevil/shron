import type {DisplayRarity} from "../types/game";
const grades:Readonly<Record<string,DisplayRarity>>=Object.freeze({
 TRASH:"TRASH",COMMON:"COMMON",UNCOMMON:"UNCOMMON",FINE:"RARE",RARE:"RARE",ENCHANTED:"EPIC",EPIC:"EPIC",
 LEGENDARY:"LEGENDARY",MYTHIC:"MYTHIC",RELIC:"RELIC",
});
export const rarityLabels160:Readonly<Record<DisplayRarity,string>>={
 TRASH:"Низкая ценность",COMMON:"Обычный",UNCOMMON:"Необычный",RARE:"Редкий",EPIC:"Эпический",
 LEGENDARY:"Легендарный",MYTHIC:"Мифический",RELIC:"Реликвия",
};
export function rarity160(code?:string):DisplayRarity|undefined{
 const key=code?.toUpperCase();
 return key&&Object.hasOwn(grades,key)?grades[key]:undefined;
}
type RarityItem={rarity?:string;display_rarity?:string;genetics?:{huntTrophy?:string};equipment160?:{rarity?:string}};
export function displayRarity(item:RarityItem):DisplayRarity|undefined{
 // Explicit value on the authenticated server DTO wins; fallback on old saves.
 return rarity160(item.display_rarity)??rarity160(item.equipment160?.rarity)??(item.genetics?.huntTrophy?"RARE":rarity160(item.rarity));
}
export function rarityLabel160(code?:string):string|undefined {
 const level=rarity160(code);
 return level?rarityLabels160[level]:undefined;
}

export function raritySort160(item:RarityItem):number{return ["TRASH","COMMON","UNCOMMON","RARE","EPIC","LEGENDARY","MYTHIC","RELIC"].indexOf(displayRarity(item)??"");}
