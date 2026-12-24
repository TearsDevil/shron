/** Private derivatives use source coordinates; atlas pixels never become bone coordinates. */
export type Point179d=[number,number];
export type Part179d={id:string;parent:string|null;pivot:Point179d;rect:[number,number,number,number];origin:Point179d;scale:number;z:number;contactHull?:Point179d[]};
export type RigModel179d="male"|"female"|"hunter"|"fisher"|"herbalist"|"guardsman"|"fisherman"|"craftsman"|"leatherworker";
const rigPresets179d = {
 male:{gender:"male",preset:"preset_m_wanderer_0"},
 female:{gender:"female",preset:"preset_f_scout_0"},
 hunter:{gender:"male",preset:"preset_m_hunter_0"},
 fisher:{gender:"female",preset:"preset_f_fisher_0"},
 herbalist:{gender:"female",preset:"preset_f_herbalist_0"},
 guardsman:{gender:"male",preset:"preset_m_guardsman_0"},
 fisherman:{gender:"male",preset:"preset_m_fisherman_0"},
 craftsman:{gender:"female",preset:"preset_f_craftsman_0"},
 leatherworker:{gender:"female",preset:"preset_f_leatherworker_0"},
} as const;
/** Only these exact saved identities own a complete shared rig. */
export const rigGender179d=(model:RigModel179d)=>rigPresets179d[model].gender;
const props179d=new Set(["knotted_cudgel","spiked_club","iron_cleaver","marsh_crusher","hunter_spear","polearm_pike","bark_buckler","bone_fishing_rod","hearth_torch","iron_pick_axe","ember_brand"]);
const establishedLayers179d=new Set(["hide_coat","160_wolf_coat","160_road_coat","bast_lapti","marsh_boots","160_raven_boots","160_firm_lapti","ridge_wind_cloak","whetstone_strap","rawhide_satchel","smith_hammer","amber_ward_talisman","bark_sign","160_bark_ward","160_frost_ward","forest_snare"]);
// Fitted layers bind to exact base-atlas hash. Never fetch another model's layer.
const fittedLayers180:Record<Exclude<RigModel179d,"male"|"female">,ReadonlySet<string>>={hunter:new Set(establishedLayers179d),fisher:new Set(establishedLayers179d),herbalist:new Set(establishedLayers179d),guardsman:new Set(establishedLayers179d),fisherman:new Set(establishedLayers179d),craftsman:new Set(establishedLayers179d),leatherworker:new Set(establishedLayers179d)};
export function rigItem179d(model:RigModel179d|undefined,code:string|undefined){
 return Boolean(model&&code&&(props179d.has(code)||(
 model!=="male"&&model!=="female"?fittedLayers180[model].has(code):establishedLayers179d.has(code))));
}
export const savedHeroPortrait180=(preset?:string)=>preset==="preset_m_hunter_0"?"/assets/hero180/portrait_m_hunter.webp":
 preset==="preset_f_fisher_0"?"/assets/hero180/portrait_f_fisher.webp":
 preset==="preset_f_herbalist_0"?"/assets/hero183/portrait_f_herbalist.webp":
 preset==="preset_m_guardsman_0"?"/assets/hero184/portrait_m_guardsman.webp":
 preset==="preset_m_fisherman_0"?"/assets/hero184/portrait_m_fisherman.webp":
 preset==="preset_f_craftsman_0"?"/assets/hero185/portrait_f_craftsman.webp":
 preset==="preset_f_leatherworker_0"?"/assets/hero185/portrait_f_leatherworker.webp":
 preset==="preset_m_wanderer_0"?"/assets/0.3.0/portraits/portrait_m_wanderer.png":
 preset==="preset_f_scout_0"?"/assets/0.3.0/portraits/portrait_f_scout.png":undefined;

