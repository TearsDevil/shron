import {useEffect,useState} from "react";
import {request} from "../api/client";
import {useGameStore} from "../store/useGameStore";
import {itemName} from "./Artwork";
import {GameButton} from "./GameUi096";
type Yard={stove347?:{built:boolean;available:boolean;cost:{code:string;required:number;owned:number}[]};enabled:boolean;revision:number;ready:boolean;offers:{id:string;name:string;desc:string;slot:string;built:boolean;occupied?:string;own:boolean;cost:{code:string;required:number;owned:number}[];refund:Record<string,number>}[];guests:boolean;canInvite:boolean;raid:{phase?:string;text:string;choices:{id:string;label:string}[]}};
const knownYard342=new Set(["bunks","drying","canopy","gate","clapper"]);
const yard342Enabled=import.meta.env.VITE_SHRON346_PRIVATE_ART==="1";
export function Yard335({token}:{token:string}){
 const [data,setData]=useState<Yard>();const [busy,setBusy]=useState(false);const [note,setNote]=useState("");
 const load=()=>request<Yard>("/hut/yard335",token).then(setData).catch(()=>{});
 useEffect(()=>{void load()},[token]);
 if(!data?.enabled)return null;
 async function act(code:string){if(busy||!data)return;setBusy(true);try{
  const r=await request<{snapshot:any;result:{note:string}}>("/hut/community",token,{code,revision:data.revision});
  useGameStore.getState().publishSnapshot223(r.snapshot);setNote(r.result.note);await load();
 }catch(e){setNote((e as Error).message);await load()}finally{setBusy(false)}}
 return <details className="bench-extra"><summary>Двор и ночлег</summary>
 <p>Отдельная площадка двора. Прежняя мебель не меняется. Работы из личных материалов.</p>
 {data.offers.map(o=><section key={o.id}><b>{o.name}</b>{yard342Enabled&&o.built&&o.occupied===o.id&&knownYard342.has(o.id)&&<img data-yard342={o.id} src={"/assets/art342-private/yard/"+o.id+".webp"} alt="" loading="lazy" decoding="async" style={{display:"block",width:"min(100%,132px)",height:108,objectFit:"contain"}} onError={e=>{e.currentTarget.hidden=true}}/>}<p>{o.desc} · {o.cost.map(x=>itemName(x.code)+" "+x.owned+"/"+x.required).join(" · ")}</p>
 {o.built?<><p>Возврат при разборе: {Object.entries(o.refund).map(([k,n])=>itemName(k)+" ×"+n).join(" · ")||"нет"}</p><GameButton disabled={!data.ready||busy||!o.own} onClick={()=>act("yard_remove_"+o.id)}>Разобрать свою работу</GameButton></>:<GameButton disabled={!data.ready||busy||!!o.occupied||o.cost.some(x=>x.owned<x.required)} onClick={()=>act("yard_build_"+o.id)}>Соорудить</GameButton>}</section>)}
 {data.stove347&&<section><b>Заслонка печи</b><p>{data.stove347.built?"Укреплена · 12 растопок между ремонтами":"Укрепление · 12 вместо 8 растопок"}</p>{data.stove347.available&&<><p>{data.stove347.cost.map(x=>itemName(x.code)+" "+x.owned+"/"+x.required).join(" · ")}</p><GameButton disabled={!data.ready||busy||data.stove347.cost.some(x=>x.owned<x.required)} onClick={()=>act("yard_stove347")}>Укрепить остывшую печь</GameButton></>}</section>}
 {data.canInvite&&<GameButton disabled={!data.ready||busy} onClick={()=>act("yard_invite")}>Дать ночлег Аглае с Митей</GameButton>}
 {data.guests&&<GameButton disabled={!data.ready||busy} onClick={()=>act("yard_rehome")}>Устроить гостей у соседей</GameButton>}
 {yard342Enabled&&["N1","N2","N3","N4"].includes(data.raid.phase??"")&&data.offers.some(o=>o.id==="gate"&&o.built&&o.occupied==="gate")&&<img data-yard342="raid" alt="" src="/assets/art342-private/yard/raid_gated.webp" decoding="async" loading="lazy" style={{width:"100%",height:"auto",display:"block",aspectRatio:"16/9"}} onError={e=>{e.currentTarget.hidden=true}}/>}
 <p>{data.raid.text}</p>{data.raid.choices.map(a=><GameButton key={a.id} disabled={!data.ready||busy} onClick={()=>act(a.id)}>{a.label}</GameButton>)}<p aria-live="polite">{note}</p></details>
}
