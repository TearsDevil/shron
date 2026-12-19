import type {HuntRegion} from "../hunt087/api";
import { createPortal } from "react-dom";
import { useWorldCamera } from "./world079Camera";
import { useEffect, useRef, useState, type CSSProperties } from "react";
import { Application, Assets, Container, Graphics, Sprite, type Texture } from "pixi.js";
import { request } from "../api/client";
import type { Mire } from "../mire063/api";
import "./world078.css";
import {privateWorldArt as privateAssets,worldArtRoot as artRoot,worldGroundUrl as baseUrl} from "./world082Ground";

const W=756,H=1344;
const points=[
 {title:"Изба",x:.50,y:.522,anchor:.85,w:205,art:"shelter"},
 {title:"Болотные земли",x:.405,y:.733,anchor:.903,w:126,art:"swamp_gate"},
 {title:"Сухой Кряж",x:.63,y:.182,anchor:.938,w:171,art:"belltower"}
] as const;
export function warmWorldMapArt():void{
 if(privateAssets)for(const p of points)void texture(p.art);
}
const textureCache=new Map<string,Promise<Texture|undefined>>();
function texture(id:string){
 const key=artRoot+id+".webp";
 if(!textureCache.has(key))textureCache.set(key,Assets.load<Texture>(key).catch(()=>{
  textureCache.delete(key);return undefined;
 }));
 return textureCache.get(key)!;
}
type Entry={open:boolean; reopen?:boolean; action:()=>void};
type Props={token:string;home:()=>void;trails:()=>void; mire:Entry; ridge:Entry; busy:boolean; hunt?:Partial<Record<HuntRegion,()=>void>>};

function terrain(){
 const g=new Graphics().rect(0,0,W,H).fill(0x1d3432);
 for(let i=0;i<20;i++){
  const y=i*74,x=W*(.52+.22*Math.sin(i*.62));
  g.ellipse(x,y,390,128).fill(i%3===0?0x2d443a:0x273c36);
 }
 g.moveTo(420,215).bezierCurveTo(150,460,590,555,273,1020).bezierCurveTo(40,1170,550,1270,510,1344)
  .stroke({width:90,color:0x314e51});
 g.moveTo(477,244).bezierCurveTo(292,460,515,584,377,702).bezierCurveTo(270,835,386,917,307,990)
  .stroke({width:6,color:0x988266,alpha:.6});
 for(let i=0;i<110;i++){
  const x=(i*89)%749,y=(i*137)%1325;
  if(points.some(p=>Math.hypot(x-p.x*W,y-p.y*H)<80))continue;
  const h=12+i%14;
  g.poly([x-9,y,x+8,y,x+1,y-h]).fill(i%2?0x172b2a:0x304b42);
 }
 return g;
}