type Sockets179d={main:{part:string;point:Point179d};off:{part:string;point:Point179d}};
export type Rig179d={version:1;preset:string;model:RigModel179d;sourceSize:[832,1248];ground:Point179d;atlas:{src:string;width:number;height:number;sha256:string};parts:Part179d[];sockets:Sockets179d;gripSockets?:Sockets179d;soles?:Soles179d};
const obj=(v:unknown):v is Record<string,unknown>=>!!v&&typeof v==="object"&&!Array.isArray(v);
const num=(v:unknown,min:number,max:number):v is number=>typeof v==="number"&&Number.isFinite(v)&&v>=min&&v<=max;
const integer=(v:unknown,min:number,max:number):v is number=>num(v,min,max)&&Number.isInteger(v);
const point=(v:unknown):v is Point179d=>Array.isArray(v)&&v.length===2&&num(v[0],-300,1132)&&num(v[1],-300,1548);
export function rigModel179d(model?:string,preset?:string):RigModel179d|undefined{
 const token=model?.toLowerCase();
 return (Object.keys(rigPresets179d) as RigModel179d[]).find(key=>{
  const spec=rigPresets179d[key];return spec.preset===preset&&(token===key||token===spec.gender);
 });
}
const core=["pelvis","torso","neck","head","arm_near_upper","arm_near_fore","hand_near","arm_far_upper","arm_far_fore","hand_far","leg_near_thigh","leg_near_shin","foot_near","leg_far_thigh","leg_far_shin","foot_far"];
export function normalizeRig179d(raw:unknown,model:RigModel179d):Rig179d|null{
 if(!obj(raw)||raw.version!==1||raw.model!==model||typeof raw.preset!=="string"||rigModel179d(model,raw.preset)!==model||
  !Array.isArray(raw.sourceSize)||raw.sourceSize.length!==2||raw.sourceSize[0]!==832||raw.sourceSize[1]!==1248||
  !point(raw.ground)||!num(raw.ground[0],0,832)||!num(raw.ground[1],700,1248)||!obj(raw.atlas)||
  raw.atlas.src!==model+".webp"||!integer(raw.atlas.width,1,2048)||!integer(raw.atlas.height,1,2048)||
  typeof raw.atlas.sha256!=="string"||!/^[a-f0-9]{64}$/i.test(raw.atlas.sha256)||!Array.isArray(raw.parts)||raw.parts.length<core.length||raw.parts.length>48)return null;
 const byId=new Map<string,Part179d>();const cells:Part179d[]=[];
 for(const p of raw.parts){
  if(!obj(p)||typeof p.id!=="string"||!/^[a-z0-9_]{1,40}$/.test(p.id)||byId.has(p.id)||
   !(p.parent===null||typeof p.parent==="string")||!point(p.pivot)||!point(p.origin)||
   !integer(p.z,-100,100)||!num(p.scale,.2,2)||!Array.isArray(p.rect)||p.rect.length!==4||!p.rect.every(n=>integer(n,0,2048)))return null;
  const [x,y,w,h]=p.rect;
  if(w<1||h<1||x+w>raw.atlas.width||y+h>raw.atlas.height)return null;
  if(cells.some(c=>{const [cx,cy,cw,ch]=c.rect;return x<cx+cw&&cx<x+w&&y<cy+ch&&cy<y+h;}))return null;
  const part={...p,contactHull:undefined} as Part179d;byId.set(part.id,part);cells.push(part);
 }
 if(!core.every(id=>byId.has(id))||byId.get("pelvis")?.parent!==null||cells.filter(c=>c.parent===null).length!==1)return null;
 for(const p of cells){let a:Part179d|undefined=p;const seen=new Set<string>();
  while(a){if(seen.has(a.id))return null;seen.add(a.id);if(a.parent===null)break;a=byId.get(a.parent);if(!a)return null;}
 }
 if(!obj(raw.sockets))return null;
 for(const sockets of [raw.sockets,...(raw.gripSockets===undefined?[]:[raw.gripSockets])]){
  if(!obj(sockets))return null;
 for(const [name,hand] of [["main","hand_near"],["off","hand_far"]] as const){
  const s=sockets[name];if(!obj(s)||s.part!==hand||!point(s.point)||Math.hypot(s.point[0]-byId.get(hand)!.pivot[0],s.point[1]-byId.get(hand)!.pivot[1])>180)return null;
 }
 }
 // New rigs must declare measured visible sole coordinates in the actual foot cell.
 if((model!=="male"&&model!=="female")&&raw.soles===undefined)return null;
 if(raw.soles!==undefined){
  if(!obj(raw.soles))return null;
  for(const id of ["foot_near","foot_far"]){
   const q=raw.soles[id],p=byId.get(id)!;
   if(!point(q)||!num(q[0],0,832)||!num(q[1],700,1248)||
    q[0]<p.origin[0]||q[0]>p.origin[0]+p.rect[2]/p.scale||
    q[1]<p.origin[1]||q[1]>p.origin[1]+p.rect[3]/p.scale)return null;
  }
 }
 // An alternate grip must be an exact hand child, with front layer above.
 for(const hand of ["hand_near","hand_far"]){
  const grip=byId.get(hand+"_grip"),front=byId.get(hand+"_grip_front");
  if(Boolean(grip)!==Boolean(front)||grip&&(grip.parent!==hand||front!.parent!==hand||front!.z<=grip.z))return null;
 }
 return {...raw,parts:[...cells].sort((a,b)=>a.z-b.z)} as unknown as Rig179d;
}
export type Angles179d=Readonly<Record<string,number>>;
export type Transform179d={x:number;y:number;a:number};
const radians=(a:number)=>a*Math.PI/180;
export function rotate179d(x:number,y:number,a:number):Point179d{return [x*Math.cos(a)-y*Math.sin(a),x*Math.sin(a)+y*Math.cos(a)];}
export function bones179d(rig:Rig179d,angles:Angles179d,offset:Point179d=[0,0]){
 const map=new Map<string,Transform179d>(),parts=new Map(rig.parts.map(p=>[p.id,p]));
 const visit=(p:Part179d):Transform179d=>{
  const cached=map.get(p.id);if(cached)return cached;
  const local=radians(angles[p.id]??0);
  let out:Transform179d;
  if(p.parent){const parent=parts.get(p.parent)!,base=visit(parent);
   const [x,y]=rotate179d(p.pivot[0]-parent.pivot[0],p.pivot[1]-parent.pivot[1],base.a);
   out={x:base.x+x,y:base.y+y,a:base.a+local};
  }else out={x:p.pivot[0]+offset[0],y:p.pivot[1]+offset[1],a:local};
  map.set(p.id,out);return out;
 };
 for(const p of rig.parts)visit(p);return map;
}
export function worldPoint179d(rig:Rig179d,bones:Map<string,Transform179d>,part:string,point:Point179d):Point179d{
 const p=rig.parts.find(p=>p.id===part)!,b=bones.get(part)!;
 const q=rotate179d(point[0]-p.pivot[0],point[1]-p.pivot[1],b.a);return [b.x+q[0],b.y+q[1]];
}
/** Visible sole measurements from both approved 832×1248 masters. Far foot
 * really is 32 source pixels deeper in the picture. Never use transparent
 * atlas-cell padding to calculate ground or a contact shadow. */
