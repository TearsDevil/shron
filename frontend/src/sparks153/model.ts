export type SpiritAction153 = "hearth" | "gather" | "help" | "prepare";
export type SparkAction153 = SpiritAction153 | "resurrect" | "ritual4" | "ritual5";
export type Ritual153 = {target:number;cost:Record<string,number>;available?:boolean};
export type SparksState153 = {
  enabled:boolean;version:number;commandRev?:number;sparks:number;maxSparks:number;spirit:boolean;
  naturalRegenCap?:number;naturalRegenHours?:number;returnHours?:number;minimumReturnHours?:number;
  returnAt:number|null;regenAt:number|null;now:number;
  actions:{id:SpiritAction153;label:string;hours:number;done:boolean}[];
  rituals:Ritual153[]|Record<string,Record<string,number>>;
  heavyWoundUntil?:number|null;
  lastOutcome?:{message:string;dead:boolean;encounter:string;at:number}|null;
};
export function sparkCount153(state:Pick<SparksState153,"sparks"|"maxSparks">){
  return Math.max(0,Math.min(5,state.maxSparks,state.sparks));
}
export function ready153(at:number|null,now:number){return at!==null&&now>=at;}
export function timeLeft153(at:number,now:number){
  const remaining=Math.max(0,Math.ceil((at-now)/60));
  if(!remaining)return "Готово";
  const hours=Math.floor(remaining/60),minutes=remaining%60;
  return [hours?hours+" ч":"",minutes?minutes+" мин":""].filter(Boolean).join(" ");
}
export function rituals153(value:SparksState153["rituals"]):Ritual153[]{
  if(Array.isArray(value))return value.filter(r=>r.target===4||r.target===5);
  return Object.entries(value??{}).map(([key,cost])=>({target:Number(key.replace(/^ritual/,"")),cost})).filter(r=>r.target===4||r.target===5);
}
