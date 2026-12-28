import {Application,Ticker,ImageSource,Container,Graphics,Sprite,Texture} from "pixi.js";
import {sceneTextures136} from "../combat061/sceneTextures136";
import {destroyPixiScene139} from "../game/destroyPixiScene139";
import {acquirePixiLifecycle136} from "../combat061/pixiLifecycle136";
import {isForeground136,subscribeForeground136} from "../lifecycle/foreground136";
import {markTravel137} from "../lifecycle/departure137";
import {makeMapWeather130,type VisualWeather130} from "./weather130";
import {privateWorldArt as privateAssets,worldArtRoot as artRoot} from "./world082Ground";
import type { View } from "./world079Camera";

type Ref<T>={current:T};
type Landmark={x:number;y:number;anchor:number;w:number;art:string};
type AtmosphereRefs={
 host:HTMLDivElement;points:readonly Landmark[];W:number;H:number;
 viewRef:Ref<View>;weatherRef:Ref<VisualWeather130|undefined>;admission:Ref<{mire:boolean;ridge:boolean}>;
 basePainted:Ref<boolean>;visibleRef:Ref<boolean>;busyRef:Ref<boolean>;renderFrame:Ref<()=>void>;
 rendererState:Ref<()=>void>;setRender:(state:string)=>void;
};

