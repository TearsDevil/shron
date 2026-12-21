import {lines,type Pool} from "./lines.ts";
import {eventDetails144,replies144} from "./content144.ts";

type ExtraPool144=keyof typeof replies144;
export type Moment = {
 pool?:Exclude<Pool|ExtraPool144,`rare_${string}`>;rare?:Extract<Pool,`rare_${string}`>;
 detail144?:keyof typeof eventDetails144;
};
type Recent={id:string;at:number};
export type Diary={last:number|null; seen:Recent[]; said:Recent[]};
export const WINDOW_MS=45_000;
const LIFETIME=45*60_000;
const blank=():Diary=>({last:null,seen:[],said:[]});
function recent(rows:unknown,now:number):Recent[]{
 if(!Array.isArray(rows))return [];
 return rows.filter(x=>x&&typeof x.id==="string"&&x.id.length<=160&&Number.isFinite(x.at)&&x.at<=now&&now-x.at<LIFETIME).slice(-32);
}
export function normalize(raw:unknown,now:number):Diary {
 if(typeof raw!=="object"||raw===null)return blank();
 const d=raw as Record<keyof Diary,unknown>;
 return {last:typeof d.last==="number"&&d.last<=now&&now-d.last<LIFETIME?d.last:null, seen:recent(d.seen,now),said:recent(d.said,now)};
}
/** Only call for a confirmed local action or a fresh opening of a casual dialogue. */
export function draw(diary:Diary,key:string,moment:Moment,now:number,random=Math.random){
 if(!moment.pool&&!moment.rare&&!moment.detail144 || diary.seen.some(x=>x.id===key))return {diary};
 const next={...diary,seen:[...diary.seen,{id:key,at:now}].slice(-32)};
 if(diary.last!==null&&now-diary.last<WINDOW_MS)return {diary:next};
 const roll=random();
 // One roll: 3% rare when eligible, then 12% ordinary. Never two lines.
 const rare=moment.rare&&roll<.03;
 const pool=rare?moment.rare:roll<(moment.rare ? .15 : .12)?moment.pool:undefined;
 const detail=moment.detail144&&eventDetails144[moment.detail144];
 // Reading existing event details is opt-in. It shares the same cooldown
 // and recent IDs as the old quips and gets only one 6% roll per reading.
 const extras:readonly {id:string;text:string}[]=detail?(roll<.06?detail.lines:[]):
  (pool?(replies144 as Record<string,readonly {id:string;text:string}[]>)[pool]??[]:[]);
 const original=pool&&!detail?(lines as Record<string,readonly string[]>)[pool]??[]:[];
 const options=[...original.map((line,i)=>({id:pool+":"+i,line})),
  ...extras.map(x=>({id:x.id,line:x.text}))]
  .filter(item=>!diary.said.some(x=>x.id===item.id));
 if(!options.length)return {diary:next};
 const item=options[Math.floor(random()*options.length)];
 return {diary:{...next,last:now,said:[...diary.said,{id:item.id,at:now}].slice(-32)},line:item.line};
}
let sequence=0;
export const localMoment=(source:string)=>source+":"+Date.now()+":"+(++sequence);
const memory=new Map<string,Diary>();
export function remark(viewer:string|undefined,key:string,moment:Moment|undefined):string|undefined {
 if(!viewer||!moment||document.hidden)return;
 const slot="shron:hush129:"+viewer;
 const now=Date.now();
 let persisted:unknown;
 try{persisted=JSON.parse(sessionStorage.getItem(slot)??"null")}catch{/* Private modes may disable storage. */}
 const result=draw(normalize(persisted??memory.get(slot),now),key,moment,now);
 memory.set(slot,result.diary);
 try{sessionStorage.setItem(slot,JSON.stringify(result.diary))}catch{/* In-memory cooldown still applies. */}
 return result.line;
}
