export const chains = {
 pelvis:null,torso:'pelvis',head:'torso',
 farShoulder:'torso',farElbow:'farShoulder',farHand:'farElbow',
 nearShoulder:'torso',nearElbow:'nearShoulder',nearHand:'nearElbow',
 farThigh:'pelvis',farShin:'farThigh',farFoot:'farShin',nearThigh:'pelvis',nearShin:'nearThigh',nearFoot:'nearShin',
};
export const STRIDE104=42;
export const CLIPS={idle:2.4,walk:1.04,attack:1.36,hit:.75,guard:1.4};
const TAU=Math.PI*2, D=Math.PI/180, mod=(v,n)=>((v%n)+n)%n;
const P=(x,y)=>[x,y], sub=(a,b)=>P(a[0]-b[0],a[1]-b[1]), add=(a,b)=>P(a[0]+b[0],a[1]+b[1]);
const rot=(p,a)=>P(p[0]*Math.cos(a)-p[1]*Math.sin(a),p[0]*Math.sin(a)+p[1]*Math.cos(a));
const ang=p=>Math.atan2(p[1],p[0]), len=p=>Math.hypot(...p), mix=(a,b,t)=>a+(b-a)*t;
const smooth=u=>u*u*(3-2*u), clamp=(n,a,b)=>Math.max(a,Math.min(n,b));
function key(t, frames){
 for(let i=1;i<frames.length;i++) if(t<=frames[i][0]){const [t0,a]=frames[i-1],[t1,b]=frames[i];return mix(a,b,smooth((t-t0)/(t1-t0)));}
 return frames.at(-1)[1];
}
export function pose104(clip,t,joints){
 if(!CLIPS[clip])throw Error('Неизвестная анимация');
 const angles={}, phase=mod(t,CLIPS[clip])/CLIPS[clip], wave=Math.sin(TAU*phase);
 let root=P(0,0);
 const foot={};
 if(clip==='idle'){
  angles.torso=1.2*wave;angles.head=-1.05*wave;angles.nearShoulder=1.45*wave;angles.farShoulder=-1.25*wave;
 }
 if(clip==='walk'){
  angles.pelvis=0;angles.torso=-4+2.6*wave;angles.head=1.7*wave;
  angles.nearShoulder=17*wave;angles.farShoulder=-15*wave;angles.nearElbow=-8+3*wave;angles.farElbow=-7-3*wave;
  const stride=STRIDE104, plant=.59;
  root=P(0,8+2*Math.cos(4*Math.PI*phase));
  for(const [side,shift] of [['near',0],['far',.5]]){
   const u=mod(phase+shift,1), swing=u>=plant, q=(u-plant)/(1-plant);
   // Support advances backward at exactly the virtual camera speed; swing has matching end slopes.
   const travel=swing ? ((2*q*q*q-3*q*q+1)*(-stride*plant/2)+(-2*q*q*q+3*q*q)*(stride*plant/2)+(2*q*q*q-3*q*q+q)*(-stride*(1-plant))) : stride*(plant/2-u);
   const lift=swing?13*Math.sin(Math.PI*q)**2:0;
   foot[side]={target:add(joints[side+'Foot'],P(travel,-lift)),support:!swing,travel,lift};
  }
 }
 if(clip==='attack'){
  root=P(key(phase,[[0,0],[.28,-7],[.49,8],[.64,5],[1,0]]),key(phase,[[0,0],[.28,5],[.49,4],[.64,2],[1,0]]));
  angles.torso=key(phase,[[0,0],[.28,9],[.49,-13],[.61,-10],[1,0]]);
  angles.head=-angles.torso*.6;
  angles.nearShoulder=key(phase,[[0,0],[.3,36],[.49,-78],[.61,-67],[1,0]]);
  angles.nearElbow=key(phase,[[0,0],[.3,-51],[.49,-12],[.62,-25],[1,0]]);
  angles.nearHand=key(phase,[[0,0],[.3,-15],[.49,-23],[.67,4],[1,0]]);
  angles.farShoulder=key(phase,[[0,0],[.3,-13],[.53,18],[1,0]]);
 }
 if(clip==='hit'){
  root=P(key(phase,[[0,0],[.18,-10],[.35,-7],[1,0]]),key(phase,[[0,0],[.19,7],[.47,5],[1,0]]));
  angles.torso=key(phase,[[0,0],[.17,15],[.42,8],[1,0]]);
  angles.head=key(phase,[[0,0],[.17,11],[.43,-4],[1,0]]);
  angles.nearShoulder=key(phase,[[0,0],[.17,21],[.44,-8],[1,0]]);angles.farShoulder=-angles.nearShoulder*.65;
 }
 if(clip==='guard'){
  const u=key(phase,[[0,0],[.22,1],[.8,1],[1,0]]);
  root=P(-4*u,8*u);angles.torso=7*u;angles.head=-5*u;
  angles.nearShoulder=-34*u;angles.nearElbow=-52*u;angles.nearHand=10*u;
  angles.farShoulder=-27*u;angles.farElbow=-33*u;
 }
 return {angles,root,foot,phase,scroll:clip==='walk'?STRIDE104*t/CLIPS.walk:0};
}
/** Analytic knee solving. Rigid lengths, never stretches; caller can inspect overreach. */
export function leg104(hip,target,thigh,shin,bend=1){
 const v=sub(target,hip), d=len(v), reach=clamp(d,Math.abs(thigh-shin)+1e-5,thigh+shin-1e-5);
 const u=d>1e-5?P(v[0]/d,v[1]/d):P(0,1);
 const a=(thigh*thigh-shin*shin+reach*reach)/(2*reach);
 const h=Math.sqrt(Math.max(0,thigh*thigh-a*a))*bend;
 return {knee:add(hip,P(u[0]*a-u[1]*h,u[1]*a+u[0]*h)),ankle:add(hip,P(u[0]*reach,u[1]*reach)),overreach:Math.abs(reach-d)};
}
export function rig104(clip,t,joints){
 const info=pose104(clip,t,joints), map={};
 for(const [name,parent] of Object.entries(chains)){
  const a=(info.angles[name]??0)*D;
  map[name]=parent ? {p:add(map[parent].p,rot(sub(joints[name],joints[parent]),map[parent].a)),a:map[parent].a+a} : {p:add(joints[name],info.root),a};
 }
 const contacts={};
 for(const side of ['far','near']){
  const thigh=side+'Thigh',shin=side+'Shin',foot=side+'Foot', rt=sub(joints[shin],joints[thigh]), rs=sub(joints[foot],joints[shin]);
  const profile=info.foot[side]??{target:joints[foot],support:true,travel:0,lift:0};
  if(clip==='idle'||(clip!=='walk'&&Math.abs(info.root[0])+Math.abs(info.root[1])<.001)){
   contacts[side]={...profile,ankle:map[foot].p,overreach:0};continue;
  }
  // Use the rest pose's actual bend orientation, or bend towards facing right for near-straight artwork.
  const chord=sub(joints[foot],joints[thigh]), bend=(chord[0]*rt[1]-chord[1]*rt[0])>0?1:-1;
  const r=leg104(map[thigh].p,profile.target,len(rt),len(rs),bend);
  map[thigh].a=ang(sub(r.knee,map[thigh].p))-ang(rt);
  map[shin]={p:r.knee,a:ang(sub(r.ankle,r.knee))-ang(rs)};
  map[foot]={p:r.ankle,a:profile.support?0:-.14*Math.sin(Math.PI*info.phase)**2};
  contacts[side]={...profile,ankle:r.ankle,overreach:r.overreach};
 }
 return {...info,map,contacts};
}
export function inspect104(data){
 if(!data||data.version!==1||!Array.isArray(data.canvas)||data.canvas.length!==2||!data.canvas.every(n=>Number.isSafeInteger(n)&&n>=64&&n<=2048))throw Error('Нужны version:1 и canvas:[w,h]');
 const pair=v=>Array.isArray(v)&&v.length===2&&v.every(n=>Number.isFinite(n)&&Math.abs(n)<4096);
 for(const [name,parent] of Object.entries(chains)){
  if(!pair(data.joints?.[name]))throw Error('Нет точки '+name);
  if(parent&&len(sub(data.joints[name],data.joints[parent]))<3)throw Error('Слишком короткая кость '+name);
 }
 if(!Array.isArray(data.layers)||!data.layers.length||data.layers.length>90)throw Error('Нужны 1–90 отдельных слоёв');
 for(const s of data.layers)if(!Object.hasOwn(chains,s.bone)||typeof s.file!=='string'||!/^[a-z0-9][a-z0-9_-]*\.png$/i.test(s.file)||!pair(s.origin)||!Number.isFinite(s.z)|| (s.variant!==undefined&&!['cloth','weapon','weaponAlt'].includes(s.variant)))throw Error('Недопустимый слой '+s.file);
 const present=new Set(data.layers.filter(s=>!s.variant).map(s=>s.bone));
 if(present.size!==Object.keys(chains).length)throw Error('Не все суставы имеют базовый PNG');
 return data;
}
