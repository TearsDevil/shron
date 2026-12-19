import {forwardRef,memo,useEffect,useId,useRef,useState,type ButtonHTMLAttributes,type HTMLAttributes,type ReactNode} from "react";
import {TravelIcon} from "./TrailIcon095";
import "./gameUi096.css";

type Tone="primary"|"quiet"|"danger";
type Control=ButtonHTMLAttributes<HTMLButtonElement>&{tone?:Tone;icon?:ReactNode};
const cx=(base:string,other?:string)=>other?base+" "+other:base;

export const GameButton=forwardRef<HTMLButtonElement,Control>(function GameButton(
 {tone="quiet",icon,className,type="button",children,...props},ref,
){
 return <button {...props} type={type} ref={ref} data-ui096-tone={tone} className={cx("ui096-button",className)}>
  {icon&&<span className="ui096-control-icon" aria-hidden="true">{icon}</span>}{children}
 </button>;
});
export const GameMedallion=forwardRef<HTMLButtonElement,Control>(function GameMedallion(
 {className,...props},ref,
){
 return <GameButton {...props} ref={ref} className={cx("ui096-medallion",className)}/>;
});
export function GameHeading({title,eyebrow,art,children,className,titleId}:{
 title:string;titleId?:string;eyebrow?:string;art?:ReactNode;children?:ReactNode;className?:string;
}){
 return <header className={cx("ui096-heading",className)}>
  {art&&<div className="ui096-heading-art" aria-hidden="true">{art}</div>}
  <div className="ui096-heading-copy">{eyebrow&&<small>{eyebrow}</small>}<h2 id={titleId}>{title}</h2></div>
  {children&&<div className="ui096-heading-actions">{children}</div>}
 </header>;
}
export function GameMeter({value,max,label,kind="wear",compact=false}:{
 value:number;max:number;label:string;kind?:"wear"|"health"|"energy";compact?:boolean;
}){
 if(max<=0)return null;
 const clamped=Math.max(0,Math.min(max,value));
 return <span className="ui096-meter" data-kind={kind} data-compact={compact||undefined}>
  {!compact&&<span>{label} <b>{value}/{max}</b></span>}
  <meter min={0} value={clamped} max={max} aria-label={label}>{value} / {max}</meter>
 </span>;
}
const rarities:Readonly<Record<string,string>>={TRASH:"Низкое качество",COMMON:"Обычное",FINE:"Добротное",ENCHANTED:"Зачарованное",MYTHIC:"Мифическое"};
function rank(code?:string){return code&&Object.hasOwn(rarities,code)?code:undefined;}
export function GameRarity({code}:{code?:string}){
 const value=rank(code);
 return value?<span className="ui096-rarity" data-rarity={value}>{rarities[value]}</span>:null;
}
type Tile=ButtonHTMLAttributes<HTMLButtonElement>&{
 art:ReactNode;count?:number;rarity?:string;equipped?:boolean;durability?:{value:number;max:number};
};
export const GameItemTile=memo(forwardRef<HTMLButtonElement,Tile>(function GameItemTile(
 {art,count,rarity,equipped,durability,children,className,type="button",...props},ref,
){
 return <button {...props} type={type} ref={ref} data-rarity={rank(rarity)} className={cx("ui096-item",className)}>
  <span className="ui096-item-art">{art}</span>
  {count!==undefined&&<b className="ui096-count">×{count}</b>}
  {equipped&&<em className="ui096-worn" aria-label="Надето">✓</em>}
  {durability&&<GameMeter label="Прочность" value={durability.value} max={durability.max} compact/>}
  {children}
 </button>;
}));
export function GameHint({children,label="Подсказка",icon,className}:{
 children:ReactNode;label?:string;icon?:ReactNode;className?:string;
}){
 const [open,setOpen]=useState(false),id=useId();
 return <div className={cx("ui096-hint",className)} onKeyDown={e=>{if(e.key==="Escape"&&open){e.stopPropagation();setOpen(false);}}}>
  <GameMedallion aria-label={label} aria-controls={open?id:undefined} aria-expanded={open} onClick={()=>setOpen(!open)}
   icon={icon??<TravelIcon name="note"/>}/>
  {open&&<aside id={id} className="ui096-hint-copy" aria-label={label}>{children}</aside>}
 </div>;
}
export function GameNotice({children,className,tone="quiet"}:{children:ReactNode;className?:string;tone?:Tone}){
 return <div className={cx("ui096-notice",className)} data-ui096-tone={tone} role="status">{children}</div>;
}

