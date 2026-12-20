import {rig104,leg104,STRIDE104,CLIPS} from '../../frontend/src/hero104/rig104.mjs';
import fs from 'node:fs';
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
const result=[];
for(const [n,[mode,count,label]] of opts.entries()){
 for(let i=0;i<count;i++){
  const t=i/count*(mode==='walk'?cycles:CLIPS[mode]*(mode==='idle'?.74:1));
  result.push({...make(rig104(mode,t,j),mode),label,game:n===5,armed:mode==='attack',mode,frame:i,ts:i/fps});
 }
}
console.log(JSON.stringify(result))
