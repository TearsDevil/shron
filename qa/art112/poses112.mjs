import fs from 'node:fs';
import {gait111,GAITS,ramp,hold} from '../art111/gait111.mjs';
const j=JSON.parse(fs.readFileSync(process.argv[2],'utf8')).joints;
const FPS=20, SECONDS=5;
const configs={
 walk:{label:'ХОДЬБА',depth:10,lane:24,laneWeight:.93,swingLane:1.6,
  lateral:.63,pelvisSway:1.05,pelvisBob:.31,torsoSway:1.06,headSway:.60,
  step:30,period:.475,arms:9.5,lean:3,nearBias:3,farBias:2,
  nearFold:-8,farFold:-15,elbowSwing:3.0},
 run:{label:'БЕГ',depth:12,lane:23,laneWeight:.95,swingLane:1.4,
  lateral:.83,pelvisSway:1.24,pelvisBob:.33,torsoSway:1.10,headSway:.62,
  step:47,period:.304,stance:.78,arms:17.5,lean:10.3,nearBias:1,farBias:3,
  nearFold:-80,farFold:-100,elbowSwing:2.8,flight:7.7,flightArc:true,wristBias:17}
};
const result=[];
for(const [kind,c] of Object.entries(configs)){
 const g={...GAITS[kind],...c},n=28;
 const start=hold+ramp+(4.31-.5*ramp/g.period)*g.period;
 const a0=gait111(kind,start,j,n,c);
 const delta=a0.map.pelvis.p[0];
 for(let i=0;i<SECONDS*FPS;i++){
  const t=start+i/FPS,p=gait111(kind,t,j,n,c);
  // One fixed origin per take, not a follow camera. Orientation and all
  // world contacts are produced by the same phase that determines distance.
  for(const a of Object.values(p.map))a.p[0]-=delta;
  result.push({kind,label:g.label,index:i,pose:p.map,diagnostics:p.diagnostics,flight:p.flight});
 }
}
console.log(JSON.stringify(result))
