import fs from 'node:fs';
import {chains,leg104} from '../../frontend/src/hero104/rig104.mjs';
import {gait111,clock111,GAITS} from '../art111/gait111.mjs';
const j=JSON.parse(fs.readFileSync(process.argv[2],'utf8')).joints;
const FPS=20,D=Math.PI/180,T0=2.49,N=3;
const walk={step:34,period:.49,lane:24,laneWeight:.93,depth:10,lateral:.63,pelvisSway:1.05,pelvisBob:.31,torsoSway:1.06,headSway:.60,arms:8.5,lean:3,nearBias:3,farBias:2,nearFold:-8,farFold:-15,elbowSwing:3,swingLane:1.6};
const total=clock111(0,{...GAITS.walk,...walk},N).seconds;
const stanceAt=gait111('walk',total,j,N,walk);
const fixed=Object.fromEntries(['near','far'].map(s=>[s,stanceAt.map[s+'Foot'].p]));
const origin=stanceAt.map.pelvis.p;
const C=x=>Math.max(0,Math.min(1,x)),S=x=>{x=C(x);return x*x*(3-2*x)};
const add=(a,b)=>a.map((x,i)=>x+b[i]),sub=(a,b)=>a.map((x,i)=>x-b[i]);
const norm=x=>Math.hypot(...x),ang=x=>Math.atan2(x[1],x[0]);
function rot(p,a){return [p[0]*Math.cos(a)-p[1]*Math.sin(a),p[0]*Math.sin(a)+p[1]*Math.cos(a)]}
const a0={dx:0,dy:3,pa:-1,tr:5,he:-3,ns:-9,ne:-49,nh:24,fs:9,fe:-23,fh:5};
// Times are local to the visual demo, never sent to any battle service.
const action=[
 ['Быстрый удар',3.24,[
  [0,{}],[.21,{dx:-9,dy:5,pa:5,tr:-5,ns:26,ne:-66,nh:7,fs:-8,fe:-29}],
  [.43,{dx:14,dy:6,pa:-3,tr:18,ns:-68,ne:-10,nh:68,fs:26,fe:-24}],
  [.58,{dx:17,dy:8,pa:-5,tr:19,ns:-57,ne:-11,nh:48,fs:22,fe:-30}],
  [.72,{dx:9,dy:7,pa:-4,tr:8,ns:-55,ne:-46,nh:23}],
  [1.18,{}]]],
 ['Тяжёлый удар',5.04,[
  [0,{}],[.34,{dx:-14,dy:8,pa:6,tr:-4,he:4,ns:20,ne:-100,nh:4,fs:-16,fe:-35}],
  [.76,{dx:-19,dy:10,pa:9,tr:-10,he:8,ns:52,ne:-127,nh:-38,fs:-30,fe:-27}],
  [.91,{dx:-12,dy:10,pa:0,tr:-6,ns:30,ne:-116,nh:-34,fs:-22,fe:-18}],
  [1.04,{dx:15,dy:7,pa:-7,tr:24,ns:-65,ne:-12,nh:65,fs:28,fe:-16}],
  [1.22,{dx:19,dy:14,pa:-8,tr:23,ns:-46,ne:-9,nh:67,fs:36,fe:-19}],
  [1.42,{dx:12,dy:14,pa:-6,tr:13,ns:-65,ne:-42,nh:35,fs:22,fe:-28}],
  [1.93,{}]]],
 ['Блок',7.72,[
  [0,{}],[.24,{dx:-5,dy:9,pa:1,tr:4,ns:-32,ne:-90,nh:63,fs:-24,fe:-72,fh:18}],
  [.55,{dx:-3,dy:10,pa:0,tr:9,ns:-37,ne:-53,nh:109,fs:-25,fe:-73,fh:16}],
  [.75,{dx:-13,dy:15,pa:6,tr:-7,he:5,ns:-27,ne:-53,nh:103,fs:-9,fe:-70}],
  [.93,{dx:-7,dy:11,pa:3,tr:1,ns:-38,ne:-81,nh:73,fs:-18,fe:-62}],
  [1.35,{}]]],
 ['Уклонение',9.76,[
  [0,{}],[.20,{dx:-7,dy:8,pa:3,tr:5,ns:-4,ne:-42,nh:9}],
  [.46,{dx:-24,dy:43,pa:-6,tr:28,he:-17,ns:22,ne:-34,nh:-19,fs:-3,fe:-30}],
  [.69,{dx:-22,dy:41,pa:-6,tr:26,he:-14,ns:27,ne:-42,nh:-20,fs:0,fe:-28}],
  [.93,{dx:-11,dy:18,pa:-1,tr:15,he:-10,ns:8,ne:-48,nh:-2}],
  [1.30,{}]]],
 ['Получение урона',11.92,[
  [0,{}],[.24,{dx:1,dy:5,tr:6,he:-3}],
  [.38,{dx:-6,dy:8,pa:3,tr:-12,he:-3,ns:-8,ne:-34,nh:16,fs:12,fe:-25}],
  [.55,{dx:-20,dy:16,pa:6,tr:-22,he:-11,ns:19,ne:-48,nh:-10,fs:28,fe:-12}],
  [.77,{dx:-14,dy:16,pa:3,tr:-11,he:-5,ns:15,ne:-42,nh:-5,fs:15,fe:-21}],
  [1.45,{}]]]
];
const fallHold=[
 [0,{}],[.19,{dx:1,dy:4,tr:7}],[.34,{dx:-7,dy:10,pa:-4,tr:-9,ns:1,ne:-34,nh:10,fs:16,fe:-16}],
 [.52,{dx:-21,dy:27,pa:-12,tr:-26,he:8,ns:26,ne:-29,nh:-15,fs:19,fe:-15}],
 [.77,{dx:-30,dy:50,pa:-23,tr:-25,he:13,ns:28,ne:-37,nh:-23,fs:21,fe:-15}]
];
const fallFK=[
 [.77,{dx:-30,dy:50,pa:-23,tr:-25,he:13,ns:28,ne:-37,nh:-23,fs:21,fe:-15,nt:-12,nk:-54,nf:30,ft:-9,fk:-56,ff:29}],
 [1.00,{dx:-38,dy:98,pa:-46,tr:-15,he:11,ns:37,ne:-26,nh:-9,fs:15,fe:-21,nt:-13,nk:-47,nf:33,ft:-20,fk:-54,ff:24}],
 [1.24,{dx:-47,dy:177,pa:-84,tr:2,he:8,ns:45,ne:-28,nh:4,fs:10,fe:-24,nt:13,nk:-25,nf:12,ft:7,fk:-31,ff:13}],
 [1.46,{dx:-51,dy:195,pa:-91,tr:5,he:8,ns:47,ne:-23,nh:9,fs:8,fe:-23,nt:16,nk:-21,nf:9,ft:10,fk:-25,ff:8}],
 [1.76,{dx:-51,dy:194,pa:-90,tr:4,he:7,ns:47,ne:-25,nh:8,fs:9,fe:-23,nt:16,nk:-21,nf:9,ft:10,fk:-24,ff:7}]
];
const FALL=14.0,DROP=14.63,HERO_CONTACTS=[3.67,6.08];
const labels={ns:'nearShoulder',ne:'nearElbow',nh:'nearHand',fs:'farShoulder',fe:'farElbow',fh:'farHand',pa:'pelvis',tr:'torso',he:'head',nt:'nearThigh',nk:'nearShin',nf:'nearFoot',ft:'farThigh',fk:'farShin',ff:'farFoot'};
function interp(keys,t){
 let i=1;while(i<keys.length-1&&t>keys[i][0])i++;
 const A=keys[i-1],B=keys[i],dt=B[0]-A[0],u=C((t-A[0])/dt);
 const props=new Set([...Object.keys(a0),...Object.keys(A[1]),...Object.keys(B[1])]);let dst={};
 function v(e,k){return e?.[1][k]??a0[k]??0}
 function tangent(P,Q,R,k){
  if(!P||!R)return 0;
  let a=(v(Q,k)-v(P,k))/(Q[0]-P[0]),b=(v(R,k)-v(Q,k))/(R[0]-Q[0]);
  return a*b<=0?0:Math.sign(a)*Math.min(Math.abs(a),Math.abs(b),Math.abs((a+b)*.5));
 }
 for(const k of props){
  const y0=v(A,k),y1=v(B,k),m0=dt*tangent(keys[i-2],A,B,k),m1=dt*tangent(A,B,keys[i+1],k);
  dst[k]=(2*u*u*u-3*u*u+1)*y0+(-2*u*u*u+3*u*u)*y1+(u*u*u-2*u*u+u)*m0+(u*u*u-u*u)*m1;
 }
 return dst;
}
function body(a,solve){
 let m={},footError=0, reach=0;
 // Preserve hip/foot contact while the standing pose is reachable.
 const x=origin[0]+a.dx, pAngle=(a.pa??0)*D;
 let y=origin[1]+a.dy;
 if(solve)for(const side of ['far','near']){
  const h=side+'Thigh', k=side+'Shin', f=side+'Foot', h0=rot(sub(j[h],j.pelvis),pAngle);
  const A=norm(sub(j[k],j[h])),B=norm(sub(j[f],j[k]));
  const dx=fixed[side][0]-x-h0[0];
  y=Math.max(y,fixed[side][1]-h0[1]-Math.sqrt(Math.max(0,(A+B-.32)**2-dx**2)));
 }
 const byName=Object.fromEntries(Object.entries(labels).map(([k,b])=>[b,(a[k]??0)*D]));
 for(const [b,p] of Object.entries(chains)){
  let q=byName[b]??0;
  m[b]=p?{p:add(m[p].p,rot(sub(j[b],j[p]),m[p].a)),a:m[p].a+q}:{p:[x,y],a:q};
 }
 if(solve)for(const side of ['far','near']){
  const h=side+'Thigh', k=side+'Shin', f=side+'Foot', H=m[h].p;
  const T=sub(j[k],j[h]),L=sub(j[f],j[k]);
  const ik=leg104(H,fixed[side],norm(T),norm(L),-1);
  m[h]={p:H,a:ang(sub(ik.knee,H))-ang(T)};m[k]={p:ik.knee,a:ang(sub(ik.ankle,ik.knee))-ang(L)};m[f]={p:ik.ankle,a:0};
  footError=Math.max(footError,norm(sub(m[f].p,fixed[side])));reach=Math.max(reach,ik.overreach);
 }
 return {m,footError,reach};
}
function sample(t){
 if(t<=T0){
  const p=gait111('walk',Math.min(total,t),j,N,walk);
  return {m:p.map,label:'',footError:Math.max(...Object.values(p.diagnostics).map(x=>x.error)),reach:Math.max(...Object.values(p.diagnostics).map(x=>x.reach)),groundBlend:0};
 }
 if(t<FALL){
  if(t<3.12){
   const b=body(a0,true);const q=S((t-T0)/(3.12-T0));
   for(const name of Object.keys(b.m)){
    const a=stanceAt.map[name],z=b.m[name];z.p=z.p.map((x,i)=>a.p[i]+(x-a.p[i])*q);z.a=a.a+(z.a-a.a)*q;
   }
   return {...b,label:'Боевая стойка',groundBlend:0};
  }
  for(const [label,start,clip] of action)if(t>=start&&t<start+clip.at(-1)[0])return {...body(interp(clip,t-start),true),label,groundBlend:0};
  return {...body({...a0,dy:a0.dy+.65*Math.sin(t*5.4),tr:a0.tr+.58*Math.sin(t*5.4),he:a0.he-.48*Math.sin(t*5.4)},true),label:'',groundBlend:0};
 }
 const u=t-FALL;
 if(u<=.77)return {...body(interp(fallHold,u),true),label:'Поражение',groundBlend:0};
 const grounded=S((u-1.10)/.32);
 const b=body(interp(fallFK,u),false);
 const p=S((u-.77)/.22);
 if(p<1){
  const lock=body(interp(fallHold,.77),true).m;
  for(const name in b.m){b.m[name].p=b.m[name].p.map((x,i)=>lock[name].p[i]+(x-lock[name].p[i])*p);b.m[name].a=lock[name].a+(b.m[name].a-lock[name].a)*p}
 }
 return {...b,label:'Поражение',groundBlend:grounded,fall:true};
}
const tipRel=sub(add(rot(sub([195,238],[121,339]),.26),[121,346]),j.nearHand);
const clubTip=m=>add(m.nearHand.p,rot(tipRel,m.nearHand.a));
const events=[
 {t:3.67,kind:'quick',on:.16,fx:'strike'},
 {t:6.08,kind:'heavy',on:.27,fx:'strike'},
 {t:8.41,kind:'block',on:.21,fx:'block'},
 {t:10.30,kind:'miss',on:.20},
 {t:12.45,kind:'hurt',on:.22,fx:'hurt'},
 {t:14.40,kind:'fall',on:.24,fx:'hurt'}
];
const prop=sample(DROP).m.nearHand;
const frames=[];
for(let i=0;i<360;i++){
 const t=i/FPS,a=sample(t);
 frames.push({...a,t,tip:clubTip(a.m),held:t<DROP,drop:t>=DROP?{p:prop.p,a:prop.a,t:t-DROP}:null});
}
console.log(JSON.stringify({fps:FPS,seconds:18,events,frames,anchors:HERO_CONTACTS.map(t=>clubTip(sample(t).m)),fixed,walk:{advance:origin[0]-j.pelvis[0],step:walk.step,period:walk.period,seconds:total}}));
