/** Render-time rig directions for fictional weapons. No game physics/rules. */
import fs from 'node:fs';
const [refPath,samples,previous]=process.argv.slice(2);
const {sample}=await import(previous);
const {leg104}=await import(new URL('../../rig104.mjs',previous));
const j=JSON.parse(fs.readFileSync(refPath,'utf8')).joints;
const req=JSON.parse(fs.readFileSync(samples,'utf8'));
const add=(a,b)=>[a[0]+b[0],a[1]+b[1]], sub=(a,b)=>[a[0]-b[0],a[1]-b[1]], len=a=>Math.hypot(...a);
const angle=a=>Math.atan2(a[1],a[0]), mul=(a,k)=>[a[0]*k,a[1]*k];
const rot=(a,t)=>[a[0]*Math.cos(t)-a[1]*Math.sin(t),a[0]*Math.sin(t)+a[1]*Math.cos(t)];
const mix=(a,b,u)=>add(a,mul(sub(b,a),u));
const smooth=t=>{let x=Math.min(1,Math.max(0,t));return x*x*(3-2*x)};
function aim(m,side,goal,angleOffset=0){
 const a=side+'Shoulder',b=side+'Elbow',c=side+'Hand';
 const root=m[a].p,A=sub(j[b],j[a]),B=sub(j[c],j[b]);
 const v=sub(m[c].p,root),e=sub(m[b].p,root);
 const sign=(v[0]*e[1]-v[1]*e[0])<0?-1:1;
 const r=leg104(root,goal,len(A),len(B),sign);
 m[a].a=angle(sub(r.knee,root))-angle(A);
 m[b]={p:r.knee,a:angle(sub(r.ankle,r.knee))-angle(B)};
 m[c]={p:r.ankle,a:m[c].a+angleOffset};
}
const result={};
for(const [key,clip] of Object.entries(req)){
 const [family,kind]=key.split('-');
 result[key]=clip.stamps.map(t=>{
  const z=clip.offset+t,f=sample(z),m=f.m;
  const attack=kind==='attack'||kind==='heavy', heavy=kind==='heavy';
  const u=t/clip.duration, wh=smooth((u-.10)/.34),go=wh*(1-smooth((u-.69)/.31));
  const reverse=smooth((u-.08)/.18)*(1-smooth((u-.30)/.29));
  const sh=m.nearShoulder.p, near=m.nearHand.p;
  if(family==='fist'&&attack){
   aim(m,'near',mix(near,add(sh,[heavy?151:144,heavy?11:19]),go),-.11*go);
   const r=m.farShoulder.p; aim(m,'far',mix(m.farHand.p,add(r,[-9,129]),reverse*.68));
  }
  if(family==='slash'&&attack){
   aim(m,'near',add(near,[12*go-17*reverse,-24*reverse-17*go]),.8*go-.44*reverse);
  }
  if(family==='pierce'&&attack){
   aim(m,'near',mix(near,add(sh,[heavy?153:137,heavy?29:37]),go*.91),-.38*reverse);
  }
  // Fore-hand attitude: a held shaft stays diagonal at rest; a thrust
  // levels into its own line while cuts arc past the contact point.
  let theta=m.nearHand.a+.86;
  if(family==='pierce')theta=attack?(-.88+go*.71-.14*reverse):-.72+m.nearHand.a*.13;
  if(family==='slash')theta=m.nearHand.a+.82+(attack?.12*go:0);
  if(family==='blunt')theta=m.nearHand.a+.90;
  const grip=add(m.nearHand.p,rot([3,20],m.nearHand.a));
  if(family==='pierce'){
   const shove=rot([30,0],theta);
   aim(m,'far',mix(m.farHand.p,add(grip,shove),attack?.52+.35*go:.56));
  }
  const off=add(m.farHand.p,rot([5,12],m.farHand.a));
  return {...f,held:false,grip,off,theta,offAngle:m.farHand.a*.65,drop:kind==='fall'&&u>.50};
 });
}
console.log(JSON.stringify(result));
