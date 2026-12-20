/* SHR-DEV-116 — isolated client-only visual prototype; no networking for combat. */
(async()=>{
'use strict';
const $=id=>document.getElementById(id);
const started=performance.now();
const glyphs={attack:"M6 17 20 3l1 4L9 19M5 15l6 6M3 21l4-4",heavy:"M5 20 17 8M12 5l4-3 6 6-3 4zM3 22l3-3",guard:"M12 3 21 7v5c0 4-4 7-9 9-5-2-9-5-9-9V7zM8 12l3 3 5-6",dodge:"M2 14h12M9 8l6 6-6 6M15 5h5m-2 0 2 2-2 2"};
const glyph=k=>'<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round"><path d="'+glyphs[k]+'"/></svg>';
const acts={attack:{name:"Удар",cost:8,key:"1"},heavy:{name:"Тяжёлый",cost:18,key:"2"},guard:{name:"Блок",cost:5,key:"3"},dodge:{name:"Уклон",cost:12,key:"4"}};
const MAX={hp:100,foe:102,sp:60};
const reduced=matchMedia("(prefers-reduced-motion: reduce)").matches;
const clamp=(x,a,b)=>Math.max(a,Math.min(x,b));
let app;
try{
 if(!globalThis.PIXI)throw Error("PixiJS не загрузился");
 const manifest=globalThis.SH116_ATLAS??await fetch("actors.json").then(r=>{if(!r.ok)throw Error("Не найден атлас");return r.json()});
 let decoded=0;
 async function bitmap(path){
  const img=new Image();
  img.src=globalThis.SH116_IMAGES?.[path]??path;
  await img.decode();decoded+=img.width*img.height*4;
  return PIXI.Texture.from(img);
 }
 app=new PIXI.Application();
 await app.init({resizeTo:$("world"),background:"#20261d",preference:"webgl",resolution:1,autoDensity:true,antialias:false,powerPreference:"low-power"});
 $("world").append(app.canvas);
 const [bg,...pages]=await Promise.all([bitmap("marsh.webp"),...manifest.pages.map(p=>bitmap(p.src))]);
 const clips=Object.fromEntries(Object.entries(manifest.clips).map(([id,c])=>[id,{...c,frames:c.frames.map(([t,page,x,y,w,h,dx,dy])=>({t,dx,dy,tex:new PIXI.Texture({source:pages[page].source,frame:new PIXI.Rectangle(x,y,w,h)})}))}]));
 const view=new PIXI.Sprite(bg),world=new PIXI.Container(),shadow=new PIXI.Graphics(),enemy=new PIXI.Sprite(),hero=new PIXI.Sprite(),fx=new PIXI.Graphics();
 app.stage.addChild(view,world);world.addChild(shadow,enemy,hero,fx);
 function layout(){
  const {width:w,height:h}=app.screen,k=Math.min(w/492,h/680);
  const a=Math.max(w/bg.width,h/bg.height);
  view.scale.set(a);view.position.set((w-bg.width*a)/2,(h-bg.height*a)/2);
  world.scale.set(k);world.position.set(w*.5-535*k,h*.754-582*k);
 }
 let time=0,s,layers,queue,particles,stun,sequence,history=[];
 const frameTimes=[];
 function reset(){
  s={hp:MAX.hp,foe:MAX.foe,sp:MAX.sp,round:1,status:"ready",intent:0};
  time=0;layers={};queue=[];particles=[];stun=0;sequence=0;history=[];
  $("finish").hidden=true; $("feedback").textContent="";
  hud();
 }
 function hud(){
  $("round").textContent="· ХОД "+s.round;
  const heavy=willHeavy();const intent=$("intent");
  intent.toggleAttribute("data-heavy",heavy);
  intent.firstElementChild.innerHTML=glyph(heavy?"heavy":"attack");
  $("plan").textContent=s.status==="won"?"Повержен":s.status==="lost"?"Тропа закрыта":heavy?"Тяжёлый взмах":"Удар когтями";
  $("evalue").textContent=s.foe+"/"+MAX.foe;
  $("hvalue").textContent="Здоровье "+s.hp+"/"+MAX.hp;
  $("svalue").textContent="Силы "+s.sp+"/"+MAX.sp;
  for(const [id,value,max] of [["ehp",s.foe,MAX.foe],["hp",s.hp,MAX.hp],["sp",s.sp,MAX.sp]]){
   const el=$(id);el.setAttribute("aria-valuemin",0);el.setAttribute("aria-valuemax",max);el.setAttribute("aria-valuenow",value);
   el.firstElementChild.style.width=(100*value/max)+"%";
  }
  $("actions").setAttribute("aria-busy",String(s.status==="busy"));
  for(const b of $("actions").children)b.disabled=s.status!=="ready"||s.sp<acts[b.dataset.action].cost;
 }
 const willHeavy=()=>s.round%3===2;
 function play(side,kind,hold=false,offset=0){
  const clip=clips[side+"-"+kind];
  layers[side]={clip,start:time-offset,hold,kind};
  return clip;
 }
 function on(sec,fn){queue.push({at:time+Math.max(0,sec),fn,n:sequence++});queue.sort((a,b)=>a.at-b.at||a.n-b.n);}
 function show(text){$("feedback").textContent=text;}
 function addFx(x,y,kind){
  const tint={hit:0xf9bd72,block:0xf2d88f,hurt:0xd68161}[kind];
  particles.push({x,y,t:performance.now(),kind,tint});
  if(!reduced)stun=kind==="hit"?.065:.036;
 }
 function end(won){
  s.status=won?"won":"lost";
  const fc=play(won?"foe":"hero","fall",true);hud();
  on(fc.duration+.24,()=>{
   $("result").textContent=won?"Победа":"Поражение";
   $("after").textContent=won?"Болотник повержен. Тропа снова тиха.":"Болотник удержал тропу.";
   $("finish").hidden=false;$("restart").focus({preventScroll:true});
  });
 }
 function response(k){
  if(s.status!=="busy")return;
  const heavy=willHeavy(),clip=play("foe",heavy?"heavy":"incoming"),contact=clip.impact;
  const guarded=k==="guard",evaded=k==="dodge";
  if(guarded||evaded){const d=guarded?.69:.56;on(Math.max(0,contact-d),()=>play("hero",k));}
  on(contact,()=>{
   if(evaded){show("Уклонение · без урона");history.push("dodge");return;}
   const wound=guarded?(heavy?8:4):(heavy?24:15);
   s.hp=Math.max(0,s.hp-wound);
   addFx(guarded?486:437,guarded?472:451,guarded?"block":"hurt");
   show(guarded?"Блок · −"+wound+" здоровья":"Когти · −"+wound+" здоровья");
   history.push(guarded?"block":"damage");
   if(s.hp===0)end(false);
   else if(!guarded)play("hero","hurt",false,.11);
   hud();
  });
  on(Math.max(clip.duration,contact+1.01)+.02,()=>{
   if(s.status!=="busy")return;
   s.round++;s.sp=Math.min(MAX.sp,s.sp+(guarded?17:10));s.status="ready";hud();
  });
 }
 function action(k){
  if(!acts[k]||s.status!=="ready"||s.sp<acts[k].cost)return false;
  s.status="busy";s.sp-=acts[k].cost;history.push(k);hud();
  if(k==="guard"||k==="dodge"){show(k==="guard"?"Герой держит блок":"Герой готовится уклониться");response(k);return true;}
  const heavy=k==="heavy",c=play("hero",k);
  // Close the distance at the pinned strike pose. No damage until the atlas contact marker.
  show(heavy?"Замах…":"Герой атакует");
  on(c.impact,()=>{
   const damage=heavy?36:20;s.foe=Math.max(0,s.foe-damage);
   const p=manifest.impact[heavy?"heavy":"quick"];
   addFx(p[0],p[1],"hit");show("Попадание · −"+damage+" Болотнику");
   if(s.foe===0)end(true);
   else play("foe","hurt");
   hud();
  });
  on(c.duration+.10,()=>response(k));
  return true;
 }
 function setFrame(sprite,side){
  let a=layers[side],elapsed=a?time-a.start:0;
  if(a&&!a.hold&&elapsed>=a.clip.duration){delete layers[side];a=null;}
  const c=a?a.clip:clips[side+"-idle"];
  const t=a?clamp(elapsed,0,c.duration):((time*(side==="hero"?.64:1))%c.duration);
  const ff=c.frames;let i=0;
  while(i+1<ff.length&&ff[i+1].t<=t+.0001)i++;
  const f=ff[i];
  sprite.texture=f.tex;sprite.position.set(f.dx,f.dy);
 }
 function effects(now){
  fx.clear();
  particles=particles.filter(p=>now-p.t<360);
  for(const b of particles){
   const d=(now-b.t)/1000,a=1-d/.36;
   if(d<.09)fx.circle(b.x,b.y,6+12*d).fill({color:b.tint,alpha:.8*(1-d/.09)});
   if(!reduced)for(let i=0;i<8;i++){
    const an=i*Math.PI/4+.37,v=20+(i%3)*16,x=b.x+Math.cos(an)*(4+v*d),y=b.y+Math.sin(an)*(4+v*d)+46*d*d;
    fx.moveTo(x,y).lineTo(x+Math.cos(an)*4*a,y+Math.sin(an)*4*a).stroke({color:b.tint,width:1.55,alpha:a*.88});
   }
  }
  return !reduced&&particles.length?Math.sin((now-particles.at(-1).t)*.075)*2.8*Math.max(0,1-(now-particles.at(-1).t)/140):0;
 }
 for(const [id,a] of Object.entries(acts)){
  const b=document.createElement("button");b.type="button";b.className="action";
  b.dataset.action=id;b.innerHTML='<span class="glyph">'+glyph(id)+'</span><b>'+a.name+'</b><small>'+a.cost+' сил</small>';
  b.setAttribute("aria-label",a.name+" · "+a.cost+" сил");b.addEventListener("click",()=>action(id));$("actions").append(b);
 }
 $("restart").addEventListener("click",reset);
 addEventListener("keydown",e=>{if(!e.repeat&&!e.altKey&&!e.ctrlKey&&!e.metaKey){const a=Object.keys(acts).find(k=>acts[k].key===e.key);if(a&&action(a))e.preventDefault();}});
 let last=0;
 function draw(ticker){
  const now=performance.now(),dt=Math.min(.125,(last?now-last:ticker.deltaMS)/1000);
  if(last&&now-last<250){frameTimes.push(now-last);if(frameTimes.length>2400)frameTimes.shift();}
  last=now;
  if(document.visibilityState==="visible"){
   if(stun>0)stun=Math.max(0,stun-dt);else time+=dt;
   while(queue.length&&queue[0].at<=time)queue.shift().fn();
  }
  layout();world.x+=effects(now);
  setFrame(enemy,"foe");setFrame(hero,"hero");
  shadow.clear();
  shadow.ellipse(452,590,s.status==="lost"?60:28,7).fill({color:0x10160c,alpha:.62})
   .ellipse(s.status==="won"?639:605,578,s.status==="won"?76:54,9).fill({color:0x10160c,alpha:.56});
 }
 reset();app.ticker.maxFPS=60;app.ticker.add(draw);
 await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
 $("loading").hidden=true;
 const ready=performance.now()-started;
 globalThis.SHR116={
  measure:()=>{
   const a=[...frameTimes].sort((a,b)=>a-b);
   return {pixi:PIXI.VERSION,viewport:[innerWidth,innerHeight],canvas:[app.screen.width,app.screen.height],
    resolution:app.renderer.resolution,readyMs:Math.round(ready+(performance.getEntriesByType("navigation")[0]?.domInteractive??0)),sceneInitMs:Math.round(ready),
    atlasRGBABytes:decoded,medianFps:1000/(a[Math.floor(a.length*.5)]||1),p95FrameMs:a[Math.floor(a.length*.95)]??0,samples:a.length,
    jsHeapBytes:performance.memory?.usedJSHeapSize??null,state:{...s},history:[...history]};
  }
 };
}catch(e){
 $("load-text").textContent="Сцена не открылась";
 $("load-sub").textContent=e.message;
 console.error(e);if(app?.renderer)app.destroy({removeView:true});
}
})();
