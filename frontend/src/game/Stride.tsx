import React from "react";
import {useForeground136} from "../lifecycle/foreground136";
import {leg} from "./stride.mjs";

type Route={travel:Animation;length:number;duration:number;projectedLength:number;segments:{offset:number;horizontal:number;from:number;length:number;start:number;facing:number}[]};
export const routes=new WeakMap<HTMLElement,Route>();
const ticks=new Set<{draw:(now:number)=>void;moving:()=>boolean}>();
let raf=0,timer:number|undefined,last=-100;
function stopScheduled(){
  if(raf)cancelAnimationFrame(raf);
  if(timer!==undefined)window.clearTimeout(timer);
  raf=0;timer=undefined;
}
function active(){return Array.from(ticks).some(t=>t.moving());}
function schedule(){
  if(!ticks.size||raf||timer!==undefined)return;
  if(active())raf=requestAnimationFrame(frame);
  else timer=window.setTimeout(()=>{timer=undefined;raf=requestAnimationFrame(frame);},120);
}
export function wakeStride(){
  if(!ticks.size)return;
  if(timer!==undefined){window.clearTimeout(timer);timer=undefined;}
  if(!raf)raf=requestAnimationFrame(frame);
}
function frame(now:number){
  raf=0;
  const moving=active();
  if(now-last>=(moving?31:115)){
    last=now;
    ticks.forEach(t=>t.draw(now));
  }
  schedule();
}
let atlas:HTMLImageElement|undefined;
// Artist-specific hem contours, kept in source pixels. Preserve the walking stick,
// apron, basket, bow and other signature details above the new pair of legs.
const cuts:Record<string,[number,number,string]>={
  wanderer:[52,44,"M0 0H116V155H79V96L69 107L51 111L38 104L29 111L24 129L17 131H0Z"],
  fisherman:[52,44,"M0 0H116V155H79V96L69 107L51 111L38 104L29 111L24 129L17 131H0Z"],
  guardsman:[58,44,"M0 0H116V131L81 128L62 114L58 108L45 106L26 111H0Z"],
  hunter:[55,43,"M0 0H116V155H84L75 100L63 106L50 103L27 106H0Z"],
  craftsman:[61,44,"M0 0H116V124L70 128L60 135H0Z"],
  fisher:[60,37,"M0 0H116V116L77 113L66 111L58 116L42 115L42 132H0Z"],
  herbalist:[51,36,"M0 0H116V137L55 142L33 140H0Z"],
  scout:[57,37,"M0 0H116V145L99 133L82 124L68 114L54 105L28 102H0Z"]
};
export function Stride({preset,covered=false}:{preset:string;covered?:boolean}){
  const foreground=useForeground136();
  const ref=React.useRef<HTMLCanvasElement>(null);
  React.useEffect(()=>{
    if(!foreground||covered)return;
    const canvas=ref.current!;
    const host=canvas.closest<HTMLElement>(".traveller")!;
    const image=host.querySelector<HTMLImageElement>(".poses")!;
    const parts=preset.split("_"),cut=cuts[parts[2]];
    const motion=matchMedia("(prefers-reduced-motion: reduce)");
    if(!cut||!window.Path2D)return;
    const [cx,neck,path]=cut;
    const hem=new Path2D(path);
    const row=parts[1]==="f"?96:0;
    const ctx=canvas.getContext("2d");
    if(!ctx)return;
    let disposed=false;
    const seed=Math.random()*6;
    const draw=(now:number)=>{
      if(!atlas)return;
      const route=routes.get(host);
      const progress=route?Math.min(1,Number(route.travel.currentTime)/route.duration):1;
      const moving=route&&progress<1&&route.travel.playState!=="idle";
      const distance=moving?progress*route.length:0;
      // Ease in/out of the planted rest stance at the ends of each trip.
      const weight=moving?Math.min(1,distance/16,(route.length-distance)/16):0;
      const segment=moving?route.segments.find(s=>s.offset>=progress):undefined;
      const breath=Math.sin(now*Math.PI/1600+seed);
      const sway=Math.sin(distance*Math.PI/44)*weight;
      ctx.setTransform(2,0,0,2,116,0);
      ctx.clearRect(-58,0,116,155);
      const piece=(i:number,x:number,y:number,w:number,h:number)=>{
        ctx.drawImage(atlas!,4+i*64,row+4,56,88,x,y,w,h);
      };
      let bob=0;
      for(const side of [1,-1]){
        const foot=leg(distance,side,(segment?.horizontal??1)*weight);
        const {x,hip,kx,ky}=foot;
        const y=145+(foot.y-145)*weight;
        bob=(hip-87)*weight;
        function link(i:number,ax:number,ay:number,bx:number,by:number,width:number){
          ctx!.save();
          ctx!.translate(ax,ay);
          ctx!.rotate(-Math.atan2(bx-ax,by-ay));
          piece(i,-width/2,-5,width,Math.hypot(bx-ax,by-ay)+10);
          ctx!.restore();
        }
        ctx.save();
        if(side===1)ctx.globalAlpha=.93;
        link(0,7*side,hip,kx,ky,16);
        link(1,kx,ky,x,y,12);
        piece(2,x-6,y-(row?4:11),19,row?13:20);
        ctx.restore();
      }
      ctx.save();
      ctx.globalCompositeOperation="source-atop";
      ctx.fillStyle=row?"rgba(31,20,15,.38)":"rgba(22,17,12,.30)";
      ctx.fillRect(-58,0,116,155);
      ctx.restore();
      ctx.save();
      ctx.translate(0,bob);
      ctx.rotate(.012*breath+.022*sway);
      ctx.translate(-cx,0);
      ctx.clip(hem);
      // Articulated neck. The one-pixel overlap protects against fractional seams.
      ctx.drawImage(image,0,neck-1,116,156-neck,0,neck-1,116,156-neck);
      ctx.translate(cx,neck);
      ctx.rotate(-.024*breath-.03*sway);
      ctx.drawImage(image,0,0,116,neck,-cx,-neck,116,neck);
      ctx.restore();
      if(!canvas.dataset.ready)canvas.dataset.ready="true";
    };
    const tick={draw,moving:()=>routes.get(host)?.travel.playState==="running"};
    let generation=0;
    const detach=()=>{
      ticks.delete(tick);
      if(!ticks.size)stopScheduled();
    };
    const sync=()=>{
      const ticket=++generation;
      detach();
      delete canvas.dataset.ready;
      if(disposed||motion.matches)return;
      if(!atlas){atlas=new Image();atlas.src="/assets/0513/stride.png"}
      Promise.all([atlas.decode(),image.decode()]).then(()=>{
        if(disposed||motion.matches||ticket!==generation)return;
        draw(performance.now());
        ticks.add(tick);
        schedule();
      }).catch(()=>{ /* Original pose strip stays visible on decode failure. */ });
    };
    sync();
    motion.addEventListener("change",sync);
    return ()=>{disposed=true;detach();motion.removeEventListener("change",sync)};
  },[preset,foreground,covered]);
  return <canvas ref={ref} className="stride" width={232} height={310}/>;
}
