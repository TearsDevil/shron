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
  // Transfer over the planted side before the opposite knee comes through.
  const weight=Math.cos(TAU*(phase-.11)), rise=Math.cos(2*TAU*(phase-.18));
  angles.pelvis=2.6*weight;angles.torso=-4.5-3.8*weight;angles.head=-.7-angles.torso*.55;
  const swing=Math.cos(TAU*(phase-.035));
  angles.nearShoulder=20*swing-3;angles.farShoulder=-15*swing-2;
  angles.nearElbow=-10+6*swing;angles.farElbow=-9-4*swing;
  angles.nearHand=-3*swing;angles.farHand=3*swing;
  const stride=STRIDE104, plant=.59;
  root=P(4*weight,8-2.7*rise);
  for(const [side,shift] of [['near',0],['far',.5]]){
   const u=mod(phase+shift,1), swing=u>=plant, q=(u-plant)/(1-plant);
   // Stance cancels the scene's linear root travel exactly; Hermite swing matches stance velocity.
   const travel=swing ? ((2*q*q*q-3*q*q+1)*(-stride*plant/2)+(-2*q*q*q+3*q*q)*(stride*plant/2)+(2*q*q*q-3*q*q+q)*(-stride*(1-plant))) : stride*(plant/2-u);
   const sin=swing?Math.sin(Math.PI*q):0;
   const lift=18*sin*sin*(1-.32*(q-.5));
   const roll=swing?(-.21+.34*q)*sin*sin:0;
   foot[side]={target:add(joints[side+'Foot'],P(travel,-lift)),support:!swing,travel,lift,roll};
  }
 }
 if(clip==='attack'){
  // Gather slowly onto the rear leg, hip leads the acceleration, and the arm follows through
  // past the contact frame. Recover in two beats instead of snapping back to rest.
  root=P(key(phase,[[0,0],[.30,-12],[.36,-10],[.49,15],[.59,14],[.74,4],[1,0]]),
         key(phase,[[0,0],[.32,9],[.42,11],[.53,7],[.70,8],[1,0]]));
  angles.pelvis=key(phase,[[0,0],[.30,6],[.40,-1],[.52,-5],[.66,-3],[1,0]]);
  angles.torso=key(phase,[[0,0],[.31,9],[.38,4],[.51,-12],[.62,-10],[.78,1],[1,0]]);
  angles.head=key(phase,[[0,0],[.31,-8],[.49,10],[.65,7],[.83,-2],[1,0]]);
  angles.nearShoulder=key(phase,[[0,0],[.31,49],[.39,28],[.51,-66],[.60,-77],[.76,-46],[1,0]]);
  angles.nearElbow=key(phase,[[0,0],[.33,-66],[.39,-59],[.51,-13],[.59,-8],[.74,-32],[1,0]]);
  angles.nearHand=key(phase,[[0,0],[.31,11],[.39,5],[.51,-11],[.59,-20],[.75,9],[1,0]]);
  angles.farShoulder=key(phase,[[0,0],[.31,-18],[.50,16],[.60,20],[.78,8],[1,0]]);
  angles.farElbow=key(phase,[[0,0],[.32,-10],[.55,-13],[.75,-4],[1,0]]);
 }
 if(clip==='hit'){
  // Chest recoils before head/arms; hips catch the weight without moving either planted foot.
  root=P(key(phase,[[0,0],[.14,-3],[.30,-12],[.51,-7],[.76,-1],[1,0]]),
         key(phase,[[0,0],[.13,3],[.27,10],[.55,7],[.81,2],[1,0]]));
  angles.pelvis=key(phase,[[0,0],[.25,4],[.49,1],[1,0]]);
  angles.torso=key(phase,[[0,0],[.14,15],[.30,17],[.53,5],[.72,-2],[1,0]]);
  angles.head=key(phase,[[0,0],[.12,-4],[.29,12],[.48,2],[.71,-5],[1,0]]);
  angles.nearShoulder=key(phase,[[0,0],[.28,27],[.51,13],[.73,-7],[1,0]]);
  angles.nearElbow=key(phase,[[0,0],[.18,-10],[.33,-23],[.59,-14],[1,0]]);
  angles.farShoulder=key(phase,[[0,0],[.29,-22],[.47,-9],[.69,4],[1,0]]);
 }
 if(clip==='guard'){
  const u=key(phase,[[0,0],[.19,1],[.31,.91],[.76,1],[1,0]]);
  const arms=key(phase,[[0,0],[.15,.85],[.24,1],[.71,.98],[1,0]]);
  root=P(-7*u,9*u);angles.pelvis=3*u;angles.torso=5*u;angles.head=-7*u;
  angles.nearShoulder=-30*arms;angles.nearElbow=-54*arms;angles.nearHand=14*arms;
  angles.farShoulder=-23*arms;angles.farElbow=-41*arms;angles.farHand=7*arms;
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
  if(clip==='idle'||(clip!=='walk'&&Math.abs(info.root[0])+Math.abs(info.root[1])+Math.abs(info.angles.pelvis??0)<.00001)){
   contacts[side]={...profile,ankle:map[foot].p,overreach:0};continue;
  }
  // Use the rest pose's actual bend orientation, or bend towards facing right for near-straight artwork.
  const chord=sub(joints[foot],joints[thigh]), bend=(chord[0]*rt[1]-chord[1]*rt[0])>0?1:-1;
  const r=leg104(map[thigh].p,profile.target,len(rt),len(rs),bend);
  map[thigh].a=ang(sub(r.knee,map[thigh].p))-ang(rt);
  map[shin]={p:r.knee,a:ang(sub(r.ankle,r.knee))-ang(rs)};
  map[foot]={p:r.ankle,a:profile.support?0:profile.roll};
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