export default function LivingWorldMap({token,home,trails,mire,ridge,busy,hunt}:Props){
 const map=useWorldCamera(),viewRef=useRef(map.view),renderFrame=useRef(()=>{}),swipe=useRef<number>(),closeButton=useRef<HTMLButtonElement>(null);
 viewRef.current=map.view;
 const mount=useRef<HTMLDivElement>(null),admission=useRef({mire:false,ridge:false});
 const [active,setActive]=useState(-1),[render,setRender]=useState("static"),[baseReady,setBaseReady]=useState(false);
 const basePainted=useRef(false);
 const [rendererCanStart,allowRenderer]=useState(!privateAssets);
 useEffect(()=>{
  if(rendererCanStart)return;
  // Slow/missing image: keep the original procedural map available.
  const timer=window.setTimeout(()=>allowRenderer(true),1100);
  return()=>window.clearTimeout(timer);
 },[rendererCanStart]);
 useEffect(()=>{
  if(!baseReady||rendererCanStart)return;
  let second=0;
  const first=requestAnimationFrame(()=>{second=requestAnimationFrame(()=>{
   performance.mark("shron-map:ground-frame");allowRenderer(true);
  });});
  return()=>{cancelAnimationFrame(first);cancelAnimationFrame(second);};
 },[baseReady,rendererCanStart]);
 const [status,setStatus]=useState<Record<number,{label:string;goal?:string}>>({});
 useEffect(()=>{
  if(active<1||!(active===1?mire.open:ridge.open))return;
  const abort=new AbortController();
  const show=(label:string,goal?:string)=>{if(!abort.signal.aborted)setStatus(old=>({...old,[active]:{label,goal}}));};
  if(active===1){void request<Mire>("/v063/mire",token,undefined,abort.signal).then(p=>{
   show(p.status==="complete"?"Глава завершена":p.status==="decision"?"Босс побеждён":p.bossDiscovered?"Босс обнаружен":"Расследование",p.objective);
  }).catch(()=>{});}
  else {void request<{step:string;objective?:string}>("/v067/ridge",token,undefined,abort.signal).then(p=>{
   show(p.step==="complete"?"Глава завершена":["decision","report"].includes(p.step)?"Босс побеждён":["tower_prep","battle"].includes(p.step)?"Босс обнаружен":"Расследование",p.objective);
  }).catch(()=>{});}
  return()=>abort.abort();
 },[active,token,mire.open,ridge.open]);
 admission.current={mire:mire.open,ridge:ridge.open};
 useEffect(()=>{
  const host=mount.current;if(!host||!rendererCanStart)return;
  const motion=window.matchMedia("(prefers-reduced-motion: reduce)");
  const limited=motion.matches||(navigator.hardwareConcurrency||4)<4;
  const app=new Application();
  performance.mark("shron-map:shell");
  // Start cache lookup/network/decode in parallel with WebGL init, not after it.
  const structureArt=privateAssets?Promise.all(points.map(p=>texture(p.art))):undefined;
  let effectsTimer:number|undefined;
  let dead=false, ready=false,disposed=false,resize:ResizeObserver|undefined;
  let changed=()=>{};
  const destroy=()=>{if(disposed||!ready)return;disposed=true;window.clearTimeout(effectsTimer);resize?.disconnect();document.removeEventListener("visibilitychange",changed);motion.removeEventListener("change",changed);app.destroy(true,{children:true});};
  async function begin(){
   await app.init({backgroundAlpha:0,antialias:!limited,autoStart:false,resolution:Math.min(devicePixelRatio,limited?1:1.5),autoDensity:true,preference:"webgl"});
   ready=true;
   if(dead){destroy();return;}
   performance.mark("shron-map:renderer");
   app.canvas.setAttribute("aria-hidden","true");host!.appendChild(app.canvas);
   const world=new Container(),camera=new Container(), backdrop=new Container(), landmarks=new Container(), atmosphere=new Container();
   app.stage.addChild(world);world.addChild(camera);camera.addChild(backdrop,landmarks,atmosphere);
   const placeholder=terrain();backdrop.addChild(placeholder);
   const paths=new Graphics();camera.addChildAt(paths,1);
   const shadow=new Graphics();landmarks.addChild(shadow);
   const fog:[Container,Container,Container]=[new Container(),new Container(),new Container()];
   const smoke=new Container(), particles=new Graphics(), lockedMist=new Graphics();
   const conceal=new Container();
   const privateLandmark: (Sprite|undefined)[]=[];
   const privateMist: (Sprite|undefined)[]=[];
   atmosphere.addChild(...fog,lockedMist,conceal,smoke,particles);
   const fallbackStructures=new Graphics();landmarks.addChild(fallbackStructures);
   for(const [i,p] of points.entries()){
    const x=p.x*W,y=p.y*H;
    shadow.ellipse(x,y+5,p.w*.35,14).fill({color:0x081517,alpha:.58});
    fallbackStructures.rect(x-p.w*.26,y-p.w*.31,p.w*.52,p.w*.31).fill(0x524a39);
    if(i===2) fallbackStructures.rect(x-23,y-140,46,130).fill(0x43433b);
    fallbackStructures.poly([x-p.w*.32,y-p.w*.31,x,y-p.w*.59,x+p.w*.32,y-p.w*.31]).fill(0x342f2b);
   }
   for(let i=0;i<fog.length;i++){
    const layer=new Graphics();fog[i].addChild(layer);
    for(let n=0;n<7;n++)layer.ellipse(((n*173+i*117)%1120)-210,340+n*128+i*64,170+i*55,28+i*23).fill({color:0xa4c1b6,alpha:.08});
   }
   function place(layer:Container,t:Texture|undefined,x:number,y:number,width:number,ay=.5){
    if(!t)return;const s=new Sprite(t);s.anchor.set(.5,ay);s.position.set(x,y);s.width=width;s.height=width*t.height/t.width;layer.addChild(s);return s;
   }
   if(privateAssets){
    const refresh=()=>{draw(0);app.render();};
    void structureArt?.then(textures=>{
     if(dead)return;
     for(const [i,p] of points.entries())privateLandmark[i]=place(landmarks,textures[i],p.x*W,p.y*H,p.w,p.anchor);
     if(textures.every(Boolean))fallbackStructures.visible=false;
     refresh();
     performance.mark("shron-map:landmarks");
    });
    // The map stays interactive while decorative assets upload.
    effectsTimer=window.setTimeout(()=>void Promise.all(["fog_low","fog_dense","smoke"].map(texture)).then(([low,dense,wisp])=>{
     if(dead)return;
     for(const i of [1,2]){const p=points[i];privateMist[i]=place(conceal,dense,p.x*W,p.y*H-40,425);}
     for(let i=0;i<3;i++){const veil=place(fog[i],i%2?dense:low,W/2,330+i*365,W*1.30);if(veil)veil.alpha=[.21,.17,.27][i];}
     place(smoke,wisp,0,0,124,.86);
     refresh();
     performance.mark("shron-map:effects");
    }),170);
   }
   let time=0;
   const syncView=()=>{const v=viewRef.current;world.scale.set(v.scale);world.position.set(v.x,v.y);placeholder.visible=!basePainted.current;};
   renderFrame.current=()=>{syncView();if(!app.ticker.started)app.render();};
   const fit=()=>{const {width,height}=host!.getBoundingClientRect();app.renderer.resize(Math.max(1,width),Math.max(1,height));syncView();app.render();};
   resize=new ResizeObserver(fit);resize.observe(host!);fit();
   let mireMist=admission.current.mire?0:1,ridgeMist=admission.current.ridge?0:1;
   const draw=(dt:number)=>{
    time+=dt;
    const k=motion.matches?0:time;
    syncView();
    fog.forEach((f,i)=>{f.x=Math.sin(k/(6+i)+i)*(32+i*15);f.y=Math.cos(k/(10+i)+i)*13;});
    mireMist+=((admission.current.mire?0:1)-mireMist)*.055;
    ridgeMist+=((admission.current.ridge?0:1)-ridgeMist)*.055;
    lockedMist.clear();paths.clear();
    for(const [index,visible] of [[1,admission.current.mire],[2,admission.current.ridge]] as const)if(visible){const p=points[index];const o=points[0];for(let j=1;j<22;j++){const t=j/22;paths.circle(W*(o.x+(p.x-o.x)*t+Math.sin(Math.PI*t)*.045),H*(o.y+(p.y-o.y)*t),3).fill({color:0xe6b579,alpha:.72});}}
    for(const [index,strength] of [[1,mireMist],[2,ridgeMist]] as const){
     const q=points[index];
     const landmark=privateLandmark[index];if(landmark)landmark.alpha=1-strength*.96;
     const veil=privateMist[index];
     if(veil){veil.alpha=strength*.82;veil.x=W*q.x+Math.sin(k/9+index)*26;veil.y=H*q.y-55+Math.cos(k/7+index)*12;}
     else if(strength>.01)for(let j=0;j<11;j++)
      lockedMist.ellipse(W*q.x+Math.sin(k/8+j)*39,H*q.y-45+j*4,166-j*8,105-j*5).fill({color:0x8cafa6,alpha:strength*.046});
    }
    const sx=points[0].x*W-21,sy=points[0].y*H-116;
    smoke.position.set(sx+Math.sin(k/3)*17,sy-(k*13)%48);smoke.alpha=.64-(k*.14)% .45;
    particles.clear().ellipse(336,654,14,9).fill({color:0xe9a75e,alpha:.18+Math.sin(k*2)*.07});
    particles.ellipse(369,664,10,7).fill({color:0xedb068,alpha:.16+Math.sin(k*2+.6)*.06});
    for(let i=0;i<5;i++){
     const life=(k*.23+i*.23)%1;
     particles.ellipse(sx+life*36,sy-life*78,10+life*27,6+life*13).fill({color:0xb8c9bc,alpha:.15*(1-life)});
    }
    for(let i=0;i<(limited?7:16);i++){
     const x=190+(i*39)%425+Math.sin(k+i)*9,y=490+(i*103)%635;
     particles.circle(x,y,1+i%3).fill({color:i%2?0xa9d9c1:0xddc697,alpha:.13+.12*Math.sin(k+i)});
    }
    for(let i=0;i<5;i++){
     const y=712+i*54,x=382-i*8+Math.sin(k+i)*9;
     particles.ellipse(x,y,10+i*3,1.3).fill({color:0xb4ded5,alpha:.13+.08*Math.sin(k*1.6+i)});
    }
    if(!limited&&k%19<4&&k>12){
     const x=((k%19)*216)-58,y=370+Math.sin(k*2)*10;
     particles.moveTo(x-7,y).lineTo(x,y+3).lineTo(x+7,y).stroke({color:0x0d1d1b,width:2});
    }
   };
   app.ticker.maxFPS=limited?24:40;app.ticker.add(tick=>draw(tick.deltaMS/1000));
   changed=()=>{if(document.hidden||motion.matches){app.stop();draw(0);app.render();}else app.start();};
   setRender("pixi");draw(0);changed();
   performance.mark("shron-map:first-canvas");
   document.addEventListener("visibilitychange",changed);motion.addEventListener("change",changed);
  }
  void begin().catch(()=>{destroy();if(!dead)setRender("static");});
  return()=>{dead=true;window.clearTimeout(effectsTimer);renderFrame.current=()=>{};destroy();};
 },[rendererCanStart]);
 useEffect(()=>renderFrame.current(),[map.view,baseReady]);
 useEffect(()=>{
  const previous=document.activeElement instanceof HTMLElement?document.activeElement:null;
  closeButton.current?.focus({preventScroll:true});
  const old=document.body.style.overflow;
  document.body.style.overflow="hidden";
  return()=>{document.body.style.overflow=old;previous?.focus({preventScroll:true});};
 },[]);
 const entry=active===1?mire:ridge;
 const [sheetDrag, setSheetDrag]=useState(0);
 const closeSheet=()=>{setActive(-1);setSheetDrag(0);swipe.current=undefined;};
 const select=(index:number)=>{
  setActive(index);
  const p=points[index];
  map.center(p.x*W,p.y*H,1.35,.44);
 };
 const onCancel=()=>{if(active>=0)closeSheet();else home();};
 const markBaseReady=()=>{
  if(basePainted.current)return;
  basePainted.current=true;
  performance.mark("shron-map:base-paint");
  setBaseReady(true);
 };
 return createPortal(<section className="world079" aria-label="Живая карта долины" role="dialog" aria-modal="true" tabIndex={-1}
  onKeyDown={e=>{if(e.key==="Escape"){e.stopPropagation();onCancel();}}}>
  <div ref={map.surface} className="world079__map" data-render={baseReady?"private-art":render} data-renderer={render} data-zoom={map.view.zoom.toFixed(3)}
   data-offset-x={map.view.x.toFixed(2)} data-offset-y={map.view.y.toFixed(2)} {...map.gestures}>
   {privateAssets&&<img className="world079__ground" src={baseUrl} alt="" draggable={false} width={W} height={H}
    fetchPriority="high" onLoad={markBaseReady} onError={()=>allowRenderer(true)}
    style={{opacity:baseReady?1:0,transform:`translate3d(${map.view.x}px,${map.view.y}px,0) scale(${map.view.scale})`}}/>}
   <div ref={mount} className="world079__canvas" aria-hidden="true"/>
   {points.map((p,i)=>{
    const allowed=i===0||(i===1?mire:ridge).open;
    const state=i===0?"Здесь":!allowed?"Закрыто":(i===1?mire:ridge).reopen?"Продолжить":status[i]?.label??"Доступно";
    const title=p.title;
    const mark=state==="Босс обнаружен"?"danger":state==="Продолжить"?"quest":"available";
    return <button key={p.art} type="button" className="world079__point" data-area={p.art} data-locked={!allowed}
     style={{"--x":map.view.x+p.x*W*map.view.scale+"px","--y":map.view.y+p.y*H*map.view.scale+"px"} as CSSProperties}
     aria-label={title+" · "+state} aria-pressed={i===active} onClick={e=>{if(e.detail===0||map.allowTap())select(i);}}>
     <span className="world079__marker">{privateAssets&&allowed?<img alt="" width="28" height="28" draggable={false} src={"/assets/world078-private/world_map_marker_"+mark+".webp"}/>:allowed?"◆":"•"}</span><b>{title}</b>
    </button>;
   })}
  </div>
  <div className="world079__top">
   <h2>Карта долины</h2>
   <button ref={closeButton} type="button" aria-label="Закрыть карту" onClick={home}>✕</button>
  </div>
  <div className="world079__controls">
   <button type="button" onClick={()=>{closeSheet();map.center(points[0].x*W,points[0].y*H);}} aria-label="Центрировать на избе">⌂</button>
   <button type="button" onClick={trails}>Ближние тропы</button>
  </div>
  {active>=0&&<div className="world079__sheet" data-area-sheet={points[active].art}
   style={{"--drag":sheetDrag+"px"} as CSSProperties} aria-live="polite">
   <div className="world079__grip" role="presentation"
    onPointerDown={e=>{swipe.current=e.clientY;e.currentTarget.setPointerCapture(e.pointerId);}}
    onPointerMove={e=>{if(swipe.current!==undefined)setSheetDrag(Math.max(0,e.clientY-swipe.current));}}
    onPointerUp={e=>{if(swipe.current!==undefined&&e.clientY-swipe.current>48)closeSheet();else{swipe.current=undefined;setSheetDrag(0);}}}
    onPointerCancel={()=>{swipe.current=undefined;setSheetDrag(0);}}><span/></div>
   <button className="world079__sheet-close" aria-label="Свернуть сведения" type="button" onClick={closeSheet}>⌄</button>
   {privateAssets&&(active===0||entry.open)&&<img className="world079__sheet-art" alt="" src={"/assets/world078-private/world_map_"+points[active].art+".webp"}/>}
   <h3>{points[active].title}</h3>
   {active===0?<><p>Ты в избе. Здесь можно отдохнуть и подготовиться к походу.</p><button className="world079__action" type="button" onClick={home}>К очагу</button></>:
    entry.open?<><p>{status[active]?.goal??(entry.reopen?"Продолжи начатый путь.":"Открой поход, чтобы сверить цель и припасы.")}</p>
     <button className="world079__action" type="button" onClick={entry.action} disabled={busy}>{entry.reopen?"Продолжить поход":"Открыть поход"}</button></>:
    <p>{active===2?"Путь пока закрыт. Заверши расследование в Болотных землях и сдай отчёт.":"Путь пока закрыт. Поговори с Бориславом и продолжи расследование."}</p>}
   {active>0&&hunt?.[active===2?"ridge":"mire"]&&<button type="button" className="world079__action" data-hunt-region={active===2?"ridge":"mire"}
    onClick={hunt[active===2?"ridge":"mire"]} disabled={busy}>Выйти на охоту</button>}
  </div>}
 </section>,document.body);
}
