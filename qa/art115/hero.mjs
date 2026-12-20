import fs from 'node:fs';
import {sample,align,clubTip} from '../art114/choreo114.mjs';
const movie=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
const c=x=>Math.max(0,Math.min(1,x)), s=x=>{x=c(x); return x*x*(3-2*x)};
const hits=movie.events.filter(e=>e.fx==='strike');
const hitTime={quick:3.67,heavy:6.08};
const clips=[
 [3.62,5.08,3.24,4.63],[5.87,7.17,7.72,9.08],[8.65,10.03,9.76,11.10],
 [10.78,12.51,11.92,13.43],[13.62,15.92,5.04,7.37]
];
function time(t) {
 if(t<3.12)return t;
 for (let [a,b,x,y] of clips) {
  if (t<a||t>=b)continue;
  const e=movie.events.find(e=>e.t>a&&e.t<b), local=({quick:3.67,heavy:6.08,block:8.41,miss:10.30,hurt:12.45})[e.kind];
  return t<=e.t?x+(local-x)*(t-a)/(e.t-a):local+(y-local)*(t-e.t)/(b-e.t);
 }
 return 13.42+.12*Math.sin(t*2.7);
}
function hero(t){
 const z=time(t);
 const hh=hits.map(e=>({...e,t:hitTime[e.kind]}));
 let frame=sample(z);
 if((t>3.9&&t<4.4)||(t>14.50&&t<14.99)) frame=align(frame,z,hh);
 return {...frame,tip:clubTip(frame.m),held:true};
}
const frames=movie.frames.map(f=>({...hero(f.t),t:f.t,r:f.r}));
const error=Object.fromEntries(hits.map(e=>[e.kind,hero(e.t).hitError]));
if(Object.values(error).some(n=>!(n<.1)))throw new Error(JSON.stringify(error));
console.log(JSON.stringify({...movie,frames,error}));
