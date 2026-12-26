import {useEffect,useRef,useState} from "react";
import {Application, Container, Graphics, ImageSource, Rectangle, Sprite, Texture} from "pixi.js";
import {isForeground136,subscribeForeground136} from "../lifecycle/foreground136";
import {awaitCombatForeground138} from "../combat061/combatBudget138";
import {clips,names,pose,type Clip,type KeeperRig} from "./motion";

const dir="/assets/pilot208/";
export default function Keeper209Stage({clip,revision,victory,light,onReady}:{clip:Clip;revision:number;victory:boolean;light:boolean;onReady:(ready:boolean)=>void}){
 const refresh=useRef(()=>{}),host=useRef<HTMLDivElement>(null),latest=useRef({clip,revision,victory,light}),[failed,setFailed]=useState(false);
 latest.current={clip,revision,victory,light};
 useEffect(()=>{
  const node=host.current;if(!node)return;
  const controller=new AbortController(),signal=controller.signal;
  let closed=false,app:Application|undefined,bitmap:ImageBitmap|undefined,source:ImageSource|undefined;
  let raf=0,resize:ResizeObserver|undefined,unsubscribe=()=>{},frames=0;
  let textures:Texture[]=[],sprites=new Map<string,Sprite>();
  let rig:KeeperRig|undefined,actor:Container|undefined,shadow:Graphics|undefined,ember:Graphics|undefined;
  let last=0,elapsed=0,selected:Clip="idle",seen=-1;
  let extent={minX:10000,maxX:-10000,minY:10000,maxY:-10000};
  const paint=()=>{if(!rig||!app||!actor||!ember||!isForeground136()||closed)return;
   const p=pose(rig,selected,elapsed);for(const r of rig.parts){const b=p.bones.get(r.id)!,s=sprites.get(r.id)!;s.position.set(b.x,b.y+p.dy);s.rotation=b.a;}
   const b=p.bones.get("head")!,part=rig.parts.find(p=>p.id==="head")!,dx=281-part.pivot[0],dy=116-part.pivot[1];
   const x=b.x+dx*Math.cos(b.a)-dy*Math.sin(b.a),y=b.y+p.dy+dx*Math.sin(b.a)+dy*Math.cos(b.a);
   ember.clear();if(selected!=="defeat"||p.t<.65){const opacity=.11+Math.sin(elapsed*.004)*.04;ember.circle(x,y,10).fill({color:0xd6741d,alpha:opacity});ember.circle(x,y,3.8).fill({color:0xfab946,alpha:.26+opacity});}app.render();
   node.dataset.keeperFrames=String(++frames);
  };
  const frame=(now:number)=>{raf=0;if(closed||!isForeground136()||!app)return;
   const p=latest.current;if(seen!==p.revision){seen=p.revision;selected=p.light&&p.victory?"defeat":p.clip;elapsed=p.light?clips[selected].ms:0;last=0;}
   if(last&&now-last<33){wake();return}
   if(last&&!p.light)elapsed+=Math.min(70,now-last);last=now;
   if(!p.light&&selected!=="idle"&&selected!=="defeat"&&elapsed>clips[selected].ms){selected=p.victory?"defeat":"idle";elapsed=0;}
   paint();if(!p.light&&(selected!=="defeat"||elapsed<clips.defeat.ms))wake();
  };
  const wake=()=>{if(!raf&&!closed&&isForeground136()&&app)raf=requestAnimationFrame(frame)};
  refresh.current=wake;
  const stop=()=>{if(raf)cancelAnimationFrame(raf);raf=0;last=0;};
  const layout=()=>{if(!rig||!app||!actor||!shadow)return;const w=node.clientWidth,h=node.clientHeight;if(!w||!h)return;
   app.renderer.resize(w,h);const k=Math.min((w-2)/(extent.maxX-extent.minX),(h-8)/(extent.maxY-extent.minY));
   actor.scale.set(-k,k);actor.position.set((w+k*(extent.minX+extent.maxX))/2,(h-k*extent.maxY));shadow.clear();
   const x=actor.x-rig.ground[0]*k,y=actor.y+rig.ground[1]*k;
   for(let i=8;i>0;i--)shadow.ellipse(x,y,82*k*i/8,12*k*i/8).fill({color:0x060907,alpha:.034});paint();
  };
  const close=()=>{if(closed)return;closed=true;controller.abort();stop();resize?.disconnect();unsubscribe();
   for(const t of textures)t.destroy(false);textures=[];app?.destroy({removeView:true},{children:true,texture:false,textureSource:false});app=undefined;
   source?.destroy();source=undefined;bitmap?.close();bitmap=undefined;sprites.clear();node.dataset.keeperTextureBytes="0";node.dataset.keeperTextures="0";
  };
  const open=async()=>{if(!await awaitCombatForeground138(signal))throw Error("hidden");const mr=await fetch(dir+"manifest.json",{signal});if(!mr.ok)throw Error("manifest");
   const r:KeeperRig=await mr.json();if(r.parts.length!==30||r.atlas.src!=="keeper.webp"||r.atlas.width*r.atlas.height*4>12*1024*1024)throw Error("atlas budget");
   const res=await fetch(dir+r.atlas.src,{signal});if(!res.ok)throw Error("atlas");const buf=await res.arrayBuffer();const hash=[...new Uint8Array(await crypto.subtle.digest("SHA-256",buf))].map(x=>x.toString(16).padStart(2,"0")).join("");if(hash!==r.atlas.sha256)throw Error("atlas integrity");
   const b=await createImageBitmap(new Blob([buf],{type:"image/webp"}));if(closed||signal.aborted){b.close();return;}bitmap=b;
   const a=new Application();await a.init({width:node.clientWidth,height:node.clientHeight,backgroundAlpha:0,resolution:Math.min(devicePixelRatio||1,light?1:1.5),autoDensity:true,autoStart:false,antialias:!light,preference:"webgl"});
   if(closed){a.destroy({removeView:true},{children:true});return;}app=a;rig=r;app.stop();node.prepend(app.canvas);
   source=new ImageSource({resource:bitmap});actor=new Container();shadow=new Graphics();ember=new Graphics();app.stage.addChild(shadow,actor);
   for(const p of rig.parts){const [x,y,w,h]=p.rect,t=new Texture({source,frame:new Rectangle(x,y,w,h)});textures.push(t);const s=new Sprite(t);s.scale.set(1/p.scale);s.pivot.set((p.pivot[0]-p.origin[0])*p.scale,(p.pivot[1]-p.origin[1])*p.scale);sprites.set(p.id,s);actor.addChild(s);}actor.addChild(ember);
   for(const c of names)for(let f=0;f<=24;f++){const p=pose(rig,c,clips[c].ms*f/24);for(const s of rig.parts){const b=p.bones.get(s.id)!;for(const x of [s.origin[0],s.origin[0]+s.rect[2]/s.scale])for(const y of [s.origin[1],s.origin[1]+s.rect[3]/s.scale]){const xx=x-s.pivot[0],yy=y-s.pivot[1],wx=b.x+xx*Math.cos(b.a)-yy*Math.sin(b.a),wy=b.y+p.dy+xx*Math.sin(b.a)+yy*Math.cos(b.a);extent.minX=Math.min(extent.minX,wx);extent.maxX=Math.max(extent.maxX,wx);extent.minY=Math.min(extent.minY,wy);extent.maxY=Math.max(extent.maxY,wy)}}}
   node.dataset.keeperTextureBytes=String(r.atlas.width*r.atlas.height*4);node.dataset.keeperTextures=String(textures.length);
   unsubscribe=subscribeForeground136(()=>{if(!isForeground136())stop();else wake()});resize=new ResizeObserver(layout);resize.observe(node);layout();wake();onReady(true);
  };
  void open().catch(()=>{if(!closed){close();setFailed(true);onReady(true);}});return close;
 },[light,onReady]);
 useEffect(()=>refresh.current(),[clip,revision]);
 return <div ref={host} className="keeper209-rig" aria-label="Держатель Весла">{failed&&<img src={dir+"portrait.webp"} alt="Держатель Весла"/>}</div>;
}
