import {pathToFileURL} from 'node:url';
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
  [0,{}],[.17,{dx:-9,dy:8,pa:6,tr:-6,ns:26,ne:-62,nh:12,fs:-8,fe:-25}],
  [.29,{dx:-3,dy:9,pa:1,tr:-1,ns:11,ne:-55,nh:25,fs:9,fe:-21}],
  [.43,{dx:20,dy:9,pa:-5,tr:19,ns:-73,ne:-13,nh:65,fs:29,fe:-24}],
  [.55,{dx:25,dy:12,pa:-8,tr:23,ns:-59,ne:-7,nh:62,fs:27,fe:-29}],
  [.69,{dx:16,dy:12,pa:-6,tr:15,ns:-27,ne:-18,nh:38,fs:14}],
  [1.32,{}]]],
 ['Тяжёлый удар',5.04,[
  [0,{}],[.26,{dx:-10,dy:9,pa:4,tr:-5,he:3,ns:11,ne:-72,nh:-4,fs:-14,fe:-33}],
  [.62,{dx:-24,dy:16,pa:10,tr:-15,he:10,ns:45,ne:-124,nh:-26,fs:-25,fe:-26}],
  [.80,{dx:-26,dy:15,pa:12,tr:-17,he:13,ns:53,ne:-130,nh:-43,fs:-33,fe:-25}],
  [.93,{dx:-11,dy:12,pa:-8,tr:-8,ns:36,ne:-112,nh:-33,fs:-22,fe:-18}],
  [1.04,{dx:23,dy:10,pa:-10,tr:26,ns:-72,ne:-9,nh:63,fs:31,fe:-18}],
  [1.15,{dx:32,dy:19,pa:-13,tr:28,ns:-43,ne:-9,nh:66,fs:37,fe:-18}],
  [1.37,{dx:26,dy:21,pa:-9,tr:20,ns:-22,ne:-18,nh:33,fs:21,fe:-28}],
  [1.57,{dx:13,dy:15,pa:-4,tr:12,ns:-18,ne:-32,nh:29,fs:14,fe:-25}],
  [2.28,{}]]],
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
 [0,{}],[.16,{dx:2,dy:4,tr:7}],[.34,{dx:-11,dy:12,pa:-2,tr:-15,he:-8,ns:5,ne:-29,nh:6,fs:15,fe:-18}],
 [.56,{dx:-23,dy:32,pa:-9,tr:-25,he:6,ns:21,ne:-25,nh:-12,fs:21,fe:-14}],
 [.80,{dx:-28,dy:70,pa:-19,tr:-26,he:12,ns:26,ne:-37,nh:-26,fs:23,fe:-19}]
];
const fallFK=[
 [.80,{dx:-28,dy:70,pa:-19,tr:-26,he:12,ns:26,ne:-37,nh:-26,fs:23,fe:-19,nt:-12,nk:-54,nf:30,ft:-9,fk:-56,ff:29}],
 [1.00,{dx:-37,dy:111,pa:-45,tr:-16,he:11,ns:38,ne:-25,nh:-12,fs:16,fe:-24,nt:-15,nk:-57,nf:33,ft:-20,fk:-54,ff:24}],
 [1.21,{dx:-45,dy:170,pa:-77,tr:1,he:12,ns:57,ne:-33,nh:3,fs:14,fe:-24,nt:13,nk:-31,nf:15,ft:7,fk:-36,ff:14}],
 [1.38,{dx:-50,dy:193,pa:-91,tr:6,he:11,ns:24,ne:-28,nh:7,fs:12,fe:-22,nt:18,nk:-26,nf:12,ft:14,fk:-26,ff:10}],
 [1.57,{dx:-50,dy:195,pa:-90,tr:4,he:8,ns:2,ne:-15,nh:3,fs:10,fe:-23,nt:17,nk:-23,nf:11,ft:12,fk:-24,ff:8}],
 [1.84,{dx:-50,dy:195,pa:-90,tr:4,he:8,ns:-9,ne:-9,nh:-4,fs:10,fe:-23,nt:17,nk:-22,nf:10,ft:12,fk:-24,ff:8}]
];
const FALL=14.0,DROP=14.70;
const moves=[{from:3.47,land:3.64,back:4.20,end:4.51,dx:25,lift:13},{from:5.82,land:6.06,back:6.91,end:7.31,dx:42,lift:19}];
// Painted alpha anchors in the two original Gatekeeper WebP poses, before recoil.
const screen={x:415,y:590,originX:190,originY:576,scale:.447};
const foeHit=[
 {t:3.67,kind:'quick',on:.16,fx:'strike',freeze:.085,pose:'defend',point:[178,252],pivot:[248,501],at:[612,574],scale:.555},
 {t:6.08,kind:'heavy',on:.27,fx:'strike',freeze:.127,pose:'warning',point:[215,255],pivot:[281,503],at:[612,574],scale:.555}
];
for(const e of foeHit)e.screen=e.at.map((x,i)=>x+(e.point[i]-e.pivot[i])*e.scale);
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
function step(t){
 for(const e of moves){
  if(t<e.from||t>e.end)continue;
  const u=t<e.land?C((t-e.from)/(e.land-e.from)):t>e.back?C((t-e.back)/(e.end-e.back)):1;
  const weight=t>e.back?1-S(u):S(u);
  const flying=t<e.land||t>e.back;
  return {x:e.dx*weight,y:flying?-e.lift*Math.sin(Math.PI*u)**2:0,
   turn:flying?-.14*Math.sin(Math.PI*u)**2:0};
 }
 return {x:0,y:0,turn:0};
}
function body(a,solve,t=-1){
 const swing=step(t),targets={near:fixed.near,far:[fixed.far[0]+swing.x,fixed.far[1]+swing.y]};
 let m={},footError=0, reach=0;
 // Preserve hip/foot contact while the standing pose is reachable.
 const x=origin[0]+a.dx, pAngle=(a.pa??0)*D;
 let y=origin[1]+a.dy;
 if(solve)for(const side of ['far','near']){
  const h=side+'Thigh', k=side+'Shin', f=side+'Foot', h0=rot(sub(j[h],j.pelvis),pAngle);
  const A=norm(sub(j[k],j[h])),B=norm(sub(j[f],j[k]));
  const dx=targets[side][0]-x-h0[0];
  y=Math.max(y,targets[side][1]-h0[1]-Math.sqrt(Math.max(0,(A+B-.32)**2-dx**2)));
 }
 const byName=Object.fromEntries(Object.entries(labels).map(([k,b])=>[b,(a[k]??0)*D]));
 for(const [b,p] of Object.entries(chains)){
  let q=byName[b]??0;
  m[b]=p?{p:add(m[p].p,rot(sub(j[b],j[p]),m[p].a)),a:m[p].a+q}:{p:[x,y],a:q};
 }
 if(solve)for(const side of ['far','near']){
  const h=side+'Thigh', k=side+'Shin', f=side+'Foot', H=m[h].p;
  const T=sub(j[k],j[h]),L=sub(j[f],j[k]);
  const ik=leg104(H,targets[side],norm(T),norm(L),-1);
  m[h]={p:H,a:ang(sub(ik.knee,H))-ang(T)};m[k]={p:ik.knee,a:ang(sub(ik.ankle,ik.knee))-ang(L)};m[f]={p:ik.ankle,a:side==='far'?swing.turn:0};
  footError=Math.max(footError,norm(sub(m[f].p,targets[side])));reach=Math.max(reach,ik.overreach);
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
  for(const [label,start,clip] of action)if(t>=start&&t<start+clip.at(-1)[0])return {...body(interp(clip,t-start),true,t),label,groundBlend:0};
  return {...body({...a0,dy:a0.dy+.65*Math.sin(t*5.4),tr:a0.tr+.58*Math.sin(t*5.4),he:a0.he-.48*Math.sin(t*5.4)},true,t),label:'',groundBlend:0};
 }
 const u=t-FALL;
 if(u<=.80)return {...body(interp(fallHold,u),true),label:'Поражение',groundBlend:0};
 const grounded=S((u-1.14)/.28);
 const b=body(interp(fallFK,u),false);
 const p=S((u-.80)/.24);
 if(p<1){
  const lock=body(interp(fallHold,.80),true).m;
  for(const name in b.m){b.m[name].p=b.m[name].p.map((x,i)=>lock[name].p[i]+(x-lock[name].p[i])*p);b.m[name].a=lock[name].a+(b.m[name].a-lock[name].a)*p}
 }
 return {...b,label:'Поражение',groundBlend:grounded,fall:true};
}
const tipRel=sub(add(rot(sub([195,238],[121,339]),.26),[121,346]),j.nearHand);
const clubTip=m=>add(m.nearHand.p,rot(tipRel,m.nearHand.a));
// The contact is solved from the visible hit point, not placed independently
// as a screen-space particle. Keep the elbow on the same anatomical side.
const W=(q)=>[screen.originX+(q[0]-screen.x)/screen.scale,screen.originY+(q[1]-screen.y)/screen.scale];
function align(a,t,hits=foeHit){
 for(const e of hits){
  const u=t-e.t;if(u<-.11||u>.105)continue;
  const w=u<=0?S((u+.11)/.11):1-S(u/.105);
  if(w<=0)continue;
  const m=a.m,S0=m.nearShoulder.p,E=m.nearElbow.p,H=m.nearHand.p;
  const T=sub(j.nearElbow,j.nearShoulder),L=sub(j.nearHand,j.nearElbow);
  const v=sub(H,S0),e0=sub(E,S0);
  const bend=v[0]*e0[1]-v[1]*e0[0]<0?-1:1;
  const goal=W(e.screen),tip=clubTip(m);
  const old=m.nearHand.a, limit=norm(T)+norm(L)-4;
  let aimed=ang(sub(goal,S0))-ang(tipRel);
  while(aimed-old>Math.PI)aimed-=2*Math.PI;
  while(aimed-old<-Math.PI)aimed+=2*Math.PI;
  let lo=0,hi=1;
  for(let n=0;n<16;n++){
   const k=(lo+hi)*.5,wrist=sub(goal,rot(tipRel,old+(aimed-old)*k));
   if(norm(sub(wrist,S0))>limit)lo=k;else hi=k;
  }
  const theta=old+(aimed-old)*hi*w;
  const contact=add(tip,sub(goal,tip).map(x=>x*w));
  const desired=sub(contact,rot(tipRel,theta));
  const arm=leg104(S0,desired,norm(T),norm(L),bend);
  m.nearShoulder.a=ang(sub(arm.knee,S0))-ang(T);
  m.nearElbow={p:arm.knee,a:ang(sub(arm.ankle,arm.knee))-ang(L)};
  m.nearHand={p:arm.ankle,a:theta};
  if(Math.abs(u)<1e-6)a.hitError=norm(sub(clubTip(m),goal))*screen.scale;
 }
 return a;
}
const events=[...foeHit,
 {t:8.41,kind:'block',on:.21,fx:'block',freeze:.066},
 {t:10.30,kind:'miss',on:.20,freeze:0},
 {t:12.45,kind:'hurt',on:.22,fx:'hurt',freeze:.068},
 {t:14.40,kind:'fall',on:.24,fx:'hurt',freeze:.075}
].sort((a,b)=>a.t-b.t);
let added=0;
for(const e of events){e.physical=e.t+added;added+=e.freeze;}
function slowTime(r){
 let shift=0;
 for(const e of events){
  if(r<e.physical)return r-shift;
  if(r<e.physical+e.freeze)return e.t;
  shift+=e.freeze;
 }
 return r-shift;
}
const prop=sample(DROP).m.nearHand;
const frames=[];
const fps=24,totalFrames=Math.ceil((18+added)*fps);
for(let i=0;i<totalFrames;i++){
 const r=i/fps,t=slowTime(r),a=align(sample(t),t);
 frames.push({...a,t,r,tip:clubTip(a.m),held:t<DROP,drop:t>=DROP?{p:prop.p,a:prop.a,t:t-DROP}:null});
}
export {sample,align,clubTip,screen};

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) console.log(JSON.stringify({fps,seconds:totalFrames/fps,events,frames,anchors:foeHit.map(e=>({position:e.screen,error:align(sample(e.t),e.t).hitError})),fixed,walk:{advance:origin[0]-j.pelvis[0],step:walk.step,period:walk.period,seconds:total}}));
