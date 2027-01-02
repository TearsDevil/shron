import {forwardRef,type ReactNode,type ButtonHTMLAttributes,type HTMLAttributes,type CSSProperties} from "react";
import {GameWindow,GameRarity} from "../GameUi096";
import {art045} from "../../sparks153/art045";
import {kit681Art,type FrameTone681} from "./assets";
import "./gameKit681.css";

type FrameProps=HTMLAttributes<HTMLElement>&{tone?:FrameTone681;as?:"section"|"div"|"article"|"header"|"footer"|"aside";title?:string;children?:ReactNode};
export function Frame681({tone="leather",as:Tag="section",title,children,style,...props}:FrameProps){
 return <Tag {...props} data-kit681="frame" data-material681={tone} style={{...style,"--kit681-frame":`url(${kit681Art.frame[tone]})`} as CSSProperties}>{title&&<h2 className="kit681-title">{title}</h2>}{children}</Tag>
}
export {Action681} from "./Action681";
export type MeterKind681="health"|"stamina"|"effort"|"wear";
export function Meter681({label,current,max,kind="health",className}:{label:string;current:number;max:number;kind?:MeterKind681;className?:string}){
 const valid=Number.isFinite(current)&&Number.isFinite(max)&&max>0;
 const value=valid?Math.max(0,Math.min(current,max)):0;
 const fill=kind==="health"?kit681Art.meter.health:kind==="wear"?kit681Art.meter.wear:kit681Art.meter.stamina;
 return <div className={className} data-kit681="meter" data-kind681={kind}><span className="kit681-meter-caption"><span>{label}</span><strong>{valid?`${current}/${max}`:"—"}</strong></span>
 <div className="kit681-meter-track" {...valid?{role:"meter","aria-label":label,"aria-valuemin":0,"aria-valuemax":max,"aria-valuenow":value}:{role:"img","aria-label":label+": нет данных"}} style={{"--kit681-meter-fill":`url(${fill})`,"--kit681-meter-ratio":(valid?100*value/max:0)+"%"} as CSSProperties}><i aria-hidden="true"/></div></div>
}
type SlotProps=ButtonHTMLAttributes<HTMLButtonElement>&{rarity?:string;equipped?:boolean;broken?:boolean;count?:number;caption?:ReactNode;durability?:{value:number;max:number}};
export const Slot681=forwardRef<HTMLButtonElement,SlotProps>(function Slot681({rarity,equipped=false,broken=false,count,caption,durability,type="button",children,...props},ref){
 return <button {...props} ref={ref} type={type} data-kit681="slot" data-rarity={rarity} data-equipped681={equipped||undefined} data-broken681={broken||undefined}>
  <span className="kit681-slot-art">{children}{count!=null&&<b className="kit681-count">×{count}</b>}{equipped&&<em className="kit681-worn" aria-label="Надето">✓</em>}{durability&&durability.max>0&&<span className="kit681-slot-wear" role="meter" aria-label="Прочность" aria-valuemin={0} aria-valuemax={durability.max} aria-valuenow={Math.max(0,Math.min(durability.value,durability.max))} title={`${durability.value}/${durability.max}`} style={{"--kit681-wear":Math.max(0,Math.min(100,100*durability.value/durability.max))+"%"} as CSSProperties}><i aria-hidden="true"/></span>}</span>{caption!=null&&<span className="kit681-slot-caption">{caption}</span>}
 </button>
});
export function Plate681({children,className,...props}:HTMLAttributes<HTMLSpanElement>){return <span {...props} className={className} data-kit681="plate">{children}</span>}
export function Tip681({label,children,...props}:HTMLAttributes<HTMLDetailsElement>&{label:string}){return <details {...props} data-kit681="tip"><summary>{label}</summary><div>{children}</div></details>}
export function Nav681({children,...props}:HTMLAttributes<HTMLElement>){return <nav {...props} data-kit681="nav">{children}</nav>}

/** Five Sparks: count is a server projection, never a grant/change of life. */
export function Sparks681({count,className}:{count?:number;className?:string}){
 if(count===undefined||!Number.isInteger(count)||count<0||count>5)return null;
 return <div className={className} data-kit681="sparks" aria-label={`Искры жизни: ${count} из пяти`}><span aria-hidden="true">{[0,1,2,3,4].map(i=><img key={i} data-lit681={i<count} alt="" src={art045(i<count?"spark-lit":"spark-empty")??"/assets/0.3.0/effects/fire_0.png"} decoding="async"/>)}</span><strong>{count}/5</strong></div>
}
/** Reuse existing focus, Escape, backdrop and closing lifecycle. */
export function Dialog681({label,onClose,children,canClose=true,className}:{label:string;onClose:()=>void;children:(close:()=>void)=>ReactNode;canClose?:boolean;className?:string}){
 return <GameWindow label={label} onClose={onClose} canClose={canClose} className={className} data-kit681="dialog">{children}</GameWindow>
}
export function Notice681({children,className}:{children:ReactNode;className?:string}){
 return <Frame681 tone="leather" as="aside" role="status" className={className}>{children}</Frame681>
}
export const Rarity681=GameRarity;

/** Compact reusable material readout. Values are caller-projected, never guessed. */
export function Readout702({label,value,icon,className,...props}:HTMLAttributes<HTMLSpanElement>&{label:string;value:ReactNode;icon?:ReactNode}){
 return <span {...props} className={className} data-kit681="readout702">{icon&&<span aria-hidden="true" className="kit702-readout-icon">{icon}</span>}<span className="kit702-readout-label">{label}</span><strong>{value}</strong></span>;
}
/** Existing buttons keep their native commands and availability. Material rail
 * may wrap instead of clipping, and is also safe for the legacy footer geometry. */
export function ActionRail702({children,as:Tag="nav",className,...props}:HTMLAttributes<HTMLElement>&{as?:"nav"|"footer"|"section"}){
 return <Tag {...props} data-kit681="rail702" className={className}>{children}</Tag>;
}
export const RailEntry702=forwardRef<HTMLButtonElement,ButtonHTMLAttributes<HTMLButtonElement>&{icon?:ReactNode}>(function RailEntry702({icon,children,type="button",...props},ref){
 return <button {...props} ref={ref} type={type} data-kit681="rail-entry702">{icon}<span className="kit702-rail-label">{children}</span></button>;
});