export type Soles179d={foot_near:Point179d;foot_far:Point179d};
export const soles179d={foot_near:[225,1196] as Point179d,foot_far:[570,1164] as Point179d};
export const rigSoles179d=(rig:Rig179d):Soles179d=>rig.soles??soles179d;
function pointOf(part:Part179d,bone:Transform179d,q:Point179d):Point179d{
 const [x,y]=rotate179d(q[0]-part.pivot[0],q[1]-part.pivot[1],bone.a);return [bone.x+x,bone.y+y];
}
function hull179d(points:Point179d[]):Point179d[]{
 points.sort((a,b)=>a[0]-b[0]||a[1]-b[1]);
 const cross=(a:Point179d,b:Point179d,c:Point179d)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);
 const half=(p:Point179d[])=>{const out:Point179d[]=[];for(const q of p){while(out.length>1&&cross(out[out.length-2],out[out.length-1],q)<=0)out.pop();out.push(q);}return out;};
 const left=half(points),right=half(points.reverse());return left.slice(0,-1).concat(right.slice(0,-1));
}
/** One small reusable scratch surface during rig acquisition only; compute
 * visible alpha contours once and clear the surface. Fall contact uses the
 * actual body, not padded atlas rectangles. */
export function measureContact179d(rig:Rig179d,image:CanvasImageSource){
 const scratch=document.createElement("canvas"),ctx=scratch.getContext("2d",{willReadFrequently:true});
 if(!ctx)return;
 try{for(const p of rig.parts){
  const [x,y,w,h]=p.rect;scratch.width=w;scratch.height=h;ctx.clearRect(0,0,w,h);ctx.drawImage(image,x,y,w,h,0,0,w,h);
  const bytes=ctx.getImageData(0,0,w,h).data,pts:Point179d[]=[];
  for(let row=0;row<h;row++){
   let l=w,r=-1;
   for(let col=0;col<w;col++){if(bytes[(row*w+col)*4+3]>100){l=Math.min(l,col);r=col;}}
   if(r>=0){pts.push([p.origin[0]+l/p.scale,p.origin[1]+row/p.scale],[p.origin[0]+(r+1)/p.scale,p.origin[1]+row/p.scale]);}
  }
  if(pts.length>=3)p.contactHull=hull179d(pts);
 }}finally{scratch.width=0;scratch.height=0;}
}
type Support179d="near"|"far"|"both"|"fall";
export function groundedBones179d(rig:Rig179d,angles:Angles179d,support:Support179d,step=0,otherSupport:Support179d=support,weight=0){
 const bones=bones179d(rig,angles),feet=["foot_near","foot_far"] as const;
 const foot=feet.map(id=>{const p=rig.parts.find(p=>p.id===id)!;return {id,p,sole:rigSoles179d(rig)[id]};});
 function correction(mode:Support179d):Point179d{
  let dx=step,dy=0;
  if(mode==="fall"){
   const maxY=Math.max(...rig.parts.flatMap(p=>{
    const b=bones.get(p.id)!;
    const [x,y]=p.origin,w=p.rect[2]/p.scale,h=p.rect[3]/p.scale;
    return (p.contactHull??[[x,y],[x+w,y],[x,y+h],[x+w,y+h]] as Point179d[]).map(q=>pointOf(p,b,q)[1]);
   }));
   dy=rig.ground[1]-maxY;
  }else{
   const active=mode==="both"?undefined:foot[mode==="near"?0:1];
   if(active){const q=pointOf(active.p,bones.get(active.id)!,active.sole);dx+=active.sole[0]-q[0];}
   // Far foot has its own projected depth. Prevent feet from sinking below
   // either plane while allowing the unweighted foot to leave the surface.
   const maxDelta=Math.max(...foot.map(f=>pointOf(f.p,bones.get(f.id)!,f.sole)[1]-f.sole[1]));
   dy=-maxDelta;
  }return [dx,dy];
 }
 const a=correction(support),c=otherSupport===support?a:correction(otherSupport);
 const dx=a[0]+(c[0]-a[0])*weight,dy=a[1]+(c[1]-a[1])*weight;
 for(const b of bones.values()){b.x+=dx;b.y+=dy;}return bones;
}
