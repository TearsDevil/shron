import {useGameStore} from "../store/useGameStore";
import {useState,useEffect} from "react";
import {request,ApiResponseError} from "../api/client";
import {Goods} from "./Artwork";
import {GameButton} from "./GameUi096";

type Page299={
 naturalAdmission?:boolean;
 requiresCustody?:boolean; requiresEconomy?:boolean; economy?:boolean; economyAvailable?:boolean; realAdventure?:boolean; custody?:{active:boolean;count:number;history331?:{revision:number;stage:string;choice:string;result:string;ending:string|null}[];receipt324?:{entries:{id:string;name:string;quantity:number|null;state:string}[];counts:Record<string,number>}}; spirit324?:boolean;
 keepsakes?:{key:string;code:string;name:string;present:boolean;durability:number;max:number;description:string;history:string[]}[]; enabled:boolean; revision:number; title:string; text:string; paused:boolean;
 choices:{id:string;label:string;confirmAdventure?:boolean;items?:{id:string;label:string}[]}[];
 journal:{scene:number;label:string;result:string;receipt?:{prose:string;hp:number;stamina:number;xp:number;items:{name:string;delta:number}[];wear:{name:string;delta:number}[];injury:string}}[];
};

export function Village299({token}:{token:string}){
 const [page,setPage]=useState<Page299>();
 const [busy,setBusy]=useState(false);
 const [error,setError]=useState<string>();
 const [confirm,setConfirm]=useState<string>();
 const [economy,setEconomy]=useState(false);
 const [expanded,setExpanded]=useState(false);
 useEffect(()=>{let gone=false;request<Page299>("/v030/village299",token).then(p=>{if(!gone)setPage(p)}).catch(()=>{if(!gone)setError("Не удалось сверить личные записи.")});return()=>{gone=true}},[token]);
 async function load(action?:string, enter_adventure=false,item_uuid?:string){
  if(busy)return;
  setExpanded(true);
  setBusy(true);
  try{
   const next=await request<Page299>(action==="resume-custody"?"/v030/village299/custody":action==="recover-keepsake"?"/v030/village299/keepsake":"/v030/village299",token,action==="resume-custody"?{revision:page?.revision}:action==="recover-keepsake"?{revision:page?.revision,key:item_uuid}:action?{revision:page?.revision,action,enter_adventure,enter_economy:!!page?.economyAvailable&&economy,item_uuid:item_uuid??null}:undefined);
   setConfirm(undefined);
   setPage(next);
   if(next.custody?.active||next.economy)await useGameStore.getState().refreshSnapshot223();
   setError(undefined);
  }catch(e){setError(e instanceof ApiResponseError?e.message:"Не удалось сверить запись. Открой её снова, чтобы узнать, какой выбор сохранился.")}
  finally{setBusy(false)}
 }
 if(!page?.enabled)return null; // No unadmitted book or error placeholder.
 return <section className="campaign171-task" aria-live="polite">
  {page?.enabled&&<h4>Деревня, которой не было</h4>}
  <small>Личная запись · Выбор сохраняется без отмены. Переход в настоящее предание требует подтверждения.</small>
  {error?<p>{error}</p>:
    page?.enabled&&expanded?<div>
     <h3>{page.title}</h3>
     {page.journal.at(-1)?.result&&<p><i>{page.journal.at(-1)?.result}</i></p>}
     <p>{page.text}</p>
     {page.spirit324&&<p>Дорога прервана. Сначала вернись к очагу по действующим правилам искр.</p>}
     {page.custody?.receipt324&&<details><summary>Настоящая опись острога</summary><p>Местный рассказ не выдаёт и не отбирает вещи повторно.</p><ul>{page.custody.receipt324.entries.map(e=><li key={e.id}>{e.name}{e.quantity!==null?` ×${e.quantity}`:""} · {({held:"изъято",left:"оставлено",lost:"утрачено",returned:"возвращено",unknown:"нет текущей записи"} as Record<string,string>)[e.state]??"нет текущей записи"}</li>)}</ul></details>}
     {!!page.custody?.history331?.length&&<details><summary>Что произошло в остроге</summary><ol>{page.custody.history331.map(e=><li key={e.revision}><b>{e.stage}</b> · {e.choice}<p>{e.result}</p></li>)}</ol></details>}
     {page.economyAvailable&&<label><input type="checkbox" checked={economy} onChange={e=>setEconomy(e.target.checked)}/> Пройти действующим героем: работа, раны и припасы настоящие.</label>}
     {page.journal.at(-1)?.receipt&&(()=>{const r=page.journal.at(-1)!.receipt!;return <div><p>{r.prose}</p><p>{[r.hp&&"Здоровье "+r.hp,r.stamina&&"Силы "+r.stamina,r.xp&&"Опыт +"+r.xp,...r.items.map(i=>i.name+" "+(i.delta>0?"+":"")+i.delta),...r.wear.map(i=>i.name+" "+i.delta),r.injury].filter(Boolean).join(" · ")}</p></div>})()}
     {page.choices.map(o=>o.items?<div key={o.id}><p>{o.label}</p>{o.items.map(i=><GameButton key={i.id} disabled={busy||!!page.requiresEconomy&&!economy} onClick={()=>load(o.id,false,i.id)}>{i.label}</GameButton>)}</div>:<GameButton key={o.id} tone="quiet" disabled={busy||!!page.requiresEconomy&&!economy} onClick={()=>o.confirmAdventure?setConfirm(o.id):load(o.id)}>{o.label}</GameButton>)}
     {page.requiresCustody&&<GameButton disabled={busy} onClick={()=>setConfirm("resume-custody")}>Продолжить в остроге</GameButton>}
     {confirm&&<div><p>Продолжить действующим героем? Это уже не чтение: вещи и искры могут быть потеряны.</p><GameButton disabled={busy} onClick={()=>load(confirm,true)}>Продолжить</GameButton><GameButton disabled={busy} tone="quiet" onClick={()=>setConfirm(undefined)}>Отмена</GameButton></div>}
     {page.keepsakes?.map(k=><section key={k.key}><Goods code={k.code} name={k.name} category="QUEST" rarity="MYTHIC" defer/><p>{k.description} · {k.durability}/{k.max}</p>{k.history.length>0&&<details><summary>История вещи</summary><ul>{k.history.map((x,i)=><li key={i}>{x}</li>)}</ul></details>}{!k.present&&<GameButton disabled={busy} onClick={()=>load("recover-keepsake",false,k.key)}>Восстановить вещь</GameButton>}</section>)}
     {page.journal.length>0&&<details><summary>Пройденный путь</summary><ol>{page.journal.map((x,i)=><li key={i}>{x.label} {x.result}</li>)}</ol></details>}
    </div>:null}
  {(!expanded||error)&&<GameButton disabled={busy} onClick={()=>load()}>Открыть запись</GameButton>}
  {page?.enabled&&expanded&&<GameButton disabled={busy} tone="quiet" onClick={()=>{setExpanded(false);setError(undefined)}}>Свернуть</GameButton>}
 </section>
}
