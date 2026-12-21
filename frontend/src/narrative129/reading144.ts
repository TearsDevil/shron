import {eventDetails144,items144} from "./content144.ts";
import {remark} from "./engine.ts";
export function itemFlavor144(code:string):string|undefined {
 return Object.hasOwn(items144,code)?items144[code as keyof typeof items144].text:undefined;
}
export function eventFlavor144(id?:string){
 return id&&Object.hasOwn(eventDetails144,id)?eventDetails144[id as keyof typeof eventDetails144]:undefined;
}
export function readEvent144(viewer:string,id:string,revision:number){
 const data=eventFlavor144(id);
 if(!data)return;
 const text=remark(viewer,`read144:${id}:${revision}`,{detail144:id as keyof typeof eventDetails144});
 return text?{label:data.label,text}:undefined;
}
