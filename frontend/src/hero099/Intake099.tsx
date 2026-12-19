import {useEffect,useRef,useState,type ChangeEvent} from "react";
import {GameButton,GameNotice} from "../ui/GameUi096";
import {inspectLocal099,limits099,type LocalRig099} from "./localIntake099";

export type {LocalRig099} from "./localIntake099";
type Status099={kind:"checking"|"ready"|"error";message:string};
export function Intake099({onAccepted}:{onAccepted?:(value?:LocalRig099)=>void}){
 const input=useRef<HTMLInputElement>(null);
 const running=useRef<AbortController>();
 const ownedUrls=useRef<string[]>([]);
 const [status,setStatus]=useState<Status099>();
 function release(){
  running.current?.abort();running.current=undefined;
  for(const url of ownedUrls.current)URL.revokeObjectURL(url);
  ownedUrls.current=[];
 }
 useEffect(()=>()=>release(),[]);
 function clear(){
  release();
  onAccepted?.(undefined);
  setStatus(undefined);
  if(input.current)input.current.value="";
 }
 async function pick(event:ChangeEvent<HTMLInputElement>){
  const files=Array.from(event.currentTarget.files??[]);
  event.currentTarget.value="";
  if(!files.length)return;
  clear();
  const job=new AbortController();
  running.current=job;
  setStatus({kind:"checking",message:"Проверяем формат, размеры, прозрачность и точки опоры…"});
  try{
   const {rig,images}=await inspectLocal099(files,job.signal);
   if(job.signal.aborted)return;
   const urls:Record<string,string>=Object.create(null);
   for(const [name,image] of images){
    const url=URL.createObjectURL(image);
    ownedUrls.current.push(url);urls[name]=url;
   }
   onAccepted?.({rig,urls:Object.freeze(urls)});
   setStatus({kind:"ready",message:`PNG в пакете: ${images.size}. Пиксельные проверки пройдены; позу и хват ещё нужно оценить визуально.`});
  }catch(error){
   if(job.signal.aborted)return;
   release();
   onAccepted?.(undefined);
   setStatus({kind:"error",message:error instanceof Error?error.message:"Не удалось проверить пакет."});
  }finally{if(running.current===job)running.current=undefined;}
 }
 return <section className="hero099-intake" aria-label="Локальная приёмка слоёв героя">
  <h2>Проверить слои героя</h2>
  <p>Выбери вместе один манифест JSON и его PNG (RGBA, до {limits099.pngs} файлов). Пакет остаётся в этом окне, не отправляется и не сохраняется.</p>
  <input aria-label="Манифест JSON и слои PNG" ref={input} type="file" accept=".json,.png" multiple hidden onChange={event=>void pick(event)}/>
  <div className="hero099-intake-actions">
   <GameButton tone="primary" onClick={()=>input.current?.click()}>{status?"Выбрать другой пакет":"Выбрать файлы"}</GameButton>
   {status&&<GameButton onClick={clear}>{status.kind==="checking"?"Отменить":"Очистить"}</GameButton>}
  </div>
  {status&&<GameNotice tone={status.kind==="error"?"danger":"quiet"}>{status.message}</GameNotice>}
 </section>;
}
export default Intake099;
