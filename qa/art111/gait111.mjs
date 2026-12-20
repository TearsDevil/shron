import {chains,leg104} from '../../frontend/src/hero104/rig104.mjs';
export const GAITS={
 walk:{label:'ОБЫЧНАЯ ХОДЬБА',step:29,period:.49,stance:1.24,lift:14,arms:17,lean:3,heel:13,toe:19,flight:0},
 brisk:{label:'БЫСТРАЯ ХОДЬБА',step:37,period:.40,stance:1.12,lift:21,arms:24,lean:6,heel:15,toe:23,flight:0},
 run:{label:'БЕГ',step:48,period:.32,stance:.78,lift:34,arms:32,lean:12,heel:7,toe:29,flight:8}
};
const D=Math.PI/180,T=Math.PI*2;
const V=(x,y)=>[x,y],add=(a,b)=>V(a[0]+b[0],a[1]+b[1]),sub=(a,b)=>V(a[0]-b[0],a[1]-b[1]);
const rot=(p,a)=>V(p[0]*Math.cos(a)-p[1]*Math.sin(a),p[0]*Math.sin(a)+p[1]*Math.cos(a));
const cap=(x)=>Math.max(0,Math.min(1,x)),sm=x=>{x=cap(x);return x*x*(3-2*x)};
const ss=x=>{x=cap(x);return x*x*x*(x*(6*x-15)+10)};
const mix=(a,b,t)=>a+(b-a)*t, norm=v=>Math.hypot(...v), ang=v=>Math.atan2(v[1],v[0]);
const rampArea=x=>x*x*x*(1-x*.5); // integral of smoothstep
export const steps=5, ramp=.56, hold=.22;
export function clock111(t,g,n=steps){
 const raw=cap((t-hold)/(n*g.period+ramp))*(n*g.period+ramp);
 let dist, throttle;
 if(raw<ramp){let u=raw/ramp;dist=ramp*rampArea(u);throttle=sm(u)}
 else if(raw<n*g.period){dist=raw-ramp*.5;throttle=1}
 else {let u=cap((n*g.period+ramp-raw)/ramp);dist=n*g.period-ramp*rampArea(u);throttle=sm(u)}
 return {z:dist/g.period,throttle,seconds:n*g.period+ramp+2*hold};
}
function footPlan(side,g,n){
 const s=(side==='near'?-1:1)*(g.lane??17);
 const entries=[{land:0,flat:s,heel:0}];
 for(let k=side==='near'?1:2;k<=n;k+=2){
  // At the last two contacts, gather the feet under the pelvis instead of ending in a split.
  const goal=k>=n-1 ? n*g.step+s+(k===n-1?-1:0) : (k+(k===1?.37:.43))*g.step+s*(g.laneWeight??.69);
  entries.push({land:k,flat:goal,heel:(k>=n-1?.70:1)*g.heel});
 }
 return entries;
}
const contactPoint={near:{heel:V(-11,26),toe:V(27,26)},far:{heel:V(-10,26),toe:V(27,26)}};
function anchor(flat,pivot,pitch,ground){
 const fixed=V(flat+pivot[0],ground+pivot[1]);
 return {p:sub(fixed,rot(pivot,pitch)),a:pitch,anchor:fixed,contact:fixed,local:pivot};
}
function footAt(z,side,g,ground,n){
 const E=footPlan(side,g,n), f=contactPoint[side];
 let i=0;
 while(i+1<E.length && z>=E[i+1].land)i++;
 const current=E[i],next=E[i+1];
 const at=z-current.land;
 const load=(i===0?0:(g.flight?.21:.27));
 if(load && at<load){
  const res=anchor(current.flat,f.heel,-current.heel*D*(1-sm(at/load)),ground);
  return {...res,state:'пятка',id:side+':'+i+':heel'};
 }
 if(!next)return {p:V(current.flat,ground),a:0,anchor:V(current.flat,ground+26),local:V(0,26),state:'опора',id:side+':'+i+':flat'};
 let stance=g.stance;
 if(i===0)stance=side==='near'?Math.max(.14,g.stance-1):Math.max(.74,g.stance);
 else if(next.land>=n-1)stance=Math.max(stance,1.10);
 stance=Math.min(stance,next.land-current.land-.31);
 const push=Math.min(.29, stance*.43), drive=stance-push;
 if(at<drive)return {p:V(current.flat,ground),a:0,anchor:V(current.flat,ground+26),local:V(0,26),state:'опора',id:side+':'+i+':flat'};
 const toePitch=g.toe*D*(i===0?.73:1);
 if(at<stance){
  const res=anchor(current.flat,f.toe,toePitch*sm((at-drive)/push),ground);
  return {...res,state:'носок',id:side+':'+i+':toe'};
 }
 const q=cap((at-stance)/(next.land-current.land-stance));
 const tail=anchor(current.flat,f.toe,toePitch,ground);
 const lead=anchor(next.flat,f.heel,-next.heel*D,ground);
 const envelope=16*q*q*(1-q)*(1-q);
 const x=mix(tail.p[0],lead.p[0],ss(q))+(side==='near'?-1:1)*(g.swingLane??0)*envelope;
 const y=mix(tail.p[1],lead.p[1],sm(q))-g.lift*envelope*(1+.1*(1-2*q));
 const a=mix(toePitch,-next.heel*D,ss(q))-.08*envelope;
 return {p:V(x,y),a,state:'перенос',id:null,anchor:null,local:null};
}
export function gait111(profile,t,j,n=steps,tune=null){
 const g=tune?{...GAITS[profile],...tune}:GAITS[profile];if(!g)throw Error('Unknown locomotion');
 const {z,throttle,seconds}=clock111(t,g,n);
 const settling=.29*sm((t-(seconds-hold))/hold);
 const near=footAt(z+settling,'near',g,j.nearFoot[1],n);
 const far=footAt(z+settling,'far',g,j.farFoot[1]-(g.depth??3.2),n);
 const feet={near,far};
 const flight=!near.anchor&&!far.anchor;
 const alt=Math.sin(Math.PI*z+.13), stride=Math.cos(Math.PI*z);
 const startEnd=sm(z/.62)*sm((n-z)/.64);
 const lean=throttle*startEnd;
 const shift=(g.lateral??2.3)*alt*lean;
 const rootX=j.pelvis[0]+z*g.step+shift;
 const pelvisA=((g.pelvisSway??2.7)*alt+(g.pelvisBob??.7)*Math.sin(T*z))*D*lean;
 const hips={}; let lowest=-Infinity;
 for(const side of ['far','near']){
  const hip=side+'Thigh', knee=side+'Shin', foot=side+'Foot';
  const rest=rot(sub(j[hip],j.pelvis),pelvisA);
  const x=rootX+rest[0];
  const target=add(feet[side].p,V(j.pelvis[0],0));
  const A=norm(sub(j[knee],j[hip])),B=norm(sub(j[foot],j[knee]));
  const dx=target[0]-x;
  lowest=Math.max(lowest,target[1]-rest[1]-Math.sqrt(Math.max(0,(A+B-.35)**2-dx**2)));
  hips[side]={rest,target,A,B};
 }
 // Pelvis rises between steps. Keep the minimum correction needed for real foot targets.
 const loaded=3.0*Math.cos(T*(z-.10));
 const progress=z%1;
 const spring=g.flightArc ? -g.flight*(progress>g.stance?Math.sin(Math.PI*cap((progress-g.stance)/(1-g.stance)))**2:0) :
  flight ? -g.flight*sm(Math.min(.5,progress)/.5):0;
 const rootY=Math.max(j.pelvis[1]+(loaded+spring+.6)*lean,lowest);
 const map={};
 const angles={
  pelvis:pelvisA/D,
  torso:(g.lean-(g.torsoSway??2.6)*alt)*lean,
  head:(-g.lean*.78+(g.headSway??1.6)*alt)*lean,
  nearShoulder:((g.nearBias??0)-stride*g.arms)*lean,
  farShoulder:((g.farBias??0)+stride*g.arms*.80)*lean,
  nearElbow:(g.nearFold==null ? -4-(g.flight?18:8)*(1+stride)*.5 : g.nearFold+(g.elbowSwing??0)*stride)*lean,
  farElbow:(g.farFold==null ? -4-(g.flight?22:9)*(1-stride)*.5 : g.farFold-(g.elbowSwing??0)*stride)*lean,
  nearHand:((g.wristBias??0)+2.4*alt)*lean,farHand:((g.wristBias??0)-2.2*alt)*lean
 };
 for(const [k,parent] of Object.entries(chains)){
  const a=(angles[k]??0)*D;
  if(!parent)map[k]={p:V(rootX,rootY),a};
  else map[k]={p:add(map[parent].p,rot(sub(j[k],j[parent]),map[parent].a)),a:map[parent].a+a};
 }
 const diagnostics={};
 for(const side of ['far','near']){
  const hip=side+'Thigh',knee=side+'Shin',foot=side+'Foot';
  const {rest,target,A,B}=hips[side];
  const H=V(rootX+rest[0],rootY+rest[1]),IK=leg104(H,target,A,B,-1);
  map[hip]={p:H,a:ang(sub(IK.knee,H))-ang(sub(j[knee],j[hip]))};
  map[knee]={p:IK.knee,a:ang(sub(IK.ankle,IK.knee))-ang(sub(j[foot],j[knee]))};
  map[foot]={p:IK.ankle,a:feet[side].a};
  const fixed=feet[side].anchor ? add(feet[side].anchor,V(j.pelvis[0],0)):null;
  const actual=fixed ? add(IK.ankle,rot(feet[side].local,feet[side].a)):null;
  diagnostics[side]={state:feet[side].state,id:feet[side].id,fixed,actual,error:fixed?norm(sub(actual,fixed)):0,reach:IK.overreach};
 }
 return {map,diagnostics,z,throttle,flight,seconds,rootY};
}
