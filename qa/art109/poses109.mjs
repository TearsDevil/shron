import {rig104,chains,CLIPS} from '../../frontend/src/hero104/rig104.mjs';
import fs from 'node:fs';
const {joints:j}=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const n=252,D=Math.PI/180;
function setArm(p,above,bend){
 for(const [k,v] of [['nearShoulder',above],['nearElbow',-bend],['nearHand',0]]){
  const par=chains[k],q=p[par],x=j[k][0]-j[par][0],y=j[k][1]-j[par][1];
  p[k]={p:[q.p[0]+x*Math.cos(q.a)-y*Math.sin(q.a),q.p[1]+x*Math.sin(q.a)+y*Math.cos(q.a)],a:q.a+v*D}
 }
}
let result=Array.from({length:n},(_,i)=>{
 const base=rig104('idle',0,j).map;
 if(i<72){const bend=[0,45,90,120][Math.floor(i/18)];setArm(base,18,bend);return {p:base,label:'СГИБАНИЕ  '+bend+'°',close:true,armed:false,still:true}}
 if(i<106){const v=(i-72)/34,bend=60*(1-Math.cos(2*Math.PI*v));setArm(base,18+5*Math.sin(2*Math.PI*v),bend);return {p:base,label:'ПЛАВНЫЙ СГИБ И РАЗГИБ',close:true,armed:false}}
 const [c,local,label]=i<154?['walk',(i-106)/24,'ХОДЬБА']:i<204?['attack',(i-154)/50,'УДАР ДУБИНОЙ']:['guard',(i-204)/48,'ЗАЩИТНАЯ СТОЙКА'];
 const f=rig104(c,local*CLIPS[c],j);
 if(c==='walk')for(const v of Object.values(f.map))v.p[0]+=f.scroll-36;
 return {p:f.map,label,close:false,armed:c==='attack'};
});
console.log(JSON.stringify(result))