/** Optional map art. This module is never imported to open or use the DOM map. */
export function mountWorldAtmosphere148({host,points,W,H,viewRef,weatherRef,admission,basePainted,visibleRef,busyRef,renderFrame,rendererState,setRender}:AtmosphereRefs){
function terrain(){
 const g=new Graphics().rect(0,0,W,H).fill(0x1d3432);
 for(let i=0;i<20;i++){
  const y=i*74,x=W*(.52+.22*Math.sin(i*.62));
  g.ellipse(x,y,390,128).fill(i%3===0?0x2d443a:0x273c36);
 }
 g.moveTo(420,215).bezierCurveTo(150,460,590,555,273,1020).bezierCurveTo(40,1170,550,1270,510,1344)
  .stroke({width:90,color:0x314e51});
 for(let i=0;i<110;i++){
  const x=(i*89)%749,y=(i*137)%1325;
  if(Math.hypot(x-points[0].x*W,y-points[0].y*H)<80)continue;
  const h=12+i%14;
  g.poly([x-9,y,x+8,y,x+1,y-h]).fill(i%2?0x172b2a:0x304b42);
 }
 return g;
}

  const motion=window.matchMedia("(prefers-reduced-motion: reduce)");
  const connection=(navigator as Navigator&{connection?:{saveData?:boolean;effectiveType?:string}}).connection;
  const lightweight=(navigator.hardwareConcurrency||4)<4||!!connection?.saveData||/2g/.test(connection?.effectiveType??"");
  const limited=motion.matches||lightweight;
  const mark=(name:string)=>{performance.clearMarks(name);performance.mark(name);};
  const app=new Application();
  let owned=sceneTextures136({ImageSource,Texture});
  let effectsTimer:number|undefined;
  let dead=false, ready=false,disposed=false,resize:ResizeObserver|undefined;
  let unsubscribe=()=>{};
  let changed=()=>{};
  let detachContext=()=>{};
  let starting=false;
  let lost=false;
  let releaseClocks=()=>{};
  const destroy=()=>{
   if(disposed)return;
   disposed=true;
   window.clearTimeout(effectsTimer);resize?.disconnect();unsubscribe();detachContext();
   motion.removeEventListener("change",changed);rendererState.current=()=>{};renderFrame.current=()=>{};
   if(ready)app.stop();
   owned.stopLoading();releaseClocks();
   // Detach input/rendering immediately. Context release can synchronize with
   // the GPU; keep it out of the map-to-road React commit. Timer is bounded
   // even when a backgrounded WebView suspends animation frames.
   const release=()=>{
    markTravel137("map-release-begin");
    try{if(ready)destroyPixiScene139(app);}
    finally{owned.close();markTravel137("map-release-end");}
   };
   if(ready)window.setTimeout(release,160);else owned.close();
  };
  async function begin(){
   releaseClocks=acquirePixiLifecycle136(Ticker);
   // This map only uses 2D sprites and paths. Keep Pixi animation, but do
   // not synchronously probe/create a WebGL context on the navigation path.
   // Torches, fog and the painted ground do not need a shader.
   mark("shron-map:pixi-start");
   await app.init({backgroundAlpha:0,antialias:!limited,autoStart:false,resolution:Math.min(devicePixelRatio||1,limited?1:1.25),
    autoDensity:true,preference:["canvas"]});
   ready=true;
   if(dead){destroyPixiScene139(app);return;}
   mark("shron-map:renderer");
   // Pixi is decorative here; HTML overlays own every gesture. Do not keep
   // Pixi's global pointer listeners/ticker alive behind a hidden map.
   const events=app.renderer.events;
   (events.setTargetElement as (target:HTMLElement|null)=>void).call(events,null);
   app.canvas.setAttribute("aria-hidden","true");host!.appendChild(app.canvas);
   const canvas=app.canvas;
   const lose=()=>{lost=true;app.stop();setRender("static");};
   const restore=()=>{if(dead||disposed)return;lost=false;setRender("pixi");changed();};
   canvas.addEventListener("webglcontextlost",lose);canvas.addEventListener("webglcontextrestored",restore);
   detachContext=()=>{canvas.removeEventListener("webglcontextlost",lose);canvas.removeEventListener("webglcontextrestored",restore);};
   const world=new Container(),camera=new Container(), backdrop=new Container(), landmarks=new Container(), atmosphere=new Container();
   app.stage.addChild(world);world.addChild(camera);camera.addChild(backdrop,landmarks,atmosphere);
   const placeholder=terrain();backdrop.addChild(placeholder);

   const shadowLayer=new Container();landmarks.addChild(shadowLayer);
   const shadows:Graphics[]=[],fallbackStructures:Graphics[]=[];
   const weatherLayer=makeMapWeather130(W,H);camera.addChild(weatherLayer.layer);
   const fog:[Container,Container,Container]=[new Container(),new Container(),new Container()];
   const smoke=new Container(), particles=new Graphics();
   atmosphere.addChild(...fog,smoke,particles);
   const allowed=(i:number)=>i===0||(i===1?admission.current.mire:admission.current.ridge);
   for(const [i,p] of points.entries()){
    const x=p.x*W,y=p.y*H;
    const shadow=new Graphics().ellipse(x,y+5,p.w*.35,14).fill({color:0x081517,alpha:.58});
    const fallback=new Graphics().rect(x-p.w*.26,y-p.w*.31,p.w*.52,p.w*.31).fill(0x524a39);
    if(i===2) fallback.rect(x-23,y-140,46,130).fill(0x43433b);
    fallback.poly([x-p.w*.32,y-p.w*.31,x,y-p.w*.59,x+p.w*.32,y-p.w*.31]).fill(0x342f2b);
    shadow.visible=fallback.visible=allowed(i);
    shadows[i]=shadow;fallbackStructures[i]=fallback;
    shadowLayer.addChild(shadow);landmarks.addChild(fallback);
   }
   for(let i=0;i<fog.length;i++){
    const layer=new Graphics();fog[i].addChild(layer);
    for(let n=0;n<7;n++)layer.ellipse(((n*173+i*117)%1120)-210,340+n*128+i*64,170+i*55,28+i*23).fill({color:0xa4c1b6,alpha:.08});
   }
   function place(layer:Container,t:Texture|undefined,x:number,y:number,width:number,ay=.5){
    if(!t)return;const s=new Sprite(t);s.anchor.set(.5,ay);s.position.set(x,y);s.width=width;s.height=width*t.height/t.width;layer.addChild(s);return s;
   }
   let effectsStarted=false,shelved=false;
   const artSprites:Sprite[]=[];
   const prepareArt=()=>{
    if(!privateAssets||!isForeground136()||lost||busyRef.current||!visibleRef.current)return;
    const refresh=()=>{if(!dead&&!disposed&&isForeground136()&&!lost&&!busyRef.current&&visibleRef.current){draw(0);app.render();}};
    // Approved fixed landmarks are mounted as DOM images by the map.
    // Atmosphere never owns a second decoded copy of those images.
    // The map stays interactive while decorative assets upload.
    if(effectsStarted||effectsTimer!==undefined)return;
    effectsTimer=window.setTimeout(()=>{
     effectsTimer=undefined;
     if(dead||!isForeground136()||lost||busyRef.current||!visibleRef.current)return;
     effectsStarted=true;
     const lease=owned;
     const texture=(id:string)=>lease.load(artRoot+id+".webp").then(t=>t??undefined);
     void Promise.all(["fog_low","fog_dense","smoke"].map(texture)).then(([low,dense,wisp])=>{
     if(dead||disposed||shelved||lease!==owned)return;
     for(let i=0;i<3;i++){const veil=place(fog[i],i%2?dense:low,W/2,330+i*365,W*1.30);if(veil){veil.alpha=[.21,.17,.27][i];artSprites.push(veil);}}
     const wisps=place(smoke,wisp,0,0,124,.86);if(wisps)artSprites.push(wisps);
     refresh();
     mark("shron-map:effects");
    });},170);
   }
   let time=0;
   const syncView=()=>{const v=viewRef.current;world.scale.set(v.scale);world.position.set(v.x,v.y);placeholder.visible=!basePainted.current;};
   renderFrame.current=()=>{if(!dead&&!disposed&&isForeground136()&&!lost&&!busyRef.current&&visibleRef.current&&!app.ticker.started){draw(0);app.render();}};
   const fit=()=>{if(dead||disposed||shelved||!isForeground136())return;const {width,height}=host!.getBoundingClientRect();if(!visibleRef.current||!width||!height)return;app.renderer.resize(Math.max(1,width),Math.max(1,height));syncView();if(isForeground136()&&!lost&&!busyRef.current&&visibleRef.current)app.render();};
   resize=new ResizeObserver(fit);resize.observe(host!);fit();
   const draw=(dt:number)=>{
    if(dead||disposed||!isForeground136()||lost||busyRef.current||!visibleRef.current)return;
    const still=motion.matches;
    time+=still?0:Math.min(dt,.1);
    const k=still?0:time;
    const weather=weatherRef.current?.weather;
    shadowLayer.alpha=Math.min(1,weatherLayer.draw(weatherRef.current,k,still,lightweight));
    const drift=weather==="wind"?1.8:weather==="storm"?1.45:1;
    const fogStrength=weather==="fog"?1.58:weather==="rain"||weather==="storm"?1.17:weather==="clear"?.85:1;
    syncView();
    fog.forEach((f,i)=>{f.alpha=fogStrength>1?1:Math.min(fogStrength,1);f.scale.y=fogStrength;f.x=Math.sin(k*drift/(6+i)+i)*(32+i*15);f.y=Math.cos(k/(10+i)+i)*13;});
    for(const i of points.keys()){
     const shown=allowed(i);
     shadows[i].visible=shown&&!privateAssets;
     fallbackStructures[i].visible=shown&&!privateAssets;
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
   app.ticker.maxFPS=limited?16:24;app.ticker.add(tick=>draw(tick.deltaMS/1000));
   function shelve(){
    if(shelved)return;
    shelved=true;app.stop();
    window.clearTimeout(effectsTimer);effectsTimer=undefined;
    // A real minimize is stronger than warm foreground parking. Dispose
    // owned image sources/sprites and free the large backing surface, while
    // retaining ONE renderer shell and its scene graph. Avoid rebuilding
    // the application and its lifecycle listeners at every hide.
    for(const sprite of artSprites.splice(0)){sprite.removeFromParent();sprite.destroy();}
    owned.close();owned=sceneTextures136({ImageSource,Texture});
    effectsStarted=false;
    app.renderer.resize(1,1);canvas.remove();setRender("static");
   }
   changed=()=>{
    if(dead||disposed)return;
    if(!isForeground136()){shelve();return;}
    if(lost||busyRef.current||!visibleRef.current){app.stop();return;}
    if(shelved){shelved=false;host.appendChild(canvas);fit();setRender("pixi");}
    prepareArt();
    if(motion.matches){app.stop();draw(0);app.render();}
    else app.start();
   };
   rendererState.current=changed;setRender("pixi");draw(0);changed();
   mark("shron-map:first-canvas");
   unsubscribe=subscribeForeground136(changed);motion.addEventListener("change",changed);
  }
  const start=()=>{
   if(!isForeground136()||!visibleRef.current||busyRef.current||dead||starting)return;
   starting=true;
   unsubscribe();
   void begin().catch(()=>{if(!dead){destroy();setRender("static");}});
  };
  rendererState.current=start;
  unsubscribe=subscribeForeground136(start);
  start();
  return()=>{dead=true;renderFrame.current=()=>{};destroy();};
}
