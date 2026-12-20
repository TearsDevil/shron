import {rig104,leg104,STRIDE104,CLIPS} from '../../frontend/src/hero104/rig104.mjs';
import fs from 'node:fs';
import {GAITS,gait111,clock111,steps,hold} from './gait111.mjs';
const {joints:j}=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const fps=20, strides=3, cycles=3*CLIPS.walk, tau=Math.PI*2;
const opts=[
 ['idle',30,'ОЖИДАНИЕ'],['walk',63,'ХОДЬБА С ПЕРЕМЕЩЕНИЕМ'],
 ['attack',40,'УДАР ДУБИНОЙ'],['guard',34,'ЗАЩИТА'],['hit',32,'ПОЛУЧЕНИЕ УРОНА'],
 ['walk',51,'ИГРОВОЙ МАСШТАБ  ·  148 PX']
];
const walkArcs=(p)=>[Math.cos(tau*(p-.17)),Math.cos(2*tau*(p-.18))];
const sub=(a,b)=>a.map((v,i)=>v-b[i]);const len=v=>Math.hypot(...v);const dir=v=>Math.atan2(v[1],v[0]);
const make=({map,contacts,phase,scroll},mode)=>{
 const before=Object.fromEntries(Object.entries(map).map(([k,v])=>[k,{p:v.p.slice(),a:v.a}]));
 const after=Object.fromEntries(Object.entries(map).map(([k,v])=>[k,{p:v.p.slice(),a:v.a}]));
 const [w,b]=walkArcs(phase);
 const [dx,dy]=mode==='walk'?[2.1*w,2.7+.55*b]:mode==='idle'?[.40*Math.sin(tau*phase),.55*(1-Math.cos(tau*phase))]:[0,0];
 // Translate the already articulated pose and re-solve only the legs. Every
 // support target is exactly the old foot trajectory, not a rescaled crop.
 for(const v of Object.values(after)){v.p[0]+=dx;v.p[1]+=dy}
 const support={};
 for(const side of ['far','near']){
  const hip=side+'Thigh', knee=side+'Shin', foot=side+'Foot';
  const thigh=sub(j[knee],j[hip]), shin=sub(j[foot],j[knee]), chord=sub(j[foot],j[hip]);
  const bend=chord[0]*thigh[1]-chord[1]*thigh[0]>0?1:-1;
  const target=contacts[side].target.slice();
  const r=leg104(after[hip].p,target,len(thigh),len(shin),bend);
  const old=map[foot];
  const planted=contacts[side].support;
  after[hip].a=dir(sub(r.knee,after[hip].p))-dir(thigh);
  after[knee]={p:r.knee,a:dir(sub(r.ankle,r.knee))-dir(shin)};
  after[foot]={p:r.ankle,a:planted?0:old.a};
  support[side]={planted,overreach:r.overreach,y:r.ankle[1],x:r.ankle[0]+(mode==='walk'?scroll-61:0),roll:after[foot].a};
 }
 if(mode==='walk')for(const v of [...Object.values(before),...Object.values(after)])v.p[0]+=scroll-61;
 return {before,after,support};
};
const FPS=18;
const result=[];
for(const mode of ['walk','brisk','run','scale']){
 const scaled=mode==='scale',kind=scaled?'walk':mode;
 const n=scaled?4:steps,g=GAITS[kind];
 const {seconds}=clock111(0,g,n);
 const maxFrames=Math.ceil(seconds*FPS);
 for(let i=0;i<maxFrames;i++){
  const t=(i+1===maxFrames?seconds:i/FPS);
  const a=gait111(kind,t,j,n);
  // 110 only had one walk. Its published walk is paced by travelled distance
  // so motion can be compared on the same timeline; do not call it a run.
  const realT=a.z*g.step/STRIDE104*CLIPS.walk;
  const old=rig104('walk',realT,j);
  const base=make(old,'walk').after;
  for(const p of Object.values(base))p.p[0]+=61;
  // Ease the old pose to/from its authentic neutral pose without altering the method.
  const idle=rig104('idle',0,j).map;
  const env=Math.min(1, a.z/.52,(n-a.z)/.52);const q=Math.max(0,env);const w=q*q*(3-2*q);
  const left=Object.fromEntries(Object.entries(base).map(([b,v])=>[b,{
   p:[idle[b].p[0]+a.z*g.step+(v.p[0]-idle[b].p[0]-a.z*g.step)*w,idle[b].p[1]+(v.p[1]-idle[b].p[1])*w],
   a:idle[b].a+(v.a-idle[b].a)*w
  }]));
  const tag=t<hold+.34?'старт':t>seconds-hold-.38?'остановка':'шаг';
  result.push({left,right:a.map,diagnostics:a.diagnostics,flight:a.flight,game:scaled,
   label:scaled?'ИГРОВОЙ МАСШТАБ  ·  148 PX':g.label,kind,tag,t});
 }
}
console.log(JSON.stringify(result))