export function GameConfirm({title,description,ok="Подтвердить",cancel="Отмена",busy,onConfirm,onCancel}:{
 title:string;description:string;ok?:string;cancel?:string;busy?:boolean;onConfirm:()=>void;onCancel:()=>void;
}){
 const id=useId(),label=useId(),ref=useRef<HTMLDialogElement>(null);
 useEffect(()=>{
  const dialog=ref.current,origin=document.activeElement;
  if(dialog&&!dialog.open)dialog.showModal();
  return ()=>{if(dialog?.open)dialog.close();if(origin instanceof HTMLElement&&origin.isConnected)origin.focus({preventScroll:true});};
 },[]);
 return <dialog ref={ref} className="ui096-confirm" aria-labelledby={label} aria-describedby={id} onCancel={e=>{e.preventDefault();e.stopPropagation();if(!busy)onCancel();}}>
  <GameHeading title={title} titleId={label}/>
  <p id={id}>{description}</p>
  <div><GameButton onClick={onCancel} disabled={busy} autoFocus>{cancel}</GameButton><GameButton tone="danger" onClick={onConfirm} disabled={busy}>{ok}</GameButton></div>
 </dialog>;
}

type WindowProps=Omit<HTMLAttributes<HTMLDivElement>,"children">&{
 label:string;onClose:()=>void;children:(close:()=>void)=>ReactNode;canClose?:boolean;
};
export function GameWindow({label,onClose,children,canClose=true,className,...props}:WindowProps){
 const node=useRef<HTMLDivElement>(null), focus=useRef<HTMLElement|null>(null);
 const [leaving,setLeaving]=useState(false),locked=useRef(false),timer=useRef(0);
 useEffect(()=>{
  focus.current=document.activeElement instanceof HTMLElement?document.activeElement:null;
  node.current?.querySelector<HTMLElement>(".wax-close")?.focus({preventScroll:true});
  return ()=>{clearTimeout(timer.current);if(focus.current?.isConnected)focus.current.focus({preventScroll:true});};
 },[]);
 function close(){
  if(!canClose||locked.current)return;
  locked.current=true;
  if(matchMedia("(prefers-reduced-motion: reduce)").matches){onClose();return;}
  setLeaving(true);timer.current=window.setTimeout(onClose,135);
 }
 return <div className="modal-backdrop ui096-backdrop" onClick={e=>{if(e.target===e.currentTarget)close();}} data-closing={leaving||undefined}>
  <div {...props} ref={node} role="dialog" aria-modal="true" aria-label={label} className={cx("oak-modal ui096-window",className)}
   onKeyDown={e=>{
    if((e.target as HTMLElement).closest("dialog[open]"))return;
    if(e.key==="Escape"){e.preventDefault();e.stopPropagation();close();}
    if(e.key!=="Tab"||!node.current)return;
    const controls=[...node.current.querySelectorAll<HTMLElement>("button:not([disabled]), a[href], input:not([disabled]), select:not([disabled]), summary, [tabindex='0']")]
      .filter(el=>el.offsetWidth>0&&el.offsetHeight>0);
    if(!controls.length)return;
    if(e.shiftKey&&document.activeElement===controls[0]){e.preventDefault();controls.at(-1)?.focus();}
    else if(!e.shiftKey&&document.activeElement===controls.at(-1)){e.preventDefault();controls[0].focus();}
   }}>
   {children(close)}
  </div>
 </div>;
}
