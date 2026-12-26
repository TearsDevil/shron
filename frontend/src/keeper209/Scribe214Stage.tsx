import {useEffect,useRef,useState} from 'react';
import {Application,Container,Graphics,ImageSource,Rectangle,Sprite,Texture} from 'pixi.js';
import {isForeground136,subscribeForeground136} from '../lifecycle/foreground136';
import {awaitCombatForeground138} from '../combat061/combatBudget138';
import {type KeeperRig} from './motion';
import {scribeClips,scribePose,scribePoint,type ScribeClip} from './scribe214Motion';
const dir='/assets/fate201-private/scribe214/';
const tip:[number,number]=[327,822];
const book218={url:'/assets/shron218-private/scribe/write_atlas.webp',sha256:'fb45f3397dcbf1f0f353883db5caf1116da01b4c9d415945af437acb889f8985',width:768,height:512,origin:[425,385],pivot:[674,577],cells:{"ledger_open":[2,2,320,232],"pelvis":[326,2,333,254],"pouch_R":[104,260,98,132],"sleeve_R":[665,2,100,318],"sleeve_L":[2,234,96,278]}} as const;
const enableBook218=import.meta.env.VITE_SHRON218_PRIVATE_ART==='1';
export default function Scribe214Stage({clip,revision,victory,light,onReady,phase=1}:{clip:ScribeClip;revision:number;victory:boolean;light:boolean;onReady:(ready:boolean)=>void;phase?:number}){
 const host=useRef<HTMLDivElement>(null),refresh=useRef(()=>{}),latest=useRef({clip,revision,victory,light,phase}),[failed,setFailed]=useState(false);
 latest.current={clip,revision,victory,light,phase};
 useEffect(()=>{
  const node=host.current;if(!node)return;let closed=false;setFailed(false);onReady(false);
  const controller=new AbortController(),signal=controller.signal;
  let raf=0,ro:ResizeObserver|undefined,unsubscribe=()=>{},frames=0;
  let app:Application|undefined,source:ImageSource|undefined,bitmap:ImageBitmap|undefined,bookSource:ImageSource|undefined,bookBitmap:ImageBitmap|undefined,bookSprite:Sprite|undefined;
  let rig:KeeperRig|undefined,actor:Container|undefined,shadow:Graphics|undefined;
  const textures:Texture[]=[];const sprites=new Map<string,Sprite>();
  let seen=-1,seenPhase=phase,selected:ScribeClip='idle',pendingPhase=false,last=0,elapsed=0,k=1,advance=0;
  const publish=()=>{node.dataset.scribeFrames=String(frames);};node.dataset.scribeTextureBytes='0';node.dataset.scribeTextures='0';publish();
  // Light: independent full-body static pose, no WebGL/atlas, no RAF. CSS scales uniformly.
  if(light){onReady(true);return()=>{closed=true;controller.abort();node.dataset.scribeTextureBytes='0';node.dataset.scribeTextures='0';};}
  const stop=()=>{if(raf)cancelAnimationFrame(raf);raf=0;last=0;};
  const paint=()=>{
   if(closed||!rig||!app||!actor||!shadow||!isForeground136())return;
   const p=scribePose(rig,selected,elapsed,latest.current.phase,!!bookSprite);const dx=advance*p.approach;
   const open=!!bookSprite&&selected==='write'&&p.t>=.14&&p.t<=.88;
   if(bookSprite){
    const b=p.bones.get('ledger')!;bookSprite.position.set(b.x,b.y+p.dy);bookSprite.rotation=b.a;
    bookSprite.visible=open;sprites.get('ledger')!.visible=!open;
    node.dataset.scribeLedger=open?'open':'closed';
    if(open){const pen=scribePoint(rig,p,'feather',tip);node.dataset.scribePen=pen.map(n=>n.toFixed(2)).join(',');}
   }
   for(const r of rig.parts){const b=p.bones.get(r.id)!,s=sprites.get(r.id)!;s.position.set(b.x,b.y+p.dy);s.rotation=b.a;}
   actor.x=node.clientWidth*.68+rig.ground[0]*k-dx;
   const ground=node.clientHeight*.89;shadow.clear();for(let i=8;i>0;i--)shadow.ellipse(node.clientWidth*.68-dx,ground,94*k*i/8,12*k*i/8).fill({color:0x080a07,alpha:.045});
   app.render();frames++;publish();
   if(selected==='strike'&&Math.abs(p.t-.55)<.05){const point=scribePoint(rig,p,'feather',tip);node.dataset.scribeTipX=(actor.x-k*point[0]).toFixed(1);node.dataset.scribeTipY=(actor.y+k*point[1]).toFixed(1);}
  };
  const frame=(now:number)=>{
   raf=0;if(closed||!app||!isForeground136())return;const p=latest.current;
   if(seen!==p.revision){seen=p.revision;const phaseChanged=seenPhase!==p.phase;seenPhase=p.phase;pendingPhase=phaseChanged&&!p.victory&&p.clip!=='idle'&&p.clip!=='phase';selected=p.victory&&p.clip==='idle'?'defeat':(phaseChanged&&p.clip==='idle'?'phase':p.clip);elapsed=0;last=0;}
   if(last&&now-last<33){wake();return;}if(last)elapsed+=Math.min(70,now-last);last=now;
   const c=scribeClips[selected];if(!c.loop&&selected!=='defeat'&&elapsed>c.ms){selected=p.victory?'defeat':pendingPhase?'phase':'idle';pendingPhase=false;elapsed=0;}paint();
   if(selected!=='defeat'||elapsed<scribeClips.defeat.ms)wake();
  };
  const wake=()=>{if(!raf&&!closed&&app&&isForeground136())raf=requestAnimationFrame(frame)};refresh.current=wake;
  const layout=()=>{
   if(!rig||!app||!actor)return;const w=node.clientWidth,h=node.clientHeight;if(!w||!h)return;
   app.renderer.resize(w,h);k=Math.min(h*.78/1176,w*.53/760);actor.scale.set(-k,k);actor.y=h*.89-rig.ground[1]*k;
   const hit=scribePose(rig,'strike',scribeClips.strike.ms*.55,latest.current.phase),q=scribePoint(rig,hit,'feather',tip);
   // Attack uses server receipt timing, not visual logic; align tip X to player torso with a short advancing step.
   const hip=w*.68,actual=hip+k*(rig.ground[0]-q[0]);advance=Math.max(0,Math.min(w*.34,actual-w*.25));
   node.dataset.scribeMaxAdvance=advance.toFixed(1);paint();
  };
  const close=()=>{if(closed)return;closed=true;controller.abort();stop();ro?.disconnect();unsubscribe();for(const t of textures)t.destroy(false);textures.length=0;app?.destroy({removeView:true},{children:true,texture:false,textureSource:false});app=undefined;source?.destroy();source=undefined;bitmap?.close();bitmap=undefined;bookSource?.destroy();bookSource=undefined;bookBitmap?.close();bookBitmap=undefined;bookSprite=undefined;sprites.clear();node.dataset.scribeLedger='closed';node.dataset.scribeTextureBytes='0';node.dataset.scribeTextures='0';};
  void (async()=>{
   if(!await awaitCombatForeground138(signal))return;const r0=await fetch(dir+'manifest.json',{signal});if(!r0.ok)throw Error('scribe manifest');const r:KeeperRig=await r0.json();if(r.parts.length!==33||r.atlas.src!=='scribe.webp'||r.atlas.width*r.atlas.height*4>12*1024*1024)throw Error('scribe atlas budget');
   const response=await fetch(dir+r.atlas.src,{signal});if(!response.ok)throw Error('scribe atlas');const buf=await response.arrayBuffer();const checksum=[...new Uint8Array(await crypto.subtle.digest('SHA-256',buf))].map(x=>x.toString(16).padStart(2,'0')).join('');if(checksum!==r.atlas.sha256)throw Error('scribe atlas integrity');
   if(!await awaitCombatForeground138(signal))return;const b=await createImageBitmap(new Blob([buf],{type:'image/webp'}));if(closed){b.close();return;}bitmap=b;
   const a=new Application();await a.init({width:node.clientWidth,height:node.clientHeight,backgroundAlpha:0,resolution:Math.min(devicePixelRatio||1,1.5),autoDensity:true,autoStart:false,antialias:true,preference:'webgl'});if(closed){a.destroy({removeView:true},{children:true});return;}
   app=a;rig=r;app.stop();node.prepend(app.canvas);source=new ImageSource({resource:bitmap});actor=new Container();shadow=new Graphics();app.stage.addChild(shadow,actor);
   for(const p of rig.parts){const [x,y,w,h]=p.rect,t=new Texture({source,frame:new Rectangle(x,y,w,h)});textures.push(t);const s=new Sprite(t);s.scale.set(1/p.scale);s.pivot.set((p.pivot[0]-p.origin[0])*p.scale,(p.pivot[1]-p.origin[1])*p.scale);sprites.set(p.id,s);actor.addChild(s);}
   node.dataset.scribeTextureBytes=String(r.atlas.width*r.atlas.height*4);node.dataset.scribeTextures=String(textures.length);
   // Load the small alternate prop only in this battle, not on the home screen
   // or in light mode. Invalid/missing new art preserves the accepted closed rig.
   if(enableBook218)void (async()=>{
    const response=await fetch(book218.url,{signal});if(!response.ok)return;
    const data=await response.arrayBuffer();
    const hash=[...new Uint8Array(await crypto.subtle.digest('SHA-256',data))].map(n=>n.toString(16).padStart(2,'0')).join('');
    if(hash!==book218.sha256||!await awaitCombatForeground138(signal)||closed)return;
    const image=await createImageBitmap(new Blob([data],{type:'image/webp'}));
    if(closed||image.width!==book218.width||image.height!==book218.height){image.close();return;}
    bookBitmap=image;bookSource=new ImageSource({resource:image});
    for(const [id,rect] of Object.entries(book218.cells)){
     if(id==='ledger_open')continue;
     const [x,y,w,h]=rect,tex=new Texture({source:bookSource,frame:new Rectangle(x,y,w,h)});textures.push(tex);sprites.get(id)!.texture=tex;
    }
    const [x,y,w,h]=book218.cells.ledger_open;const t=new Texture({source:bookSource,frame:new Rectangle(x,y,w,h)});textures.push(t);
    bookSprite=new Sprite(t);bookSprite.visible=false;bookSprite.pivot.set(book218.pivot[0]-book218.origin[0],book218.pivot[1]-book218.origin[1]);
    actor!.addChildAt(bookSprite,actor!.getChildIndex(sprites.get('ledger')!)+1);
    node.dataset.scribeTextureBytes=String(r.atlas.width*r.atlas.height*4+image.width*image.height*4);node.dataset.scribeTextures=String(textures.length);
   })().catch(()=>{/* Keep the closed ledger and original write clip. */});
   unsubscribe=subscribeForeground136(()=>{if(!isForeground136())stop();else wake()});ro=new ResizeObserver(layout);ro.observe(node);layout();wake();onReady(true);
  })().catch(()=>{if(!closed){close();setFailed(true);onReady(true);}});return close;
 },[light,onReady]);
 useEffect(()=>refresh.current(),[clip,revision,phase]);
 return <div ref={host} className='keeper209-rig scribe214-rig' aria-label='Старый Писарь' data-scribe-mode={light?'light':failed?'fallback':'rig'}>{(failed||light)&&<img loading='eager' decoding='async' src={dir+(victory?'defeat.webp':'standing.webp')} alt='Старый Писарь' style={{position:'absolute',height:victory?'auto':'78%',maxWidth:'none',maxHeight:'none',width:victory?'55%':'auto',bottom:'11%',left:'68%',transform:'translateX(-50%) scaleX(-1)',objectFit:'contain'}}/>}</div>;
}
