import {useEffect,useState} from "react";
import {request} from "../api/client";
import {GameButton} from "./GameUi096";
type Entry={id:string;kind:"action"|"heard"|"rumour"|"question"|"correction";title:string;text:string;source:string;available?:boolean};
type Book={art348?:boolean;enabled:boolean;name:string;signature?:string;openQuestion?:string;sections:Record<string,Entry[]>};
const tabs=[["road","Дорога"],["people","Люди"],["things","Вещи"],["promises","Обещания"]];
const kinds={action:"Поступок",heard:"Свидетельство",rumour:"Слух",question:"Открытый вопрос",correction:"Исправление"};
export function Personal337({token,viewer}:{token:string;viewer:string}){
 const key="shron337:"+viewer;
 const [tab,setTab]=useState(()=>{try{return sessionStorage.getItem(key+":tab")||"road"}catch{return "road"}});
 const [book,setBook]=useState<Book>();const [open,setOpen]=useState(()=>{try{return sessionStorage.getItem(key+":open")==="yes"}catch{return false}});
 useEffect(()=>{let alive=true;request<Book>("/chronicle158/personal337",token).then(b=>{if(alive)setBook(b)}).catch(()=>{});return()=>{alive=false}},[token]);
 if(!book?.enabled)return null;
 return <details className="chron097-latest-fate" open={open} onToggle={e=>{setOpen(e.currentTarget.open);try{sessionStorage.setItem(key+":open",e.currentTarget.open?"yes":"no")}catch{}}}>
 <summary>{book.art348&&import.meta.env.VITE_SHRON346_PRIVATE_ART==="1"&&<img data-book348={open?"open":"closed"} src={open?"/assets/art348-private/book-open.webp":"/assets/art348-private/book-closed.webp"} loading="lazy" decoding="async" alt="" style={{width:70,height:70,objectFit:"contain",verticalAlign:"middle"}} onError={e=>e.currentTarget.hidden=true}/>} Личная книга · {book.name}</summary><div style={{minWidth:0,overflowWrap:"anywhere"}}>
 {book.openQuestion&&<p>Открытый вопрос: {book.openQuestion}</p>}
 <nav style={{display:"grid",gridTemplateColumns:"repeat(2,minmax(0,1fr))",gap:4}}>{tabs.map(([id,label])=><GameButton key={id} aria-pressed={tab===id} onClick={()=>{setTab(id);try{sessionStorage.setItem(key+":tab",id)}catch{}}}>{label}</GameButton>)}</nav>
 {!book.sections[tab]?.length&&<p>Подтверждённых записей пока нет.</p>}
 {(book.sections[tab]||[]).map(e=><details key={e.id}><summary>{kinds[e.kind]} · {e.title}</summary><p>{e.text}</p><small>{e.source}{e.available===false?" · Недоступно":""}</small></details>)}
 </div></details>
}
