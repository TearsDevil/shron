import { useEffect, useRef, useState, type CSSProperties } from "react";
import { Application, Assets, Container, Graphics, Sprite, type Texture } from "pixi.js";
import { request } from "../api/client";
import type { Mire } from "../mire063/api";
import "./world078.css";

const W=756,H=1344;
const points=[
 {title:"Изба",x:.50,y:.522,anchor:.85,w:205,art:"shelter"},
 {title:"Болотные земли",x:.405,y:.733,anchor:.903,w:126,art:"swamp_gate"},
 {title:"Сухой Кряж",x:.63,y:.182,anchor:.938,w:171,art:"belltower"}
] as const;
const privateAssets=import.meta.env.VITE_WORLD078_PRIVATE_ART==="1";
const textureCache=new Map<string,Promise<Texture|undefined>>();
function texture(id:string){
 const key="/world078-private/world_map_"+id+".webp";
 if(!textureCache.has(key))textureCache.set(key,Assets.load<Texture>(key).catch(()=>undefined));
 return textureCache.get(key)!;
}
type Entry={open:boolean; reopen?:boolean; action:()=>void};
type Props={token:string;home:()=>void; mire:Entry; ridge:Entry; busy:boolean};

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

export default function LivingWorldMap({token,home,mire,ridge,busy}:Props){
 const mount=useRef<HTMLDivElement>(null),picked=useRef(0),admission=useRef({mire:false,ridge:false});
 const [active,setActive]=useState(0),[render,setRender]=useState("static");
 const [status,setStatus]=useState<Record<number,{label:string;goal?:string}>>({});
 useEffect(()=>{
  if(!active||!(active===1?mire.open:ridge.open))return;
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
 picked.current=active;
 admission.current={mire:mire.open,ridge:ridge.open};
 useEffect(()=>{
  const host=mount.current;if(!host)return;
  const motion=window.matchMedia("(prefers-reduced-motion: reduce)");
  const limited=motion.matches||(navigator.hardwareConcurrency||4)<4;
  const app=new Application();
  let dead=false, ready=false,disposed=false,resize:ResizeObserver|undefined;
  let changed=()=>{};
  const destroy=()=>{if(disposed||!ready)return;disposed=true;resize?.disconnect();document.removeEventListener("visibilitychange",changed);motion.removeEventListener("change",changed);app.destroy(true,{children:true});};
  async function begin(){
   await app.init({backgroundAlpha:0,antialias:!limited,autoStart:false,resolution:Math.min(devicePixelRatio,limited?1:1.5),autoDensity:true,preference:"webgl"});
   ready=true;
   if(dead){destroy();return;}
   app.canvas.setAttribute("aria-hidden","true");host!.appendChild(app.canvas);
   const world=new Container(),camera=new Container(), backdrop=new Container(), landmarks=new Container(), atmosphere=new Container();
   app.stage.addChild(world);world.addChild(camera);camera.addChild(backdrop,landmarks,atmosphere);
   backdrop.addChild(terrain());
   const shadow=new Graphics();landmarks.addChild(shadow);
   const fog:[Container,Container,Container]=[new Container(),new Container(),new Container()];
   const smoke=new Container(), particles=new Graphics(), lockedMist=new Graphics();
   atmosphere.addChild(...fog,lockedMist,smoke,particles);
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
    const files=["base",...points.map(p=>p.art),"fog_low","fog_dense","smoke"];
    void Promise.all(files.map(texture)).then(([base,...rest])=>{
     if(dead)return;
     if(base)place(backdrop,base,W/2,H/2,W);
     for(const [i,p] of points.entries())place(landmarks,rest[i],p.x*W,p.y*H,p.w,p.anchor);
     if(rest.slice(0,3).every(Boolean))fallbackStructures.visible=false;
     for(let i=0;i<3;i++){
      const veil=place(fog[i],rest[3+i%2],W/2,330+i*365,W*1.30);
      if(veil)veil.alpha=[.21,.17,.27][i];
     }
     place(smoke,rest[5],0,0,124,.86);
     setRender(base?"private-art":"pixi");
     if(!app.ticker.started)app.render();
    });
   }
   let scale=.5,time=0;
   const fit=()=>{const {width,height}=host!.getBoundingClientRect();app.renderer.resize(Math.max(1,width),Math.max(1,height));scale=Math.min(width/W,height/H);world.scale.set(scale);world.position.set((width-W*scale)/2,(height-H*scale)/2);app.render();};
   resize=new ResizeObserver(fit);resize.observe(host!);fit();
   let aimX=0,aimY=0,mireMist=1,ridgeMist=1;
   const draw=(dt:number)=>{
    time+=dt;
    const k=motion.matches?0:time;
    const p=points[picked.current];
    aimX+=(Math.max(-20,Math.min(20,(.5-p.x)*95))-aimX)*.045;
    aimY+=(Math.max(-23,Math.min(23,(.5-p.y)*100))-aimY)*.045;
    camera.position.set(motion.matches?0:aimX,motion.matches?0:aimY);
    fog.forEach((f,i)=>{f.x=Math.sin(k/(6+i)+i)*(32+i*15);f.y=Math.cos(k/(10+i)+i)*13;});
    mireMist+=((admission.current.mire?0:1)-mireMist)*.055;
    ridgeMist+=((admission.current.ridge?0:1)-ridgeMist)*.055;
    lockedMist.clear();
    for(const [index,strength] of [[1,mireMist],[2,ridgeMist]] as const){
     const q=points[index]; if(strength>.01) for(let j=0;j<5;j++)
      lockedMist.ellipse(W*q.x+Math.sin(k/8+j)*33,H*q.y-35+j*9,99+j*15,56).fill({color:0x8cafa6,alpha:strength*.11});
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
   document.addEventListener("visibilitychange",changed);motion.addEventListener("change",changed);
  }
  void begin().catch(()=>{destroy();if(!dead)setRender("static");});
  return()=>{dead=true;destroy();};
 },[]);
 const entry=active===1?mire:ridge;
 const select=(index:number)=>{setActive(index);};
 return <section className="world078" aria-label="Живая карта долины">
  <h2>Карта долины</h2>
  <div className="world078__map" data-render={render}>
   <div ref={mount} className="world078__canvas" aria-hidden="true"/>
   {points.map((p,i)=>{
    const state=i===0?"Здесь":(i===1?mire:ridge).reopen?"Продолжить":(i===1?mire:ridge).open?"Доступно":"Закрыто";
    return <button key={p.art} type="button" className="world078__point" style={{"--x":p.x*100+"%","--y":p.y*100+"%"} as CSSProperties}
     aria-pressed={i===active} onClick={()=>select(i)}>{privateAssets&&<img aria-hidden="true" alt="" width="15" height="15" src={"/world078-private/world_map_marker_"+(status[i]?.label==="Босс обнаружен"?"danger":state==="Продолжить"?"quest":"available")+".webp"}/>}<b>{p.title}</b><span>{(i===1?mire.open:i===2?ridge.open:false)?status[i]?.label??state:state}</span></button>;
   })}
  </div>
  <div className="world078__detail" aria-live="polite">
   <h3>{points[active].title}</h3>
   {active===0?<><p>Ты в избе. Здесь можно отдохнуть и подготовиться к походу.</p><button type="button" onClick={home}>К очагу</button></>:
    entry.open?<><p>{status[active]?.goal??(entry.reopen?"Продолжи начатый путь.":"Открой поход, чтобы сверить цель и припасы.")}</p>
     <button type="button" onClick={entry.action} disabled={busy}>{entry.reopen?"Продолжить поход":"Открыть поход"}</button></>:
    <p>{active===2?"Путь пока закрыт. Заверши расследование в Болотных землях и сдай отчёт.":"Путь пока закрыт. Поговори с Бориславом и продолжи расследование."}</p>}
  </div>
 </section>;
}
