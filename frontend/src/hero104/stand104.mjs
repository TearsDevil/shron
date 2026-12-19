import {chains,CLIPS,STRIDE104,inspect104,rig104} from './rig104.mjs';
function start(){
 const $=id=>document.getElementById(id);
 $('hero104').hidden=false;
 const canvas=$('d6'),ct=canvas.getContext('2d',{alpha:false}), status=$('status');
 const backdrop=new Image();backdrop.src='/assets/042/bg_rotting_marsh.webp';backdrop.onload=()=>render();
 const ru={idle:'Дыхание',walk:'Ходьба',attack:'Удар',hit:'Получение урона',guard:'Защита'};
 let mode='idle', gear={cloth:false,weapon:false,weaponAlt:false}, view='close', guides=false, time=0, automatic=true;
 let pack,images={},urls=[],loadJob=0, latest=null, startAt=performance.now();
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
  for(const s of layers){
   const b=kin.map[s.bone], r=pack.joints[s.bone];ct.save();ct.translate(b.p[0],b.p[1]);ct.rotate(b.a);
   ct.drawImage(images[s.file],s.origin[0]-r[0],s.origin[1]-r[1]);ct.restore();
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
   if(i===0)latest={mode,ready:true,view,gear:{...gear},time:t,contacts:kin.contacts,nodeCount:layers.length,boneCount:Object.keys(chains).length};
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
