/** Approved, individually fitted character art only. This registry is deliberately
 * empty until the reviewed body and garment meshes have been baked and accepted. */
export const heroinePresets120=[
 "preset_f_scout_0","preset_f_herbalist_0","preset_f_craftsman_0","preset_f_fisher_0",
] as const;
type HeroinePreset=typeof heroinePresets120[number];
export type HeroineRegistry120=Partial<Record<HeroinePreset,true>>;
export const approvedHeroine120:Readonly<HeroineRegistry120>=Object.freeze({});
export function heroineAtlas120(model:string,preset?:string,registry:Readonly<HeroineRegistry120>=approvedHeroine120){
 if(model!=="female"||!preset||!heroinePresets120.includes(preset as HeroinePreset)||
    !Object.hasOwn(registry,preset)||registry[preset as HeroinePreset]!==true)return null;
 return "/assets/live120/"+preset+"/hero.json";
}

const standard=["idle","attack","heavy","guard","dodge","consume","hurt","heal","fall"];
const families=["fist","blunt","slash","pierce"];
type Clip120={duration:number;frames:readonly unknown[]};
export function acceptHeroine120(file:{preset?:string;model?:string;version?:number;clips?:Record<string,Clip120>},preset:string){
 if(file.model!=="female"||file.preset!==preset||file.version!==1||!file.clips)return false;
 const clips=file.clips;
 const motion=(key:string)=>{
  if(!Object.hasOwn(clips,key))return false;
  const c=clips[key];
  return !!c&&Number.isFinite(c.duration)&&c.duration>0&&Array.isArray(c.frames)&&c.frames.length>1;
 };
 return standard.every(pose=>motion("blunt-"+pose))&&families.every(family=>["attack","heavy"].every(pose=>motion(family+"-"+pose)));
}

export function heroinePose120(pose:string,action:string|undefined,healed:boolean,elapsed:number){
 if(!Number.isFinite(elapsed)||elapsed<0||pose==="fall"||pose==="hurt"||pose!=="idle")return pose;
 if(action==="use"||action==="tonic"||action==="field_wrap")return healed&&elapsed>=160?"heal":"consume";
 return healed?"heal":pose;
}
