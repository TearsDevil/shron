import {chains,CLIPS,STRIDE104,inspect104,rig104} from './rig104.mjs';
/** Local paint treatment for the verified D6 prototype only. Source media is
 * never edited or exported. Smoothed margins reuse the corresponding fabric,
 * preserve the full original alpha silhouette and do not redraw a joint. */
const CLOTH_105={
 'wear-near-shoulder.png':{size:[71,131],from:[10,50,24,31],to:[47,23,24,23],alpha:.90},
 'wear-far-shoulder.png':{size:[72,124],from:[31,42,24,30],to:[19,25,20,19],alpha:.78},
 'wear-near-elbow.png':{size:[35,91],from:[9,49,15,20],to:[19,24,14,15],alpha:.75},
 'wear-far-elbow.png':{size:[41,94],from:[16,48,13,22],to:[16,23,14,15],alpha:.65},
 'wear-near-shin.png':{size:[62,157],from:[14,40,28,21],to:[34,28,26,22],alpha:.84},
 'wear-far-shin.png':{size:[65,162],from:[15,42,28,21],to:[30,29,25,22],alpha:.82},
};
function buffer105(w,h){
 const c=document.createElement('canvas');c.width=w;c.height=h;return c;
}
function cloth105(img,{from,to:[x,y,rx,ry],alpha}){
 const result=buffer105(img.naturalWidth,img.naturalHeight), ctx=result.getContext('2d');
 const patch=buffer105(result.width,result.height), p=patch.getContext('2d');
 const mask=buffer105(result.width,result.height), m=mask.getContext('2d');
 // Feather within an ellipse, then clip to the original silhouette. No growth
 // at sleeves/knees and no additional sprites or blending on each frame.
 m.translate(x,y);m.scale(rx,ry);
 const fade=m.createRadialGradient(0,0,.40,0,0,1);
 fade.addColorStop(0,'rgba(255,255,255,1)');fade.addColorStop(.68,'rgba(255,255,255,.82)');fade.addColorStop(1,'rgba(255,255,255,0)');
 m.fillStyle=fade;m.fillRect(-1,-1,2,2);
 p.drawImage(img,...from,x-rx,y-ry,rx*2,ry*2);p.globalCompositeOperation='destination-in';p.drawImage(mask,0,0);p.drawImage(img,0,0);
 ctx.drawImage(img,0,0);
 const base=ctx.getImageData(0,0,result.width,result.height);
 ctx.globalAlpha=alpha;ctx.drawImage(patch,0,0);ctx.globalAlpha=1;
 const painted=ctx.getImageData(0,0,result.width,result.height);
 for(let i=3;i<base.data.length;i+=4)painted.data[i]=base.data[i];
 ctx.putImageData(painted,0,0);
 return result;
}
function grips105(m,images){
 const hand=m.layers.find(s=>s.file==='near-hand.png'&&s.bone==='nearHand'&&!s.variant);
 const palm=hand&&images[hand.file], map={};
 if(!palm||palm.naturalWidth!==24||palm.naturalHeight!==46||hand.origin.join(',')!=='106,318'||m.joints.nearHand.join(',')!=='119,323')return map;
 for(const [name,variant,size] of [['club.png','weapon',[117,136]],['hammer.png','weaponAlt',[115,119]]]){
  const tool=m.layers.find(s=>s.file===name&&s.bone==='nearHand'&&s.variant===variant);
  const texture=tool&&images[name];
  if(!texture||texture.naturalWidth!==size[0]||texture.naturalHeight!==size[1])continue;
  const x=Math.min(hand.origin[0],tool.origin[0])-42,y=Math.min(hand.origin[1],tool.origin[1])-42;
  const w=Math.max(hand.origin[0]+24,tool.origin[0]+size[0])-x+54,h=Math.max(hand.origin[1]+46,tool.origin[1]+size[1])-y+49;
  const result=buffer105(w,h), ctx=result.getContext('2d'), grip=buffer105(w,h), g=grip.getContext('2d'), finger=buffer105(w,h), f=finger.getContext('2d');
  const hx=hand.origin[0]-x,hy=hand.origin[1]-y;
  // Palm is drawn once. The item moves slightly into the palm and its handle is
  // cut by a mask of the original near fingers. No copied/repeated fingertips.
  ctx.drawImage(palm,hx,hy);
  g.translate(121-x,339-y+7);g.rotate(.26);
  g.drawImage(texture,tool.origin[0]-121,tool.origin[1]-339);g.resetTransform();
  f.translate(hx,hy);f.beginPath();
  f.moveTo(5,19);f.lineTo(12,21);f.lineTo(14,32);f.lineTo(12,42);f.lineTo(7,40);f.lineTo(4,32);f.closePath();f.fill();
  f.beginPath();f.moveTo(11,26);f.quadraticCurveTo(13,28,16,30);f.lineTo(18,34);f.lineTo(16,37);f.lineTo(12,33);f.closePath();f.fill();
  f.globalCompositeOperation='destination-in';f.drawImage(palm,0,0);
  g.globalCompositeOperation='destination-out';g.drawImage(finger,0,0);
  ctx.drawImage(grip,0,0);
  map[variant]={image:result,origin:[x,y]};
 }
 return map;
}
function start(){
 const $=id=>document.getElementById(id);
 $('hero104').hidden=false;
 const canvas=$('d6'),ct=canvas.getContext('2d',{alpha:false}), status=$('status');
 const backdrop=new Image();backdrop.src='/assets/042/bg_rotting_marsh.webp';backdrop.onload=()=>render();
 const ru={idle:'Дыхание',walk:'Ходьба',attack:'Удар',hit:'Получение урона',guard:'Защита'};
 let mode='idle', gear={cloth:false,weapon:false,weaponAlt:false}, view='close', guides=false, time=0, automatic=true;
 let pack,images={},clothArt={},gripArt={},finish=true,urls=[],loadJob=0, latest=null, startAt=performance.now();
 function release(xs){for(const x of xs)URL.revokeObjectURL(x);}
 addEventListener('pagehide',()=>release(urls));
 async function applyFiles(input){
  const files=[...input], working=[], job=++loadJob;
  if(files.length<2||files.length>91||files.reduce((s,f)=>s+f.size,0)>40*1024*1024)throw Error('Нужны один JSON и его PNG, не более 40 МиБ');
  const manifests=files.filter(f=>f.name.endsWith('.json'));
  if(manifests.length!==1||manifests[0].size>128*1024)throw Error('Выберите один JSON, до 128 КиБ');
  const m=inspect104(JSON.parse(await manifests[0].text())), accepted={};
  try{
   for(const s of m.layers)if(!accepted[s.file]){
    const f=files.find(f=>f.name===s.file); if(!f)throw Error('Отсутствует '+s.file);
    const header=new Uint8Array(await f.slice(0,29).arrayBuffer());
    if(header.length<29||header[0]!==137||header[1]!==80||header[2]!==78||header[3]!==71||header[25]!==6)throw Error('Требуется RGBA PNG: '+s.file);
    const hdr=new DataView(header.buffer);
    if(Math.max(hdr.getUint32(16),hdr.getUint32(20))>2048)throw Error('Слишком крупный PNG: '+s.file);
    const url=URL.createObjectURL(f);working.push(url);
    const im=new Image();im.src=url;await im.decode();accepted[s.file]=im;
   }
   if(job!==loadJob){release(working);return;}
   release(urls); urls=working;images=accepted;pack=m;
   pack.layers.sort((a,b)=>a.z-b.z);
   clothArt={};
   if(m.canvas.join(',')==='384,592'&&m.joints.nearHand.join(',')==='119,323'){
    for(const s of m.layers){
     if(s.variant!=='cloth')continue;
     const spec=CLOTH_105[s.file],image=accepted[s.file];
     if(spec&&image.naturalWidth===spec.size[0]&&image.naturalHeight===spec.size[1])clothArt[s.file]=cloth105(image,spec);
    }
    gripArt=grips105(m,accepted);
   }else gripArt={};
   status.textContent='Локальный прототип · '+Object.keys(chains).length+' костей · '+pack.layers.length+' слоёв · не допущен в игру';
   render();
  }catch(e){release(working);throw e;}
 }
 $('pack').addEventListener('change',e=>{applyFiles(e.target.files).catch(err=>status.textContent=err.message);});
 function cssState(){
  for(const el of $('clips').children)el.setAttribute('aria-pressed',String(mode===el.dataset.mode));
  $('scale').textContent=view==='close'?'Игровой размер':'Крупный план';
  for(const k of ['cloth','weapon','weaponAlt'])$(k).setAttribute('aria-pressed',String(gear[k]));
  $('guides').setAttribute('aria-pressed',String(guides));
 }
 function heroX(t,k){
  // In the game-size run, travel right relative to the stationary arena.
  if(view==='game'&&mode==='walk')return 260+STRIDE104*(t%7)/CLIPS.walk*k;
  return 320;
 }
 function sceneBackground(t,k){
  const x=heroX(t,k), bottom=540;
  ct.fillStyle='#192823';ct.fillRect(0,0,640,640);
  const g=ct.createLinearGradient(0,105,0,630);g.addColorStop(0,'#1b2b24');g.addColorStop(.83,'#303a28');g.addColorStop(1,'#131d19');ct.fillStyle=g;ct.fillRect(0,0,640,640);
  if(view==='game'&&backdrop.complete&&backdrop.naturalWidth){
   const b=Math.max(640/backdrop.naturalWidth,640/backdrop.naturalHeight);
   ct.drawImage(backdrop,(640-backdrop.naturalWidth*b)/2,(640-backdrop.naturalHeight*b)/2,backdrop.naturalWidth*b,backdrop.naturalHeight*b);
   ct.fillStyle='rgba(10,18,16,.20)';ct.fillRect(0,0,640,640);
  }
  ct.fillStyle='rgba(12,15,12,.26)';ct.beginPath();ct.ellipse(x,bottom,view==='close'?88:31,view==='close'?13:5,0,0,Math.PI*2);ct.fill();
  ct.strokeStyle='rgba(200,168,112,.25)';ct.lineWidth=1;ct.beginPath();ct.moveTo(20,bottom+1);ct.lineTo(620,bottom+1);ct.stroke();
  if(mode==='walk'){const offset=view==='game'?0:((STRIDE104*t/CLIPS.walk*k)%42+42)%42;ct.beginPath();for(let i=44;i<=620;i+=42){const px=i-offset;ct.moveTo(px,bottom+10);ct.lineTo(px,bottom+17);}ct.stroke();}
 }
 function choose(){
  const show=pack.layers.filter(s=>!s.variant||gear[s.variant]);
  const replaces=new Set(show.filter(s=>s.variant==='cloth'&&s.replace===true).map(s=>s.bone));
  return show.filter(s=>s.variant||!replaces.has(s.bone));
 }
 function actor(kin,layers,x,k,drawGuides){
  const ground=pack.ground??[192,576];ct.save();ct.translate(x-ground[0]*k,540-ground[1]*k);ct.scale(k,k);
  const grip=finish&&gripArt[gear.weaponAlt?'weaponAlt':gear.weapon?'weapon':''];
  for(const s of layers){
   if(grip&&(s.variant==='weapon'||s.variant==='weaponAlt'))continue;
   const b=kin.map[s.bone], r=pack.joints[s.bone];ct.save();ct.translate(b.p[0],b.p[1]);ct.rotate(b.a);
   if(grip&&s.bone==='nearHand'&&s.file==='near-hand.png'&&!s.variant){
    ct.drawImage(grip.image,grip.origin[0]-r[0],grip.origin[1]-r[1]);
   }else ct.drawImage((finish&&clothArt[s.file])||images[s.file],s.origin[0]-r[0],s.origin[1]-r[1]);ct.restore();
  }
  if(drawGuides){
   ct.strokeStyle='#e6bb68';ct.fillStyle='#fae1a3';ct.lineWidth=1.3/k;
   ct.beginPath();for(const [id,parent] of Object.entries(chains))if(parent){ct.moveTo(...kin.map[id].p);ct.lineTo(...kin.map[parent].p);}
   ct.stroke();
   for(const b of Object.values(kin.map)){ct.beginPath();ct.arc(...b.p,2.4/k,0,Math.PI*2);ct.fill();}
  }
  ct.restore();
 }
 function render(t=time, count=1){
  const ts=performance.now(), k=view==='close'?.86:.25;
  sceneBackground(t,k);
  if(!pack){ct.fillStyle='#e4cc94';ct.font='17px system-ui';ct.textAlign='center';ct.fillText('Откройте локальный D6-пакет',320,304);return;}
  const layers=choose();
  let kin;
  for(let i=0;i<count;i++){
   kin=rig104(mode,t+ (i===0?0:i*.07),pack.joints);
   actor(kin,layers,count===1?heroX(t,k):42+i*556/Math.max(1,count-1),count===1?k:.13,guides&&count===1);
   if(i===0)latest={mode,ready:true,view,gear:{...gear},finish,paintCaps:finish?Object.keys(clothArt).length:0,gripMask:!!(finish&&gripArt[gear.weaponAlt?'weaponAlt':gear.weapon?'weapon':'']),time:t,contacts:kin.contacts,nodeCount:layers.length,boneCount:Object.keys(chains).length};
  }
  latest.drawMs=performance.now()-ts;
 }
 let frame;
 function tick(now){if(automatic){time=(now-startAt)/1000;render(time);}frame=requestAnimationFrame(tick);}
 frame=requestAnimationFrame(tick);
 addEventListener('pagehide',()=>cancelAnimationFrame(frame));
 function setMode(v){if(!Object.hasOwn(CLIPS,v))throw Error('Нет анимации '+v);mode=v;time=0;startAt=performance.now();cssState();render();}
 function setTime(t){if(!Number.isFinite(t))throw Error('Некорректное время');automatic=false;time=t;render();}
 function setScale(v){if(!['close','game'].includes(v))throw Error('Нужны close или game');view=v;cssState();render();}
 function setGear(v){gear={...gear,...v};if(v.weaponAlt)gear.weapon=false;else if(v.weapon)gear.weaponAlt=false;cssState();render();}
 for(const [id,label] of Object.entries(ru)){const button=document.createElement('button');button.textContent=label;button.dataset.mode=id;button.onclick=()=>{automatic=true;setMode(id);};$('clips').appendChild(button);}
 $('scale').onclick=()=>setScale(view==='close'?'game':'close');
 for(const k of ['cloth','weapon','weaponAlt'])$(k).onclick=()=>setGear({[k]:!gear[k]});
 $('guides').onclick=()=>{guides=!guides;cssState();render();};
 cssState();render();
 window.d6Bench={
  setMode,setTime,setScale,setGear,
  finish(v){finish=Boolean(v);render();},
  play(){startAt=performance.now()-time*1000;automatic=true;},
  guides(v){guides=Boolean(v);render();cssState();},
  sample(){return latest??{ready:false};},
  async profile(count=1,frames=90){
   if(!pack)throw Error('Пакет ещё не загружен');
   const old=automatic;automatic=false;
   const compute=[],period=[];let last;
   for(let i=0;i<frames;i++){const stamp=await new Promise(requestAnimationFrame);if(last)period.push(stamp-last);last=stamp;render(i/60,count);compute.push(latest.drawMs);}
   const p=(a,q)=>a.sort((x,y)=>x-y)[Math.floor((a.length-1)*q)];
   automatic=old;render();
   return {count,frames,canvas:[640,640],cpuP50Ms:p(compute,.5),cpuP95Ms:p(compute,.95),rafP50Ms:p(period,.5),rafP95Ms:p(period,.95)};
  }
 };
}
if(import.meta.env.DEV&&['localhost','127.0.0.1','[::1]'].includes(location.hostname))start();
