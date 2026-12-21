import {isForeground136,subscribeForeground136} from "../lifecycle/foreground136";
import { useEffect, useRef, useState, type PointerEvent } from "react";
export const WORLD_W=756, WORLD_H=1344;
type Point={x:number;y:number};
export type View=Point & {scale:number;zoom:number;width:number;height:number};
const clamp=(n:number,lo:number,hi:number)=>Math.max(lo,Math.min(hi,n));
export function bounded(width:number,height:number,zoom:number,x:number,y:number):View{
 const scale=Math.max(width/WORLD_W,height/WORLD_H)*zoom;
 return {width,height,zoom,scale,x:clamp(x,width-WORLD_W*scale,0),y:clamp(y,height-WORLD_H*scale,0)};
}
const midpoint=(a:Point,b:Point)=>({x:(a.x+b.x)/2,y:(a.y+b.y)/2});
const distance=(a:Point,b:Point)=>Math.hypot(a.x-b.x,a.y-b.y);
export function useWorldCamera(visible=true){
 const surface=useRef<HTMLDivElement>(null),contacts=useRef(new Map<number,Point>());
 const pointerOrigin=useRef<Point>(),dragged=useRef(false),suppress=useRef(0),frame=useRef(0);
 const model=useRef<View>(bounded(1,1,1,0,0));const [view,setView]=useState(model.current);
 const apply=(v:View)=>{model.current=v;setView(v);};
 const halt=()=>{cancelAnimationFrame(frame.current);frame.current=0;};
 useEffect(()=>{
  const host=surface.current;
  if(!host||!visible)return;
  const resize=()=>{
   halt();const {width,height}=host.getBoundingClientRect();if(!width||!height)return;
   const scale=Math.max(width/WORLD_W,height/WORLD_H);
   apply(bounded(width,height,1,(width-WORLD_W*scale)/2,(height-WORLD_H*scale)/2));
  };
  const observer=new ResizeObserver(resize);observer.observe(host);resize();
  const unsubscribe=subscribeForeground136(()=>{
   if(isForeground136())return;
   halt();
   contacts.current.clear();
   pointerOrigin.current=undefined;
   dragged.current=false;
  });
  return()=>{unsubscribe();observer.disconnect();halt();contacts.current.clear();pointerOrigin.current=undefined;dragged.current=false;};
 },[visible]);
 const local=(e:PointerEvent<HTMLDivElement>)=>{const r=e.currentTarget.getBoundingClientRect();return {x:e.clientX-r.left,y:e.clientY-r.top};};
 const down=(e:PointerEvent<HTMLDivElement>)=>{
  if(!isForeground136()||(e.pointerType==="mouse"&&e.button!==0))return;
  halt();const now=local(e);contacts.current.set(e.pointerId,now);
  if(contacts.current.size===1){dragged.current=false;pointerOrigin.current=now;}
  else {dragged.current=true;e.currentTarget.setPointerCapture(e.pointerId);}
 };
 const move=(e:PointerEvent<HTMLDivElement>)=>{
  const c=contacts.current,prev=c.get(e.pointerId);if(!prev)return;
  const now=local(e),origin=pointerOrigin.current,current=model.current;
  if(c.size===1&&!dragged.current&&origin&&distance(now,origin)<6)return;
  dragged.current=true;e.currentTarget.setPointerCapture(e.pointerId);
  const partner=[...c].find(([id])=>id!==e.pointerId)?.[1];c.set(e.pointerId,now);
  if(partner){
   const before=midpoint(prev,partner),after=midpoint(now,partner);
   const ratio=distance(now,partner)/Math.max(1,distance(prev,partner));
   const zoom=clamp(current.zoom*ratio,1,2.4),relative=zoom/current.zoom;
   apply(bounded(current.width,current.height,zoom,after.x-(before.x-current.x)*relative,after.y-(before.y-current.y)*relative));
  } else apply(bounded(current.width,current.height,current.zoom,current.x+now.x-prev.x,current.y+now.y-prev.y));
 };
 const finish=(e:PointerEvent<HTMLDivElement>)=>{
  contacts.current.delete(e.pointerId);
  if(dragged.current)suppress.current=Date.now()+320;
  if(e.currentTarget.hasPointerCapture(e.pointerId))e.currentTarget.releasePointerCapture(e.pointerId);
 };
 const center=(x:number,y:number,zoom=1,screenY=.49)=>{
  halt();const from=model.current;
  const factor=Math.max(from.width/WORLD_W,from.height/WORLD_H)*zoom;
  const to=bounded(from.width,from.height,zoom,from.width*.5-x*factor,from.height*screenY-y*factor);
  if(matchMedia("(prefers-reduced-motion: reduce)").matches){apply(to);return;}
  const at=performance.now();
  const animate=(now:number)=>{
   if(!isForeground136()){frame.current=0;return;}
   const p=Math.min(1,(now-at)/290),e=1-(1-p)**3;
   apply(bounded(from.width,from.height,from.zoom+(to.zoom-from.zoom)*e,from.x+(to.x-from.x)*e,from.y+(to.y-from.y)*e));
   frame.current=p<1?requestAnimationFrame(animate):0;
  };
  frame.current=requestAnimationFrame(animate);
 };
 return {surface,view,center,allowTap:()=>Date.now()>=suppress.current,gestures:{onPointerDown:down,onPointerMove:move,onPointerUp:finish,onPointerCancel:finish,onPointerLeave:(e:PointerEvent<HTMLDivElement>)=>{if(!e.currentTarget.hasPointerCapture(e.pointerId))finish(e);}}};
}
