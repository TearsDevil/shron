/** Read-only projection. All recipe admission/cost/result decisions remain server-side. */
export type RecipeMaterial220={code:string;quantity:number;have:number;name?:string};
export function materialRows220(slots:readonly (string|null)[],stock:ReadonlyMap<string,number>):RecipeMaterial220[]{
 return [...new Set(slots.filter((key):key is string=>!!key))].map(code=>({code,quantity:slots.filter(key=>key===code).length,have:stock.get(code)??0}));
}
export const needText220=(row:RecipeMaterial220)=>`Есть ${row.have} / нужно ${row.quantity}`;
export const missingText220=(row:RecipeMaterial220)=>row.have<row.quantity?`Не хватает ${row.quantity-row.have}`:"";
export const plainStatLabel220=(key:string,label:string)=>key.endsWith("_pct")?label.replace(/,\s*%$/,""):label;
export const fmtStat220=(key:string,value:number,signed=false)=>`${signed&&value>0?"+":""}${Number(value.toFixed(2)).toLocaleString("ru-RU")}${key.endsWith("_pct")?"%":""}`;
export function requirements220(current:number,required:number,label:string){return `${label}: уровень ${current}, нужен ${required}`;}
export const tutorialKey220=(hero:string)=>`shron:workbench-lesson220:${hero}`;
export function readWorkbenchLesson220(hero?:string){try{return !!hero&&localStorage.getItem(tutorialKey220(hero))==="done"}catch{return false}}
export function rememberWorkbenchLesson220(hero?:string){try{if(hero)localStorage.setItem(tutorialKey220(hero),"done")}catch{/* existing authoritative tutorial flags remain */}}
