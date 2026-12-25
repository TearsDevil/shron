/** Exact current runtime pose export for privately inspecting fitted panel seams. */
import fs from 'node:fs';
import {normalizeRig179d,groundedBones179d} from '../frontend/src/combat061/hero179dModel.ts';
import {normalizeCoat179d,coatTransform179d} from '../frontend/src/combat061/hero179dCoat.ts';
import {normalizeShoe179d} from '../frontend/src/combat061/hero179dShoes.ts';
import {duration179d,sample179d} from '../frontend/src/combat061/hero179dMotion.ts';
const root=new URL('../frontend/public/assets/',import.meta.url),read=p=>JSON.parse(fs.readFileSync(new URL(p,root),'utf8'));
const report={};
for(const m of ['hunter','leatherworker','male','female','fisher','herbalist','guardsman','fisherman','craftsman']){
 const rig=normalizeRig179d(read('hero179d/'+m+'.json'),m);
 const coat=normalizeCoat179d(read('hero179r1-coat/'+m+'-road-coat.json'),rig,'160_road_coat');
 const shoe=normalizeShoe179d(read('hero179r1-shoes/'+m+'-160_firm_lapti.json'),rig,'160_firm_lapti');
 const frames={};
 for(const [pose,fraction] of [['breath',0],['stepForward',.52],['attack',.58],['heavy',.50],['guard',.40],['dodge',.6],['hurt',.50],['death',.85]]){
  const f=sample179d(pose,m,duration179d(pose,m)*fraction);
  const bones=groundedBones179d(rig,f.angles,f.support,f.step,f.nextSupport,f.supportMix);
  frames[pose]={
   base:Object.fromEntries(bones),
   coat:Object.fromEntries(coat.parts.map(p=>[p.id,coatTransform179d(p,rig,bones)])),
   shoe:Object.fromEntries(shoe.parts.map(p=>[p.id,coatTransform179d(p,rig,bones)]))
  };
 }
 report[m]=frames;
}
console.log(JSON.stringify(report));
